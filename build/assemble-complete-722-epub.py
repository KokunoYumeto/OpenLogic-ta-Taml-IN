#!/usr/bin/env python3
"""Assemble the audited main and appendix EPUB bodies into one 722-unit reader."""

from __future__ import annotations

import argparse
import json
import re
import tempfile
import uuid
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from lxml import etree

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "epub"))
from package_epub import (  # noqa: E402
    EPUB, MATHML, SVG, XHTML, XML, PUBLIC_COMPANION_PDF_URL,
    configured_unit_ids, css_payload, deterministic_zip, file_record,
    load_configuration, reference_pdf_vocabulary, segment_inventory,
    visible_body_text, write_container, write_opf, write_scope_page,
    write_title_page,
)
from generation_inputs import verify_package, finish_combined

COMPONENTS = (
    ("complete-main", "main", "695 அலகுகளைக் கொண்ட முதன்மை நூல்"),
    ("complete-companion", "appendix", "27 மாற்று மூலப்பிரிவு அலகுகளின் இணைப்பு"),
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def load_audit(repo: Path, state: Path, name: str) -> dict:
    path = state / name
    if not path.is_file():
        path = repo / "evidence" / name
    require(path.is_file(), f"Missing component EPUB audit: {name}")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify_component_generation(repo: Path, path: Path, reader: dict, audit: dict) -> dict:
    """Require audit-bound generation inputs; old vocabulary inventories cannot supply them."""
    require(path.is_file(), f"Missing exact component EPUB generation inputs: {path.name}")
    identity = file_record(path)
    require(audit.get("generation_inputs_sha256") == identity["sha256"], "Component audit does not bind the generation input receipt")
    generation = json.loads(path.read_text(encoding="utf-8-sig"))
    require(generation.get("schema") == "openlogic-tamil-epub-generation-inputs/1" and generation.get("status") == "verified", "Component generation inputs have not been verified")
    require(generation.get("source_revision") == "9620cc73f9c8e0ad003c514a5d3748f29611c4c0", "Component generation frozen revision mismatch")
    require(generation.get("reader_slug") == reader["slug"] and generation.get("unit_ids") == configured_unit_ids(reader), "Component generation unit selection mismatch")
    require(generation.get("epub", {}).get("sha256") == audit["epub"]["sha256"] and generation["epub"].get("bytes") == audit["epub"]["bytes"], "Component generation receipt refers to another EPUB")
    verify_package(repo,path,reader,Path(generation['epub']['path']))
    inputs = generation.get("inputs", {})
    require(isinstance(inputs, dict) and bool(inputs), "Component generation has no captured inputs")
    require("epub/readers.json" in inputs and any(name.startswith("build/") and name.endswith(".tex") for name in inputs), "Component generation omits reader configuration or its TeX master")
    source_units = generation.get("source_units", [])
    require([row.get("unit_id") for row in source_units] == configured_unit_ids(reader), "Component generation lacks ordered source-unit bindings")
    manifest_path = repo / "evidence" / "SOURCE_MANIFEST.jsonl"
    if not manifest_path.exists():
        manifest_path = repo / "evidence" / "source-manifest.jsonl"
    require(manifest_path.is_file() and file_record(manifest_path)["sha256"] == "5a6fef5c16c15a5b2f90f874c268512cfd6ed2e846bdfa850a67304a4c05a155", "Frozen source manifest is absent or changed")
    frozen = {row["unit_id"]: row for row in map(json.loads, manifest_path.read_text(encoding="utf-8-sig").splitlines())}
    for row in source_units:
        require(safe_name(row.get("source_path", "")), "Unsafe component source path")
        require(row["source_path"] == frozen[row["unit_id"]]["source_path"] and row.get("source_sha256") == frozen[row["unit_id"]]["source_sha256"], "Component generation does not use the exact frozen source unit")
        for prefix, field in [("upstream/", "source_sha256"), ("translation/", "translation_sha256")]:
            name = prefix + row["source_path"]
            require(name in inputs and inputs[name] == row.get(field), "Component generation omits an exact source or target input")
    for name, expected in inputs.items():
        require(safe_name(name), "Unsafe component generation input path")
        current = (repo / name).resolve()
        require(current.is_relative_to(repo.resolve()) and current.is_file(), "Component generation input is outside the project or missing")
        require(file_record(current)["sha256"] == expected, "Component EPUB generation input changed: " + name)
    return {"path": str(path), "sha256": identity["sha256"], "inputs": inputs, "epub_sha256": generation["epub"]["sha256"], "credit": "Exact audited generation identity only; no native, all-page visual or independent semantic approval"}


def safe_name(name: str) -> bool:
    path = PurePosixPath(name)
    return bool(name) and not name.startswith(("/", "\\")) and "\\" not in name and ':' not in name and all(part not in {"", ".", ".."} for part in name.split('/'))


def replace_text_once(root: etree._Element, old: str, new: str) -> None:
    matches = 0
    for node in root.iter():
        for field in ("text", "tail"):
            value = getattr(node, field)
            if value and old in value:
                matches += value.count(old)
                setattr(node, field, value.replace(old, new))
    require(matches == 1, f"Expected exactly one companion introduction phrase: {old}")


def link_alpha_reference(repo: Path, generation_path: Path, main_body: Path,
                         companion: etree._Element) -> None:
    """Connect the companion reference to the matching main EPUB definition."""
    markers = companion.xpath(
        ".//x:span[@class='ta-main-alpha-reference']", namespaces={"x": XHTML})
    source = repo / "translation/content/lambda-calculus/syntax/conversion.tex"
    count = source.read_text(encoding="utf-8-sig").count(r"\olref[lam][syn][alp]{defn:aconv}")
    require(len(markers) == count, "Companion alpha-conversion reference count changed")
    if not markers:
        return
    require(count == 1, "Expected one companion alpha-conversion reference")
    generation = json.loads(generation_path.read_text(encoding="utf-8-sig"))
    proof_path = Path(generation["html_generation"]["path"])
    require(file_record(proof_path)["sha256"] == generation["html_generation"]["sha256"],
            "Main HTML generation proof changed")
    proof = json.loads(proof_path.read_text(encoding="utf-8-sig"))
    aux = (repo / proof["html_directory"]).parent / "aux/complete-main.aux"
    require(file_record(aux)["sha256"] == proof["generated_inputs"].get(aux.relative_to(repo).as_posix()),
            "Main HTML label data is not bound to generation")
    anchors = re.findall(
        r"(?m)^\\newlabel\{lam:syn:alp:defn:aconv\}\{\{\\rEfLiNK\{([A-Za-z0-9_.:-]+)\}",
        aux.read_text(encoding="utf-8-sig"))
    require(len(anchors) == 1, "Cannot locate the main EPUB alpha-conversion definition")
    destination = etree.parse(str(main_body))
    require(len(destination.xpath("//*[@id=$id]", id=anchors[0])) == 1,
            "Main EPUB alpha-conversion destination is missing or duplicated")
    marker = markers[0]
    for nested in marker.xpath(".//x:a", namespaces={"x": XHTML}):
        nested.tag = f"{{{XHTML}}}span"
        nested.attrib.pop("href", None)
    marker.tag = f"{{{XHTML}}}a"
    marker.attrib.pop("class")
    marker.set("href", "../../main/content/complete-main.xhtml#" + anchors[0])


def write_navigation(path: Path, reader: dict, components: list[dict]) -> None:
    root = etree.Element(f"{{{XHTML}}}html", nsmap={None: XHTML, "epub": EPUB})
    root.set("lang", "ta-IN")
    root.set(f"{{{XML}}}lang", "ta-IN")
    root.set("dir", "ltr")
    head = etree.SubElement(root, f"{{{XHTML}}}head")
    etree.SubElement(head, f"{{{XHTML}}}meta", charset="utf-8")
    etree.SubElement(head, f"{{{XHTML}}}title").text = "பொருளடக்கம்"
    etree.SubElement(head, f"{{{XHTML}}}link", rel="stylesheet", type="text/css", href="styles/reader.css")
    body = etree.SubElement(root, f"{{{XHTML}}}body")
    nav = etree.SubElement(body, f"{{{XHTML}}}nav")
    nav.set(f"{{{EPUB}}}type", "toc")
    nav.set("id", "toc")
    etree.SubElement(nav, f"{{{XHTML}}}h1").text = "பொருளடக்கம்"
    ordered = etree.SubElement(nav, f"{{{XHTML}}}ol")
    title = etree.SubElement(ordered, f"{{{XHTML}}}li")
    etree.SubElement(title, f"{{{XHTML}}}a", href="title.xhtml#title").text = reader["title"]
    for component in components:
        item = etree.SubElement(ordered, f"{{{XHTML}}}li")
        etree.SubElement(item, f"{{{XHTML}}}a", href=component["href"]).text = component["label"]
        child_list = etree.SubElement(item, f"{{{XHTML}}}ol")
        for heading in component["headings"]:
            child = etree.SubElement(child_list, f"{{{XHTML}}}li")
            child.set("class", f"level-{heading['level']}")
            etree.SubElement(child, f"{{{XHTML}}}a", href=component["href"] + "#" + heading["id"]).text = heading["label"]
    scope = etree.SubElement(ordered, f"{{{XHTML}}}li")
    etree.SubElement(scope, f"{{{XHTML}}}a", href="scope.xhtml#scope").text = "722 அலகுகளின் மூலப் பொருத்தப் பட்டியல்"
    path.write_bytes(etree.tostring(root, encoding="utf-8", xml_declaration=True, doctype="<!DOCTYPE html>"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--state", type=Path, help="Receipt directory; defaults to build/ in this source tree")
    parser.add_argument("--main-generation", type=Path, help="Audit-bound main component generation inputs")
    parser.add_argument("--companion-generation", type=Path, help="Audit-bound companion component generation inputs")
    parser.add_argument("--output", type=Path, help="Working EPUB output; defaults to epub/working/ without replacing released readers")
    parser.add_argument('--main-snapshot',type=Path,required=True,help='Exact current main PDF build verification for combined vocabulary comparison')
    parser.add_argument('--companion-snapshot',type=Path,required=True,help='Exact current companion PDF build verification')
    parser.add_argument('--combined-reader-receipt',type=Path,required=True,help='Exact current combined PDF assembly receipt')
    args = parser.parse_args()
    repo = args.repo.resolve()
    state = (args.state or repo / "build").resolve()
    state.mkdir(parents=True, exist_ok=True)
    (state / "COMPLETE-722-EPUB-ASSEMBLY-LAUNCH.json").write_text(json.dumps({"started_utc": datetime.now(timezone.utc).isoformat(), "critical": True, "memory_cap": None, "reason": "Required exact-input current EPUB combination; historical component audits cannot approve changed translations.", "process_scope": "This local combiner only; no TeX, Git, network publication, messages or workers.", "verification": "Audit-bound component generation receipts, current captured source/master/configuration inputs and exact EPUB identities before staging; independent final EPUB audit remains required."}, indent=2) + "\n", encoding="utf-8")
    _, reader = load_configuration(repo, "complete-722")
    main_qa = load_audit(repo, state, "EPUB-AUDIT-COMPLETE_MAIN.json")
    appendix_qa = load_audit(repo, state, "EPUB-AUDIT-COMPLETE_COMPANION.json")
    qa_by_slug = {"complete-main": main_qa, "complete-companion": appendix_qa}
    require(all(qa["status"] == "pass" and qa["epubcheck"]["messages"] == 0 for qa in qa_by_slug.values()), "Component EPUB audit is incomplete")
    generations = {}
    for slug, supplied, name in [("complete-main", args.main_generation, "EPUB-GENERATION-INPUTS-COMPLETE_MAIN.json"), ("complete-companion", args.companion_generation, "EPUB-GENERATION-INPUTS-COMPLETE_COMPANION.json")]:
        _, component_reader = load_configuration(repo, slug)
        path = supplied.resolve() if supplied else Path(qa_by_slug[slug].get('generation_inputs',{}).get('path',str(state/name)))
        generations[slug] = verify_component_generation(repo, path, component_reader, qa_by_slug[slug])
        source = Path(qa_by_slug[slug]['epub']['path']).resolve()
        require(source.is_file() and source.stat().st_size == qa_by_slug[slug]["epub"]["bytes"] and file_record(source)["sha256"] == qa_by_slug[slug]["epub"]["sha256"], f"Audited {slug} EPUB changed")
    work = (repo / "epub" / "work" / "complete-722").resolve()
    require(work.is_relative_to(repo), "EPUB staging directory resolves outside the project")
    work.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="current-", dir=work))
    require(staging.resolve().is_relative_to(work), "EPUB staging escaped its checked directory")
    oebps = staging / "OEBPS"
    oebps.mkdir(parents=True)
    (staging / "mimetype").write_bytes(b"application/epub+zip")
    (oebps / "styles").mkdir()
    (oebps / "styles" / "reader.css").write_bytes(css_payload())

    records: list[dict] = []
    visible: list[str] = []
    for slug, prefix, label in COMPONENTS:
        qa = qa_by_slug[slug]
        _, component_reader = load_configuration(repo, slug)
        source = Path(qa['epub']['path']).resolve()
        require(source.is_file() and source.stat().st_size == qa["epub"]["bytes"] and file_record(source)["sha256"] == qa["epub"]["sha256"], f"Audited {slug} EPUB changed")
        with zipfile.ZipFile(source) as archive:
            names = archive.namelist()
            require(len(names) == len(set(names)) and all(safe_name(name) for name in names), f"Unsafe component EPUB: {slug}")
            for name in names:
                if not name.startswith("OEBPS/") or name in {"OEBPS/package.opf", "OEBPS/nav.xhtml", "OEBPS/title.xhtml", "OEBPS/scope.xhtml"}:
                    continue
                relative = PurePosixPath(name).relative_to("OEBPS")
                destination = oebps / prefix / Path(*relative.parts)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(archive.read(name))

        body_path = oebps / prefix / "content" / f"{slug}.xhtml"
        root = etree.parse(str(body_path)).getroot()
        body = root.find(f"{{{XHTML}}}body")
        require(body is not None, f"Component body missing: {slug}")
        if slug == "complete-main":
            links = root.xpath(".//*[@href]" )
            matching = [node for node in links if node.get("href") == PUBLIC_COMPANION_PDF_URL]
            require(len(matching) == 1, "Main EPUB companion link changed")
            matching[0].set("href", "../../appendix/content/complete-companion.xhtml")
        else:
            link_alpha_reference(repo, Path(generations["complete-main"]["path"]),
                                 oebps / "main/content/complete-main.xhtml", root)
            replace_text_once(root, "முதன்மை EPUB வாசிப்பு நூல் தனியாக வழங்கப்படுகிறது.", "முதன்மை வாசிப்பு நூல் இதற்கு முன் இடம்பெறுகிறது.")
            replace_text_once(root, "முதன்மை நூலின் இடங்களைச் சுட்டுகின்றன.", "முதன்மை நூலுக்கும் உரியவை.")
        body_path.write_bytes(etree.tostring(root, encoding="utf-8", xml_declaration=True, doctype="<!DOCTYPE html>"))
        visible.append(visible_body_text(body))

        headings: list[dict] = []
        for node in body.xpath(".//*[self::x:h1 or self::x:h2 or self::x:h3]", namespaces={"x": XHTML}):
            label_text = " ".join("".join(node.itertext()).split())
            if label_text and node.get("id"):
                headings.append({"level": int(etree.QName(node).localname[1]), "id": node.get("id"), "label": label_text})
        records.append({"slug": slug, "label": label, "href": f"{prefix}/content/{slug}.xhtml", "headings": headings,
                        "input": {"path": source.relative_to(repo).as_posix(), **file_record(source)}})

    crosswalk = segment_inventory(repo, reader, " ".join(visible), state)
    require([row["unit_id"] for row in crosswalk["units"]] == configured_unit_ids(reader), "Combined EPUB does not cover 722 distinct units")
    crosswalk["reference_pdf_vocabulary"] = reference_pdf_vocabulary(repo, reader, " ".join(visible),state,args.main_snapshot,args.companion_snapshot,args.combined_reader_receipt)
    require(crosswalk["reference_pdf_vocabulary"] is not None and crosswalk["reference_pdf_vocabulary"]["pass"], "Combined EPUB omits Tamil vocabulary visible in the validated 722-unit PDF")
    crosswalk["component_epub_sha256"] = {row["slug"]: row["input"]["sha256"] for row in records}

    write_title_page(oebps / "title.xhtml", reader)
    write_scope_page(oebps / "scope.xhtml", reader, crosswalk)
    write_navigation(oebps / "nav.xhtml", reader, records)
    resources = sorted(
        (PurePosixPath(path.relative_to(oebps).as_posix()) for path in oebps.rglob("*") if path.is_file() and path.name != "package.opf"),
        key=lambda value: value.as_posix(),
    )
    spine = [PurePosixPath("title.xhtml"), PurePosixPath("main/content/complete-main.xhtml"), PurePosixPath("appendix/content/complete-companion.xhtml"), PurePosixPath("scope.xhtml")]
    math_paths, svg_paths = set(), set()
    for relative in resources:
        if relative.suffix != ".xhtml":
            continue
        document = etree.parse(str(oebps / Path(*relative.parts))).getroot()
        if document.xpath(".//*[local-name()='math' and namespace-uri()=$ns]", ns=MATHML):
            math_paths.add(relative)
        if document.xpath(".//*[local-name()='svg' and namespace-uri()=$ns]", ns=SVG):
            svg_paths.add(relative)
    write_opf(oebps / "package.opf", reader, resources, spine, math_paths, svg_paths, all_images_have_alt=False)
    write_container(staging)
    output = args.output.resolve() if args.output else repo / "epub" / "working" / reader["filename"]
    require(not output.resolve().is_relative_to((repo/'readers').resolve()),'Use a working output; historical released readers are preserved')
    output.parent.mkdir(parents=True, exist_ok=True)
    for slug, generation in generations.items():
        require(file_record(Path(generation["path"]))["sha256"] == generation["sha256"], "Component generation receipt changed during assembly")
        for name, expected in generation["inputs"].items():
            require(file_record(repo / name)["sha256"] == expected, "Component input changed during assembly: " + name)
        _, component_reader = load_configuration(repo, slug)
        require(file_record(Path(qa_by_slug[slug]['epub']['path']))["sha256"] == generation["epub_sha256"], "Component EPUB changed during assembly")
    epub_record = deterministic_zip(staging, output)
    generation_path=state/('EPUB-GENERATION-INPUTS-COMPLETE_722-'+uuid.uuid4().hex+'.json')
    finish_combined(repo,state,reader,[{'slug':slug,'generation':Path(generations[slug]['path']),'epub':Path(qa_by_slug[slug]['epub']['path'])} for slug,_,_ in COMPONENTS],output,generation_path,repo/'build/assemble-complete-722-epub.py')
    crosswalk_path = state / "EPUB-SOURCE-CROSSWALK-COMPLETE_722.json"
    crosswalk_path.write_text(json.dumps(crosswalk, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    receipt = {
        "schema": "openlogic-tamil-complete-722-epub-package/1",
        "built_utc": datetime.now(timezone.utc).isoformat(),
        "status": "packaged-awaiting-independent-audit",
        "source_revision": "9620cc73f9c8e0ad003c514a5d3748f29611c4c0",
        "reader": reader,
        "component_epubs": {row["slug"]: row["input"] for row in records},
        "component_generation_inputs": generations,
        "generation_inputs":{"path":str(generation_path),"sha256":file_record(generation_path)['sha256']},
        "release_ready": False,
        "all_images_have_verified_alt_text": False,
        "staging": str(staging),
        "source_units": 722,
        "navigation_headings": sum(len(row["headings"]) for row in records),
        "rendered_pdf_vocabulary": crosswalk["reference_pdf_vocabulary"],
        "crosswalk": {"path": crosswalk_path.name, **file_record(crosswalk_path)},
        "epub": {"path": output.relative_to(repo).as_posix() if output.is_relative_to(repo) else str(output), **epub_record},
    }
    (state / "EPUB-PACKAGE-COMPLETE_722.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k:receipt[k] for k in ['status','epub','generation_inputs','source_units']},ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
