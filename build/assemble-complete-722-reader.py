#!/usr/bin/env python3
"""Bind the validated 695-unit main PDF and 27-unit appendix into one reader.

The source TeX masters remain the editable authority. This operation combines
byte-bound PDF pages and turns cross-volume PDF links into local links within
the assembled reader. Layout scans do not establish full visual review.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, Fit, NameObject


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def load_evidence(repo: Path, state: Path, name: str) -> dict:
    path = state / name
    if not path.is_file():
        path = repo / "evidence" / name
    require(path.is_file(), f"Missing reader validation: {name}")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def resolve_pdf(repo: Path, value: Path | None, default: str) -> Path:
    path = value or Path(default)
    return (path if path.is_absolute() else repo / path).resolve()


def check_current_build(repo: Path, state: Path, path: Path, master: str, verification_path: Path) -> dict:
    verification_path=verification_path.resolve()
    require(verification_path.name.endswith('-BUILD-VERIFICATION.json'),'Expected an explicit exact-build verification snapshot')
    verification=json.loads(verification_path.read_text(encoding='utf-8-sig'))
    require(verification.get('status','').startswith('PASS for exact project snapshot'),'Build snapshot has not passed verification')
    plan_path=verification_path.with_name(verification_path.name.replace('-BUILD-VERIFICATION.json','-BUILD-INPUTS.json'))
    plan=json.loads(plan_path.read_text(encoding='utf-8-sig'))
    require(verification.get('input_snapshot_sha256')==sha256(plan_path),'Build verification does not bind this input manifest')
    receipt_name=plan['receipt']
    require(Path(receipt_name).name==receipt_name,'Receipt must be a local basename')
    receipt_path=state/receipt_name
    require(receipt_path.is_file(), f"Fresh build receipt missing: {receipt_path}")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8-sig"))
    require(verification.get('receipt')==receipt_name and verification.get('receipt_sha256')==sha256(receipt_path),'Build receipt changed')
    require(receipt.get("status") == "built" and receipt.get("master") == master,
            f"Fresh build failed or came from another master: {master}")
    passes = receipt.get("passes", [])
    expected_passes = plan.get("expected_engine_passes", 3)
    require(expected_passes in (3, 4) and
            [(row.get("pass"), row.get("exit_code")) for row in passes] ==
            [(number, 0) for number in range(1, expected_passes + 1)],
            f"Fresh build lacks the prepared successful passes: {master}")
    require(receipt.get('bibliography',{}).get('exit_code')==0,'Bibliography build failed')
    expected=plan['project_input_bindings'];require(bool(expected),'Empty build-input snapshot')
    for relative,digest in expected.items():
        source=(repo/relative).resolve()
        require(source.is_relative_to(repo) and source.is_file() and sha256(source)==digest,'Changed build input: '+relative)
    require('build/'+master in expected,'Build master absent from snapshot')
    if master=='tamil-source-companion.tex':
        require(expected.get('build/tamil-complete.aux')==sha256(repo/'build/tamil-complete.aux'),'Companion snapshot lacks actual main auxiliary binding')
    require(Path(verification['pdf_path']).resolve()==path and path==(repo/'build'/master).with_suffix('.pdf'),'Snapshot PDF path mismatch')
    require(verification['pdf_sha256']==sha256(path),'Snapshot PDF changed')
    for suffix,field in [('.fls','recorder_sha256'),('.log','log_sha256'),('.aux','auxiliary_sha256')]:
        require(verification.get(field)==sha256((repo/'build'/master).with_suffix(suffix)),'Build artifact mismatch: '+field)
    import re
    log=(repo/'build'/master).with_suffix('.log').read_text(encoding='utf-8-sig',errors='replace')
    require(not re.search(r'Missing character:|LaTeX Warning:.*undefined|Package open-logic-tokenize Warning:.*undefined|Rerun to get|Fatal error|^!',log,re.I|re.M),'Unresolved actual build diagnostics')
    translated_inputs=set()
    for line in (repo/'build'/master).with_suffix('.fls').read_text(encoding='utf-8-sig',errors='replace').splitlines():
        if not line.startswith('INPUT ') or '<USERPROFILE>' in line:continue
        loaded=(repo/'build'/line[6:]).resolve()
        if loaded.is_relative_to(repo):
            relative=loaded.relative_to(repo).as_posix()
            require(not relative.startswith('upstream/content/'),'English source content loaded')
            if relative.startswith('translation/content/'):translated_inputs.add(relative)
            if not relative.startswith('build/'):require(relative in expected,'Uncaptured actual project input: '+relative)
    return {'verification_sha256':sha256(verification_path),'input_snapshot_sha256':sha256(plan_path),'receipt_sha256':sha256(receipt_path),'translated_content_inputs':sorted(translated_inputs)}


def named_page(reader: PdfReader, destinations: dict, name: object) -> tuple[int, ArrayObject]:
    key = str(name)
    named = destinations.get(key)
    if named is None and key.startswith("/"):
        named = destinations.get(key[1:])
    require(named is not None, f"Unresolved component-local named destination: {name}")
    page_number = reader.get_destination_page_number(named)
    require(page_number is not None, f"Named destination has no source page: {name}")
    return page_number, named.dest_array


def append_outlines(writer: PdfWriter, reader: PdfReader, items: list,
                    parent: object, offset: int, records: list[dict]) -> None:
    latest = None
    for item in items:
        if isinstance(item, list):
            require(latest is not None, "Outline children have no parent")
            append_outlines(writer, reader, item, latest, offset, records)
            continue
        page = reader.get_destination_page_number(item)
        require(page is not None and 0 <= page < len(reader.pages),
                f"Original outline has no local page: {item}")
        flags = int(item.get("/F", 0))
        color_array = item.get("/C")
        color = tuple(float(value) for value in color_array) if color_array else None
        count = item.get("/Count")
        latest = writer.add_outline_item(
            item.title, offset + page, parent=parent, color=color,
            bold=bool(flags & 2), italic=bool(flags & 1), fit=Fit.fit(),
            is_open=count is None or int(count) >= 0,
        )
        records.append({"title": item.title, "source_page": page + 1,
                        "target_page": offset + page + 1})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--state", type=Path, help="Receipt directory; defaults to build/ in a fresh source ZIP")
    parser.add_argument("--main-pdf", type=Path, help="Freshly built main PDF; defaults to build/tamil-complete.pdf")
    parser.add_argument("--companion-pdf", type=Path, help="Freshly built companion PDF; defaults to build/tamil-source-companion.pdf")
    parser.add_argument("--validation", choices=("current-build", "release-pinned"), default="current-build")
    parser.add_argument('--main-snapshot',type=Path,help='Exact current main build verification; required for current-build')
    parser.add_argument('--companion-snapshot',type=Path,help='Exact current companion build verification; required for current-build')
    parser.add_argument('--output',type=Path,help='Separate output artifact; defaults to build/ and preserves released reader files')
    args = parser.parse_args()
    repo = args.repo.resolve()
    state = (args.state or repo / "build").resolve()
    state.mkdir(parents=True,exist_ok=True)
    (state/'COMPLETE-722-READER-CURRENT-LAUNCH.json').write_text(json.dumps({'started_utc':datetime.now(timezone.utc).isoformat(),'critical':True,'memory_cap':None,'reason':'Required source-bound complete reader assembly and cross-volume navigation repair.','process_scope':'This local Python PDF assembler and sequential PDF text extraction only; no TeX, Git, remote operations or tasks.','verification':'Exact current build snapshots and actual translated input partition, or historical release-pinned PDF identities and layout-scan hashes; independent page/navigation preservation and full visual QA remain separate.'},indent=2)+'\n',encoding='utf-8')
    if args.validation=='current-build':require(args.main_snapshot is not None and args.companion_snapshot is not None,'Current-build assembly requires both explicit build snapshots')
    assembly = load_evidence(repo, state, "COMPLETE-READER-ASSEMBLY-QA.json")
    layout = load_evidence(repo, state, "ALL-PAGE-LAYOUT-SCAN-QA.json") if args.validation=='release-pinned' else None
    scope = assembly["scope"]
    require(assembly["result"] == "pass" and scope["frozen_units"] == 722, "The 722-unit source assembly is unverified")
    require(scope["main_source_units"] == 695 and scope["companion_source_units"] == 27, "Source partition changed")
    require(scope["duplicate_unit_loads"] == 0 and scope["unaccounted_units"] == 0, "Source units are duplicated or missing")
    if layout:require(layout["result"] == "scan-complete", "Historical PDF page scan is incomplete")
    evidence_names=['COMPLETE-READER-ASSEMBLY-QA.json']+(['ALL-PAGE-LAYOUT-SCAN-QA.json'] if layout else [])
    evidence_paths={name:(state/name if (state/name).is_file() else repo/'evidence'/name) for name in evidence_names}
    evidence_hashes={name:sha256(path) for name,path in evidence_paths.items()}
    if args.validation=='current-build':
        for row in assembly['masters']:require(sha256(repo/row['path'])==row['sha256'],'Current source master changed')
        for row in assembly['units']:require(sha256(repo/'translation'/row['source_path'])==row['translation_sha256'],'Current target differs from assembly QA: '+row['unit_id'])

    main_path = resolve_pdf(repo, args.main_pdf,
                            "readers/tamil-complete.pdf" if args.validation == "release-pinned" else "build/tamil-complete.pdf")
    appendix_path = resolve_pdf(repo, args.companion_pdf,
                                "readers/tamil-source-companion.pdf" if args.validation == "release-pinned" else "build/tamil-source-companion.pdf")
    paths = {"main": main_path, "companion": appendix_path}
    inputs: dict[str, dict] = {}
    readers: dict[str, PdfReader] = {}
    for role, path in paths.items():
        require(path.is_file(), f"Missing validated {role} PDF: {path}")
        record = layout["volumes"][role] if layout else {}
        digest = sha256(path)
        if args.validation=='release-pinned':require(digest == record["pdf_sha256"], f"Historical layout scan does not bind this {role} PDF")
        build_binding={}
        if args.validation == 'current-build':
            master='tamil-complete.tex' if role=='main' else 'tamil-source-companion.tex'
            build_binding=check_current_build(repo,state,path,master,getattr(args,role+'_snapshot'))
            expected_inputs=sorted('translation/'+row['source_path'] for row in assembly['units'] if row['volume']==role)
            require(build_binding['translated_content_inputs']==expected_inputs,'Actual translated reader scope differs from current assembly: '+role)
        reader = PdfReader(path)
        if args.validation=='release-pinned':require(len(reader.pages) == record["pages"], f"Historical {role} PDF page count changed")
        readers[role] = reader
        inputs[role] = {"path": path.relative_to(repo).as_posix() if path.is_relative_to(repo) else str(path),
                        "bytes": path.stat().st_size, "sha256": digest, "pages": len(reader.pages),'build_binding':build_binding}
    destinations_by_role = {role: reader.named_destinations for role, reader in readers.items()}

    main_pages = len(readers["main"].pages)
    writer = PdfWriter()
    writer.append(readers["main"], import_outline=False)
    writer.append(readers["companion"], import_outline=False)
    require(len(writer.pages) == main_pages + len(readers["companion"].pages), "PDF page merge lost pages")
    outline_records: list[dict] = []
    main_parent = writer.add_outline_item("முதன்மை நூல் — 695 மூல அலகுகள்", 0)
    append_outlines(writer, readers["main"], readers["main"].outline,
                    main_parent, 0, outline_records)
    companion_parent = writer.add_outline_item("இணைப்பு: மாற்று மூலப்பிரிவுகள் — 27 அலகுகள்", main_pages)
    append_outlines(writer, readers["companion"], readers["companion"].outline,
                    companion_parent, main_pages, outline_records)

    repaired: list[dict] = []
    local_named_rewritten: list[dict] = []
    for source_role, expected_name in (("main", appendix_path.name), ("companion", main_path.name)):
        source_start = 0 if source_role == "main" else main_pages
        source_pages = len(readers[source_role].pages)
        for local_page in range(source_pages):
            page = writer.pages[source_start + local_page]
            for annotation_reference in page.get("/Annots") or []:
                annotation = annotation_reference.get_object()
                action_reference = annotation.get("/A")
                if not action_reference and annotation.get("/Dest") is not None:
                    destination = annotation.get("/Dest")
                    if not isinstance(destination, ArrayObject):
                        local_target, original_array = named_page(
                            readers[source_role], destinations_by_role[source_role], destination)
                        target = source_start + local_target
                        annotation[NameObject("/Dest")] = ArrayObject(
                            [writer.pages[target].indirect_reference, *original_array[1:]])
                        local_named_rewritten.append({"source_volume": source_role,
                                                      "source_page": local_page + 1,
                                                      "name": str(destination), "target_page": target + 1})
                if not action_reference:
                    continue
                action = action_reference.get_object()
                if action.get("/S") == "/GoTo" and not isinstance(action.get("/D"), ArrayObject):
                    destination = action.get("/D")
                    local_target, original_array = named_page(
                        readers[source_role], destinations_by_role[source_role], destination)
                    target = source_start + local_target
                    action[NameObject("/D")] = ArrayObject(
                        [writer.pages[target].indirect_reference, *original_array[1:]])
                    local_named_rewritten.append({"source_volume": source_role,
                                                  "source_page": local_page + 1,
                                                  "name": str(destination), "target_page": target + 1})
                    continue
                if action.get("/S") != "/GoToR":
                    continue
                require(str(action.get("/F")) == expected_name, f"Unexpected cross-volume PDF target: {action.get('/F')}")
                remote = action.get("/D")
                view = [NameObject("/Fit")]
                if source_role == "main":
                    require(isinstance(remote, ArrayObject) and int(remote[0]) == 0, "Main appendix link has an unexpected destination")
                    destination_page = main_pages
                elif isinstance(remote, ArrayObject):
                    require(int(remote[0]) == 0, "Companion first-page link has an unexpected destination")
                    destination_page = 0
                else:
                    destination_page, original_array = named_page(
                        readers["main"], destinations_by_role["main"], remote)
                    view = list(original_array[1:])
                require(0 <= destination_page < len(writer.pages), "Rewritten PDF link targets a missing page")
                action[NameObject("/S")] = NameObject("/GoTo")
                action[NameObject("/D")] = ArrayObject(
                    [writer.pages[destination_page].indirect_reference, *view])
                action.pop(NameObject("/F"), None)
                action.pop(NameObject("/NewWindow"), None)
                repaired.append({"source_volume": source_role, "source_page": local_page + 1, "target_page": destination_page + 1})

    require(all(any(item['source_volume']==role for item in repaired) for role in paths),'A volume has no reciprocal cross-volume link')
    writer.add_metadata({
        "/Title": "திறந்த தருக்கவியல் — முழுத் தமிழ்ப் பதிப்பு (722 மூல அலகுகள்)",
        "/Author": "Open Logic Project; தமிழ் மொழிபெயர்ப்புத் திட்டம்",
        "/Subject": "695 முதன்மை அலகுகளும் 27 மாற்று மூலப்பிரிவு அலகுகளும் கொண்ட இந்தியத் தமிழ்ப் பதிப்பு",
        "/Keywords": "Open Logic; Tamil; ta-Taml-IN; 722 source units; CC BY 4.0",
    })
    destination=resolve_pdf(repo,args.output,'build/openlogic-ta-Taml-IN-current-722.pdf' if args.validation=='current-build' else 'build/openlogic-ta-Taml-IN-release-reassembled-722.pdf')
    destination.parent.mkdir(parents=True, exist_ok=True)
    for role,path in paths.items():
        require(sha256(path)==inputs[role]['sha256'],'Component PDF changed during assembly')
        if args.validation=='current-build':
            master='tamil-complete.tex' if role=='main' else 'tamil-source-companion.tex'
            require(check_current_build(repo,state,path,master,getattr(args,role+'_snapshot'))==inputs[role]['build_binding'],'Build snapshot changed during assembly')
    require(all(sha256(evidence_paths[name])==digest for name,digest in evidence_hashes.items()),'Assembly/layout evidence changed during assembly')
    with destination.open("wb") as output:
        writer.write(output)

    verify = PdfReader(destination)
    require(len(verify.pages) == len(writer.pages), "Written PDF page count changed")
    require("722" in str(verify.metadata.title), "Combined-reader title metadata is missing")
    remote_actions = 0
    local_actions = 0
    for page in verify.pages:
        for annotation_reference in page.get("/Annots") or []:
            action_reference = annotation_reference.get_object().get("/A")
            if not action_reference:
                continue
            action = action_reference.get_object()
            remote_actions += action.get("/S") == "/GoToR"
            local_actions += action.get("/S") == "/GoTo"
    require(remote_actions == 0 and local_actions >= len(repaired), "Cross-volume links did not become local PDF links")
    appendix_text = subprocess.run(
        ["pdftotext", "-f", str(main_pages + 1), "-l", str(main_pages + 1), "-enc", "UTF-8", str(destination), "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    require(appendix_text.returncode == 0 and "மூல மாற்று வடிவங்களும்" in appendix_text.stdout.decode("utf-8"), "Appendix title page is missing")

    receipt = {
        "schema": "openlogic-tamil-722-reader-assembly/2",
        "assembled_utc": datetime.now(timezone.utc).isoformat(),
        "status": "assembled-awaiting-visual-qa",
        "validation_mode": args.validation,
        "evidence_sha256":evidence_hashes,
        "source_revision": "9620cc73f9c8e0ad003c514a5d3748f29611c4c0",
        "source_units": {"main": 695, "appendix": 27, "total": 722, "duplicated": 0},
        "inputs": inputs,
        "output": {"path": destination.relative_to(repo).as_posix() if destination.is_relative_to(repo) else str(destination), "bytes": destination.stat().st_size, "sha256": sha256(destination), "pages": len(verify.pages)},
        "appendix_starts_at_page": main_pages + 1,
        "cross_volume_links_rewritten": len(repaired),
        "component_local_named_links_rewritten": len(local_named_rewritten),
        "component_outline_entries_rebuilt": len(outline_records),
        "component_outline_samples": [
            row for row in outline_records if row["title"] in {
                "முதல்தரத் தருக்கத்தின் மாற்று வடிவங்கள்", "கூற்றுத் தருக்கமும் இரண்டாம்தரத் தருக்கமும்"}
        ],
        "component_local_named_link_samples": [
            row for row in local_named_rewritten if row["name"] in
            {"chapter*.4", "chapter*.205", "section*.206", "section*.244", "section*.271"}
            and row["source_volume"] == "companion"
        ],
        "remaining_remote_pdf_actions": remote_actions,
        "local_pdf_actions": local_actions,
        "repaired_links": repaired,
    }
    state.mkdir(parents=True, exist_ok=True)
    (state / "COMPLETE-722-READER-RECEIPT.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key:receipt[key] for key in ['status','validation_mode','output','cross_volume_links_rewritten','component_local_named_links_rewritten','component_outline_entries_rebuilt','remaining_remote_pdf_actions']},ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
