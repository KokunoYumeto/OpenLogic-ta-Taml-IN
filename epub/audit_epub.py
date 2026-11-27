#!/usr/bin/env python3
"""Independently audit a packaged Tamil EPUB and run EPUBCheck 5.3.0."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from lxml import etree
from package_epub import configured_unit_ids, reference_pdf_vocabulary
from generation_inputs import verify_package, read as read_generation, sha as input_sha

XHTML = "http://www.w3.org/1999/xhtml"
MATHML = "http://www.w3.org/1998/Math/MathML"
SVG = "http://www.w3.org/2000/svg"
OPF = "http://www.idpf.org/2007/opf"
DC = "http://purl.org/dc/elements/1.1/"
CONTAINER = "urn:oasis:names:tc:opendocument:xmlns:container"
XML = "http://www.w3.org/XML/1998/namespace"
SOURCE_REVISION = "9620cc73f9c8e0ad003c514a5d3748f29611c4c0"
TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")
TAMIL_WORD_RE = re.compile(r"[\u0B80-\u0BFF]+")
SOURCE_LEAK_RE = re.compile(r"\\(?:begin|end|olimport|documentclass|usepackage)\b|%\s*SEGMENT")
CSS_URL_RE = re.compile(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)", re.IGNORECASE)
FIXED_ZIP_TIME = (2026, 9, 10, 0, 0, 0)


def check(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def identify(path: Path) -> dict:
    payload = path.read_bytes()
    return {"path": str(path), "bytes": len(payload), "sha256": sha256(payload)}


def rendered_tamil_words(body: etree._Element) -> set[str]:
    separators = {"p", "div", "li", "br", "table", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "mtr", "mtd"}
    parts: list[str] = []
    for event, node in etree.iterwalk(body, events=("start", "end")):
        if not isinstance(node.tag, str):
            continue
        block = etree.QName(node).localname in separators
        if event == "start":
            if block:
                parts.append(" ")
            if node.text:
                parts.append(node.text)
        else:
            if block:
                parts.append(" ")
            if node.tail:
                parts.append(node.tail)
    return set(TAMIL_WORD_RE.findall(unicodedata.normalize("NFC", "".join(parts))))


def safe_zip_name(name: str) -> bool:
    candidate = PurePosixPath(name)
    return (
        bool(name)
        and not name.startswith(("/", "\\"))
        and "\\" not in name
        and not any(part in {"", ".", ".."} for part in name.split('/'))
        and ':' not in name
    )


def parse_xml(path: Path) -> etree._Element:
    return etree.parse(str(path), parser=etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=True)).getroot()


def target_for(current: PurePosixPath, reference: str) -> tuple[PurePosixPath, str] | None:
    split = urlsplit(reference)
    if split.scheme or split.netloc or reference.startswith("//"):
        return None
    path = current if not split.path else PurePosixPath(posixpath.normpath(posixpath.join(current.parent.as_posix(), unquote(split.path))))
    return path, unquote(split.fragment)


def rebuild_zip(unpacked: Path, destination: Path) -> None:
    def info(name: str, compression: int) -> zipfile.ZipInfo:
        record = zipfile.ZipInfo(name, FIXED_ZIP_TIME)
        record.compress_type = compression
        record.create_system = 3
        record.external_attr = 0o100644 << 16
        return record

    with zipfile.ZipFile(destination, "w") as archive:
        archive.writestr(info("mimetype", zipfile.ZIP_STORED), b"application/epub+zip")
        for path in sorted(unpacked.rglob("*"), key=lambda item: item.relative_to(unpacked).as_posix()):
            if path.is_file() and path.relative_to(unpacked).as_posix() != "mimetype":
                archive.writestr(info(path.relative_to(unpacked).as_posix(), zipfile.ZIP_DEFLATED), path.read_bytes())


def load_reader(repo: Path, slug: str) -> dict:
    configuration = json.loads((repo / "epub" / "readers.json").read_text(encoding="utf-8"))
    check(configuration["source_revision"] == SOURCE_REVISION, "Reader configuration revision drift")
    matches = [reader for reader in configuration["readers"] if reader["slug"] == slug]
    check(len(matches) == 1, "Reader slug does not resolve uniquely")
    return matches[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("slug")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--state", type=Path, help="Receipt directory; defaults to build/ in this source tree")
    parser.add_argument('--epub',type=Path,help='Actual working EPUB; defaults to the current package/combination receipt')
    parser.add_argument('--generation-inputs',type=Path,help='Exact actual pre-conversion-derived generation receipt')
    parser.add_argument(
        "--epubcheck-jar",
        type=Path,
        default=Path(os.environ["EPUBCHECK_JAR"]) if os.environ.get("EPUBCHECK_JAR") else None,
        help="Path to the pinned EPUBCheck 5.3.0 JAR (or set EPUBCHECK_JAR).",
    )
    args = parser.parse_args()
    repo = args.repo.resolve()
    state = (args.state or repo / "build").resolve()
    state.mkdir(parents=True, exist_ok=True)
    (state/'EPUB-AUDIT-LAUNCH.json').write_text(json.dumps({'started_utc':datetime.now(timezone.utc).isoformat(),'critical':True,'memory_cap':None,'scope':'Audit the actual source-bound working EPUB, current exact vocabulary references and independently rebuilt ZIP; no publication or substantive/native approval'},indent=2)+'\n',encoding='utf-8')
    reader = load_reader(repo, args.slug)
    package_path=state/('EPUB-PACKAGE-COMPLETE_722.json' if reader['slug']=='complete-722' else f"EPUB-PACKAGE-{reader['slug'].upper().replace('-','_')}-RECEIPT.json")
    packaged=read_generation(package_path) if package_path.is_file() else {}
    epub=(args.epub or Path(packaged.get('epub',{}).get('path','')))
    epub=(epub if epub.is_absolute() else repo/epub).resolve()
    generation_path=args.generation_inputs or Path(packaged.get('generation_inputs',{}).get('path',''))
    check(generation_path.is_file(),'Exact actual EPUB generation input receipt missing; historical EPUB cannot inherit current source approval')
    generation=verify_package(repo,generation_path,reader,epub)
    generation_sha=input_sha(generation_path)
    check(epub.is_file(), f"EPUB does not exist: {epub}")
    epubcheck_jar = args.epubcheck_jar
    check(epubcheck_jar is not None and epubcheck_jar.is_file(), "Pinned EPUBCheck 5.3.0 JAR is unavailable")

    allowed_root = (state / "epub-audit-work").resolve()
    allowed_root.mkdir(parents=True,exist_ok=True)
    audit_root=Path(tempfile.mkdtemp(prefix=reader['slug']+'-',dir=allowed_root)).resolve()
    check(audit_root.parent == allowed_root, "Audit extraction path escaped its state root")

    with zipfile.ZipFile(epub) as archive:
        entries = archive.infolist()
        names = [entry.filename for entry in entries]
        check(len(names) == len(set(names)), "Duplicate ZIP entries")
        check(all(safe_zip_name(name) for name in names), "Unsafe ZIP entry")
        check(all((audit_root/name).resolve().is_relative_to(audit_root) for name in names),'ZIP extraction destination escaped audit directory')
        check(names and names[0] == "mimetype", "mimetype is not the first ZIP entry")
        check(entries[0].compress_type == zipfile.ZIP_STORED, "mimetype is compressed")
        check(archive.read("mimetype") == b"application/epub+zip", "mimetype payload is incorrect")
        archive.extractall(audit_root)

    container = parse_xml(audit_root / "META-INF" / "container.xml")
    rootfiles = container.xpath("./c:rootfiles/c:rootfile", namespaces={"c": CONTAINER})
    check(len(rootfiles) == 1, "Container does not declare exactly one rootfile")
    check(rootfiles[0].get("full-path") == "OEBPS/package.opf", "Unexpected OPF path")
    opf_path = audit_root / "OEBPS" / "package.opf"
    package = parse_xml(opf_path)
    ns = {"opf": OPF, "dc": DC}
    check(package.get("version") == "3.0", "Package is not EPUB 3")
    check(package.xpath("string(./opf:metadata/dc:language[1])", namespaces=ns) == "ta-IN", "Package language is not ta-IN")
    check(package.xpath("string(./opf:metadata/opf:meta[@property='rendition:layout'][1])", namespaces=ns) == "reflowable", "Package is not declared reflowable")
    check(package.xpath("string(./opf:spine/@page-progression-direction)", namespaces=ns) == "ltr", "Tamil page progression is not LTR")
    metadata_text = " ".join(package.xpath("./opf:metadata//text()", namespaces=ns))
    check(str(reader["unit_count"]) in metadata_text and "722" in metadata_text, "Honest bounded scope is missing from metadata")

    manifest_items = package.xpath("./opf:manifest/opf:item", namespaces=ns)
    manifest: dict[PurePosixPath, etree._Element] = {}
    id_map: dict[str, PurePosixPath] = {}
    for item in manifest_items:
        href = unquote(item.get("href", ""))
        path = PurePosixPath("OEBPS") / PurePosixPath(href)
        check(safe_zip_name(path.as_posix()), f"Unsafe manifest href: {href}")
        check(path not in manifest, f"Duplicate manifest href: {href}")
        manifest[path] = item
        item_id = item.get("id", "")
        check(item_id and item_id not in id_map, "Duplicate or missing manifest ID")
        id_map[item_id] = path
        check((audit_root / Path(*path.parts)).is_file(), f"Manifest resource is missing: {path}")

    actual_oebps = {
        PurePosixPath(path.relative_to(audit_root).as_posix())
        for path in (audit_root / "OEBPS").rglob("*")
        if path.is_file() and path != opf_path
    }
    check(set(manifest) == actual_oebps, "Manifest does not exactly cover OEBPS resources")
    nav_items = [path for path, item in manifest.items() if "nav" in item.get("properties", "").split()]
    check(nav_items == [PurePosixPath("OEBPS/nav.xhtml")], "Exactly one navigation document is required")

    spine_ids = package.xpath("./opf:spine/opf:itemref/@idref", namespaces=ns)
    check(spine_ids and all(item_id in id_map for item_id in spine_ids), "Spine references an unknown manifest item")
    spine_paths = [id_map[item_id] for item_id in spine_ids]
    xhtml_paths = sorted(path for path, item in manifest.items() if item.get("media-type") == "application/xhtml+xml")
    expected_spine = set(xhtml_paths) - {PurePosixPath("OEBPS/nav.xhtml")}
    check(set(spine_paths) == expected_spine and len(spine_paths) == len(expected_spine), "Spine does not exactly cover readable XHTML")

    roots: dict[PurePosixPath, etree._Element] = {}
    ids_by_path: dict[PurePosixPath, set[str]] = {}
    math_count = 0
    svg_count = 0
    image_count = 0
    tamil_characters = 0
    source_leaks: list[str] = []
    navigation_links = 0
    for path in xhtml_paths:
        root = parse_xml(audit_root / Path(*path.parts))
        roots[path] = root
        check(etree.QName(root).namespace == XHTML and etree.QName(root).localname == "html", f"Invalid XHTML root: {path}")
        check(root.get("lang") == "ta-IN" and root.get(f"{{{XML}}}lang") == "ta-IN", f"Language metadata missing: {path}")
        check(root.get("dir") == "ltr", f"Direction metadata missing: {path}")
        ids = [value for value in root.xpath(".//@id") if value]
        check(len(ids) == len(set(ids)), f"Duplicate IDs: {path}")
        ids_by_path[path] = set(ids)
        check(not root.xpath(".//*[local-name()='script' or local-name()='iframe' or local-name()='object' or local-name()='embed']"), f"Active content found: {path}")
        text = " ".join(root.itertext())
        tamil_characters += len(TAMIL_RE.findall(text))
        if SOURCE_LEAK_RE.search(text):
            source_leaks.append(path.as_posix())
        maths = root.xpath(".//*[local-name()='math']")
        check(all(etree.QName(node).namespace == MATHML for node in maths), f"Non-native MathML: {path}")
        has_math = bool(maths)
        properties = manifest[path].get("properties", "").split()
        check(("mathml" in properties) == has_math, f"MathML manifest property mismatch: {path}")
        math_count += len(maths)
        svgs = root.xpath(".//*[local-name()='svg']")
        check(all(etree.QName(node).namespace == SVG for node in svgs), f"Invalid inline SVG namespace: {path}")
        check(
            all(
                node.get("aria-label")
                or node.get("aria-labelledby")
                or node.xpath("./*[local-name()='title'][normalize-space()]")
                for node in svgs
            ),
            f"Inline SVG lacks a textual description: {path}",
        )
        has_svg = bool(svgs)
        check(("svg" in properties) == (has_svg or path.suffix.lower() == ".svg"), f"SVG manifest property mismatch: {path}")
        svg_count += len(svgs)
        images = root.xpath(".//*[local-name()='img']")
        check(all(node.get("alt") is not None for node in images), f"Image lacks alt text: {path}")
        image_count += len(images)
        if path == PurePosixPath("OEBPS/nav.xhtml"):
            navigation_links = len(root.xpath(".//*[local-name()='nav']//*[local-name()='a'][@href]"))

    check(not source_leaks, f"Raw TeX leaked into visible XHTML: {source_leaks}")
    check(tamil_characters >= 100, "EPUB contains too little Tamil text")
    check(math_count > 0, "Technical reader contains no native MathML")
    check(navigation_links >= 3, "Navigation document is too sparse")

    for current, root in roots.items():
        for node in root.xpath(".//*[@href or @src]"):
            for attribute in ("href", "src"):
                reference = node.get(attribute)
                if not reference:
                    continue
                resolved = target_for(current, reference)
                if attribute == "src":
                    split = urlsplit(reference)
                    check(not split.scheme and not split.netloc and not reference.startswith("//"), f"Remote embedded resource: {current} -> {reference}")
                if resolved is None:
                    continue
                target, fragment = resolved
                check(target in manifest or target == PurePosixPath("OEBPS/package.opf"), f"Broken local resource link: {current} -> {reference}")
                if fragment:
                    check(fragment in ids_by_path.get(target, set()), f"Broken fragment link: {current} -> {reference}")

    for css_path, item in manifest.items():
        if item.get("media-type") != "text/css":
            continue
        text = (audit_root / Path(*css_path.parts)).read_text(encoding="utf-8-sig", errors="strict")
        for _, reference in CSS_URL_RE.findall(text):
            if reference.startswith("data:"):
                continue
            split = urlsplit(reference)
            check(not split.scheme and not split.netloc and not reference.startswith("//"), f"Remote CSS resource: {css_path} -> {reference}")
            resolved = target_for(css_path, reference)
            if resolved is not None:
                check(resolved[0] in manifest, f"Broken CSS resource link: {css_path} -> {reference}")

    crosswalk_path = state / f"EPUB-SOURCE-CROSSWALK-{reader['slug'].upper().replace('-', '_')}.json"
    crosswalk = json.loads(crosswalk_path.read_text(encoding="utf-8"))
    expected_ids = configured_unit_ids(reader)
    actual_ids = [unit["unit_id"] for unit in crosswalk["units"]]
    check(actual_ids == expected_ids, "Source crosswalk unit coverage drift")
    check(crosswalk["source_revision"] == SOURCE_REVISION, "Source crosswalk revision drift")
    parity = crosswalk.get("reference_pdf_vocabulary")
    crosswalk_sha=input_sha(crosswalk_path)
    if not crosswalk["literal_tamil_visible_coverage_pass"]:
        check(reader["slug"] in {"complete-main", "complete-722"} and parity is not None, "Literal Tamil source coverage failed without rendered-PDF parity")
    if parity is not None:
        check(parity["pass"] and not parity["pdf_tokens_missing_from_epub"], "Rendered-PDF Tamil vocabulary parity failed")
        pdf_relative = PurePosixPath(parity["pdf"]["path"])
        expected_pdf = {
            "complete-main": "build/tamil-complete.pdf",
            "complete-722": "build/openlogic-ta-Taml-IN-current-722.pdf",
        }[reader["slug"]]
        check(pdf_relative.as_posix() == expected_pdf, "Rendered-PDF parity uses an unexpected reader")
        check(safe_zip_name(pdf_relative.as_posix()), "Unsafe reference PDF path")
        pdf_path = repo / Path(*pdf_relative.parts)
        pdf_bytes = pdf_path.read_bytes()
        check(len(pdf_bytes) == parity["pdf"]["bytes"] and sha256(pdf_bytes) == parity["pdf"]["sha256"], "Validated reference PDF drift")
        extracted = subprocess.run(
            ["pdftotext", "-enc", "UTF-8", "-layout", str(pdf_path), "-"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        check(extracted.returncode == 0, "Independent PDF text extraction failed")
        pdf_words = set(TAMIL_WORD_RE.findall(unicodedata.normalize("NFC", extracted.stdout.decode("utf-8"))))
        content_paths = (
            [PurePosixPath("OEBPS/content/complete-main.xhtml")]
            if reader["slug"] == "complete-main" else [
                PurePosixPath("OEBPS/main/content/complete-main.xhtml"),
                PurePosixPath("OEBPS/appendix/content/complete-companion.xhtml"),
            ]
        )
        epub_words: set[str] = set()
        for content_path in content_paths:
            check(content_path in roots, f"EPUB content document is missing: {content_path}")
            body = roots[content_path].find(f"{{{XHTML}}}body")
            check(body is not None, f"EPUB body is missing: {content_path}")
            epub_words.update(rendered_tamil_words(body))
        renewed=reference_pdf_vocabulary(repo,reader,' '.join(sorted(epub_words)),Path(parity['state_directory']),Path(parity['main_snapshot']),Path(parity['companion_snapshot']) if parity.get('companion_snapshot') else None,Path(parity['combined_receipt']) if parity.get('combined_receipt') else None)
        check(renewed['verified_build_bindings']==parity['verified_build_bindings'] and renewed['pdf']==parity['pdf'],'Exact current PDF vocabulary reference changed')
        check(not pdf_words - epub_words, f"EPUB lacks {len(pdf_words - epub_words)} rendered-PDF Tamil words")
        check(len(pdf_words) == parity["pdf_distinct_tokens"] and len(epub_words) == parity["epub_distinct_tokens"], "PDF vocabulary receipt drift")
    else:
        check(not crosswalk["literal_tamil_failing_units"], "Crosswalk contains failing units")
    verified_translation_files: set[str] = set()
    for unit in crosswalk["units"]:
        for file in unit["translation_files"]:
            relative = file["path"]
            if relative in verified_translation_files:
                continue
            payload = (repo / Path(*PurePosixPath(relative).parts)).read_bytes()
            check(len(payload) == file["bytes"] and sha256(payload) == file["sha256"], f"Translation source hash drift: {relative}")
            verified_translation_files.add(relative)

    check(not any(path.suffix.lower() == ".pdf" for path in manifest), "EPUB embeds a PDF")
    page_image_pattern = re.compile(r"(?:^|[-_])(?:page|sheet)[-_]?\d+", re.IGNORECASE)
    check(not any(page_image_pattern.search(path.stem) for path in manifest if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}), "EPUB appears to contain rasterized pages")

    replay = audit_root.with_name(audit_root.name+'-replay.epub')
    rebuild_zip(audit_root, replay)
    check(replay.read_bytes() == epub.read_bytes(), "EPUB is not reproducible from its unpacked payload")

    epubcheck_json = state / f"EPUBCHECK-{reader['slug'].upper().replace('-', '_')}.json"
    process = subprocess.run(
        ["java", "-jar", str(epubcheck_jar), str(epub), "--json", str(epubcheck_json)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    )
    check(process.returncode == 0, f"EPUBCheck failed with exit code {process.returncode}: {process.stdout[-2000:]}")
    epubcheck = json.loads(epubcheck_json.read_text(encoding="utf-8-sig"))
    messages = epubcheck.get("messages", [])
    check(messages == [], f"EPUBCheck reported {len(messages)} message(s)")
    checker_version = epubcheck.get("checker", {}).get("checkerVersion")
    check(checker_version == "5.3.0", f"Unexpected EPUBCheck version: {checker_version}")
    verify_package(repo,generation_path,reader,epub)
    check(input_sha(generation_path)==generation_sha and input_sha(crosswalk_path)==crosswalk_sha,'Generation or source crosswalk changed during audit')

    receipt = {
        "schema": "openlogic-tamil-epub-audit/1",
        "generation_inputs_sha256":generation_sha,
        "generation_inputs":{"path":str(generation_path),"sha256":generation_sha},
        "source_crosswalk_sha256":crosswalk_sha,
        "audit_work":str(audit_root),
        "release_ready":False,
        "audited_utc": datetime.now(timezone.utc).isoformat(),
        "status": "pass",
        "reader": reader,
        "source_revision": SOURCE_REVISION,
        "epub": identify(epub),
        "epubcheck": {
            "version": checker_version,
            "jar": identify(epubcheck_jar),
            "report": identify(epubcheck_json),
            "messages": 0,
            "exit_code": process.returncode,
        },
        "structural": {
            "zip_entries": len(names),
            "manifest_resources": len(manifest),
            "spine_documents": len(spine_paths),
            "xhtml_documents": len(xhtml_paths),
            "navigation_links": navigation_links,
            "native_mathml_roots": math_count,
            "inline_svg_roots": svg_count,
            "images": image_count,
            "tamil_characters": tamil_characters,
            "active_content": 0,
            "raw_tex_leaks": 0,
            "broken_local_links": 0,
            "missing_image_alternatives": 0,
            "embedded_pdfs": 0,
            "rasterized_page_images": 0,
        },
        "source_coverage": {
            "declared_range": crosswalk["declared_range"],
            "declared_units": crosswalk["declared_unit_count"],
            "exact_unit_ids": len(actual_ids),
            "translation_files_hash_verified": len(verified_translation_files),
            "literal_tamil_source_distinct_tokens": crosswalk["literal_tamil_source_distinct_tokens"],
            "nonvisible_literal_tamil_distinct_tokens": len(crosswalk["literal_tamil_missing_distinct_tokens"]),
            "rendered_pdf_vocabulary_parity": bool(parity and parity["pass"]),
            "component_epub_sha256": crosswalk.get("component_epub_sha256"),
        },
        "reproducible_zip": True,
        "human_accessibility_certification_claimed": False,
        "independent_human_translation_review_claimed": False,
    }
    receipt_path = state / f"EPUB-AUDIT-{reader['slug'].upper().replace('-', '_')}.json"
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k:receipt[k] for k in ['status','epub','generation_inputs','source_coverage']},ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise
