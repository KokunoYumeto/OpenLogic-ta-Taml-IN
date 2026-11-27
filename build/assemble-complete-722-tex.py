#!/usr/bin/env python3
"""Assemble one editable, full-text TeX source from the two audited volumes.

This file contains every translated source body. The released PDF is assembled
from two independently compiled volumes; see README.md for that exact route.
"""

from __future__ import annotations

import hashlib
import json
import re
import argparse
from datetime import datetime,timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
MAIN = BUILD / "tamil-complete-direct.tex"
COMPANION = BUILD / "tamil-source-companion-direct.tex"
OUTPUT = BUILD / "tamil-complete-722-direct.tex"
RECEIPT = BUILD / "tamil-complete-722-direct.qa.json"
BEGIN = r"\begin{document}"
END = r"\end{document}"
UNIT_BEGIN = re.compile(r"(?m)^% BEGIN SOURCE UNIT (OLP-\d{4}) ")
UNIT_END = re.compile(r"(?m)^% END SOURCE UNIT (OLP-\d{4})\s*$")
SEGMENT = re.compile(r"(?m)^% SEGMENT (OLP-\d{4}-S\d+)\s*$")
STATE=ROOT/'build'
parser=argparse.ArgumentParser()
parser.add_argument('--direct-qa',type=Path,default=ROOT/'evidence/COMPLETE-DIRECT-TEX-QA.json',help='Exact current modular-to-direct source assembly receipt')
args=parser.parse_args()
(STATE/'complete-722-tex-current-launch.json').write_text(json.dumps({'started_utc':datetime.now(timezone.utc).isoformat(),'critical':True,'memory_cap':None,'reason':'Required exact-source combination of the current modular-bound direct reader bodies.','process_scope':'This local assembler only; no TeX, Git, remote operations or tasks.','verification':'Current direct-input receipt, all modular source unit hash headers and segment markers; source-only result, no compilation approval.'},indent=2)+'\n',encoding='utf-8')


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_direct_inputs(receipt_path: Path, main_bytes: bytes, companion_bytes: bytes) -> str:
    receipt_bytes=receipt_path.read_bytes()
    direct=json.loads(receipt_bytes)
    require(direct.get('result')=='pass','Direct-source receipt has not passed')
    assembly_path=receipt_path.parent/'COMPLETE-READER-ASSEMBLY-QA.json'
    require(direct.get('assembly_qa_sha256')==digest(assembly_path.read_bytes()),'Direct source assembly receipt is stale')
    rows={row['volume']:row for row in direct['artifacts']}
    require(len(direct['artifacts'])==2 and set(rows)=={'main','companion'},'Expected exactly two direct source artifacts')
    for volume,payload,units,segments in [('main',main_bytes,695,2100),('companion',companion_bytes,27,142)]:
        row=rows[volume]
        expected=MAIN if volume=='main' else COMPANION
        require((ROOT/row['path']).resolve()==expected.resolve(),'Direct source path mismatch')
        require(row['bytes']==len(payload) and row['sha256']==digest(payload),'Changed direct source body: '+volume)
        require(row['source_units']==units and row['aligned_segment_markers']==segments,'Direct source coverage mismatch')
        master=(ROOT/row['master']).resolve()
        require(master==BUILD/('tamil-complete.tex' if volume=='main' else 'tamil-source-companion.tex'),'Direct master path mismatch')
        require(digest(master.read_bytes())==row['master_sha256'],'Changed direct source master: '+volume)
        for note in row.get('edition_notes',[]):
            path=(ROOT/note['path']).resolve()
            require(path.is_relative_to(ROOT),'Edition note outside project')
            data=path.read_bytes()
            require(len(data)==note['bytes'] and digest(data)==note['sha256'],'Changed direct edition note')
    return digest(receipt_bytes)


def parts(text: str) -> tuple[str, str, str]:
    require(text.count(BEGIN) == 1 and text.count(END) == 1, "Expected one document body")
    preamble, rest = text.split(BEGIN, 1)
    body, ending = rest.rsplit(r"\nocite{", 1)
    tail = r"\nocite{" + ending
    require(tail.count(r"\bibliographystyle{") == 1 and tail.rstrip().endswith(END),
            "Expected one final bibliography")
    return preamble, body, tail


def unit_ids(text: str) -> list[str]:
    starts, ends = UNIT_BEGIN.findall(text), UNIT_END.findall(text)
    require(len(starts) == len(ends) and set(starts) == set(ends),
            "Source-unit begin/end markers disagree")
    require(len(starts) == len(set(starts)), "Duplicate source-unit marker")
    return starts


def verify_modular_bindings(text: str) -> None:
    headers=re.findall(r'(?m)^% BEGIN SOURCE UNIT (OLP-\d{4}) (content/[^\n]+)\n% Exact modular target bytes: (\d+); SHA256: ([0-9a-f]{64})$',text)
    require(len(headers)==len(UNIT_BEGIN.findall(text)), 'Missing exact modular unit bindings')
    for uid,relative,size,expected in headers:
        path=(ROOT/'translation'/relative).resolve()
        require(path.is_relative_to((ROOT/'translation').resolve()), 'Source binding outside translation tree')
        payload=path.read_bytes()
        require(len(payload)==int(size) and digest(payload)==expected, 'Stale direct source: '+uid)


main_bytes, companion_bytes = MAIN.read_bytes(), COMPANION.read_bytes()
direct_qa_sha256=verify_direct_inputs(args.direct_qa.resolve(),main_bytes,companion_bytes)
main = main_bytes.decode("utf-8").replace("\r\n", "\n")
companion = companion_bytes.decode("utf-8").replace("\r\n", "\n")
main_preamble, main_body, main_tail = parts(main)
companion_preamble, companion_body, companion_tail = parts(companion)
main_units, companion_units = unit_ids(main_body), unit_ids(companion_body)
verify_modular_bindings(main_body);verify_modular_bindings(companion_body)
require(len(main_units) == 695 and len(companion_units) == 27, "Component unit count changed")
require(set(main_units).isdisjoint(companion_units), "The components repeat source units")
require(len(SEGMENT.findall(main_body)) == 2100 and len(SEGMENT.findall(companion_body)) == 142,
        "Aligned-segment count changed")

# The companion's volume-specific label imports are unnecessary in the one-file
# source. Its driver commands still need their full definitions before the body.
helper_start = companion_preamble.index(r"\makeatletter")
companion_helpers = companion_preamble[helper_start:]
require(companion_helpers.count(r"\NewDocumentCommand\TADriverImport") == 1,
        "Companion driver definitions changed")
require(r"\externaldocument" not in companion_helpers, "External label import leaked")
main_preamble = main_preamble.replace(
    "\\hypersetup{pdftitle={திறந்த தருக்கவியல் — தமிழ் பதிப்பு}",
    "\\hypersetup{pdftitle={திறந்த தருக்கவியல் — முழு 722 அலகுத் தமிழ்ப் பதிப்பு}", 1)
require("முழு 722 அலகுத் தமிழ்ப் பதிப்பு" in main_preamble, "PDF title update failed")

main_link = r"\href{tamil-source-companion.pdf}{இணை வாசிப்பு நூலைத் திறக்க}"
companion_link = r"\href{tamil-complete.pdf}{முதன்மை வாசிப்பு நூலைத் திறக்க}"
require(main_body.count(main_link) == 1 and companion_body.count(companion_link) == 1,
        "Volume navigation changed")
main_body = main_body.replace(main_link,
    r"\hyperlink{ta-complete-appendix}{இணை வாசிப்பு நூலைத் திறக்க}")
companion_body = companion_body.replace(companion_link,
    r"\hyperlink{ta-complete-main}{முதன்மை வாசிப்பு நூலைத் திறக்க}")

# One contents list is enough in a bound document. This removes only the
# companion's repeated document-level table, never a source-unit body.
second_contents = re.compile(
    r"\\clearpage\s*\\begingroup\s*\\sloppy\s*"
    r"\\renewcommand\{\\cftsectionfont\}\{\\small\}\s*"
    r"\\tableofcontents\*\s*\\endgroup\s*")
companion_body, count = second_contents.subn("\\\\clearpage\n", companion_body, count=1)
require(count == 1, "Companion contents block changed")

header = (
    "% ஒரே கோப்பில் 722 மூல அலகுகளின் முழு திருத்தத்தக்க தமிழ்ப் பாடப்பொருள்.\n"
    "% 695 முதன்மை அலகுகளும் 27 பெயரிடப்பட்ட இணை அலகுகளும் உள்ளன.\n"
    "% சரியான வெளியீட்டு PDF இரண்டு தொகுதிகளின் கட்டமைப்பால் உருவாகிறது; README பார்க்கவும்.\n"
    "% XeLaTeX, மூல ZIP இன் upstream/translation ஆதாரங்கள், எழுத்துருக்கள் தேவை.\n"
)
combined = (
    header + main_preamble.rstrip() + "\n\n" + companion_helpers.rstrip() + "\n"
    + BEGIN + "\n\\hypertarget{ta-complete-main}{}\n"
    + main_body.rstrip() + "\n\n\\clearpage\n\\appendix\n"
    + "\\hypertarget{ta-complete-appendix}{}\n"
    + companion_body.rstrip() + "\n\n" + main_tail.rstrip() + "\n"
)
combined_units = unit_ids(combined)
require(len(combined_units) == 722 and set(combined_units) == set(main_units + companion_units),
        "Cumulative source is not the same 722 units")
require(main_body.rstrip() in combined and companion_body.rstrip() in combined,
        "A translated component body was changed in assembly")
segments = SEGMENT.findall(combined)
require(len(segments) == 2242 and len(set(segments)) == 2242,
        "Cumulative source has missing or duplicated aligned segments")
require(combined.count(BEGIN) == 1 and combined.count(END) == 1,
        "Cumulative source has multiple documents")

output_bytes = combined.encode("utf-8")
require(MAIN.read_bytes()==main_bytes and COMPANION.read_bytes()==companion_bytes,'Direct inputs changed during assembly')
require(verify_direct_inputs(args.direct_qa.resolve(),main_bytes,companion_bytes)==direct_qa_sha256,'Direct source receipt changed during assembly')
verify_modular_bindings(main_body);verify_modular_bindings(companion_body)
direct_evidence_bytes=args.direct_qa.resolve().read_bytes()
require(digest(direct_evidence_bytes)==direct_qa_sha256,'Direct source review-mode receipt changed during assembly')
input_review=json.loads(direct_evidence_bytes).get('input_review',{'mode':'legacy source-only assembly; substantive review separate','semantic_native_reader_approval_inherited':False})
OUTPUT.write_bytes(output_bytes)
receipt = {
    "schema": "openlogic-tamil-complete-722-direct-tex/2",
    "status": "source-assembled",
    "output": {"path": OUTPUT.relative_to(ROOT).as_posix(), "bytes": len(output_bytes),
               "sha256": digest(output_bytes)},
    "inputs": [
        {"path": MAIN.relative_to(ROOT).as_posix(), "bytes": len(main_bytes),
         "sha256": digest(main_bytes), "units": 695},
        {"path": COMPANION.relative_to(ROOT).as_posix(), "bytes": len(companion_bytes),
         "sha256": digest(companion_bytes), "units": 27},
    ],
    "source_units": 722,
    "direct_assembly_receipt_sha256": direct_qa_sha256,
    "input_review": input_review,
    "release_ready": False,
    "modular_target_bindings_verified": 722,
    "component_source_blocks_preserved": 722,
    "aligned_segment_markers": 2242,
    "source_revision": "9620cc73f9c8e0ad003c514a5d3748f29611c4c0",
    "released_reader_build": "Guarded component builds, then assemble-complete-722-reader.py",
    "render_equivalence_verified": False,
    "limitations": "Exact current direct assembly receipt, body/master/note hashes, modular target hashes and component body retention checked; source assembly does not certify compilation, visual layout or PDF equivalence.",
}
RECEIPT.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(receipt, ensure_ascii=False))
