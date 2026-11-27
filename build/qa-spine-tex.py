from __future__ import annotations

from pathlib import Path
import hashlib
import json
import re
import argparse
from datetime import datetime, timezone


parser=argparse.ArgumentParser(description='Verify current editable subset identities; no inherited Git, PDF or native approval.')
parser.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1]);parser.add_argument('--state',type=Path);parser.add_argument('--receipt',type=Path)
args=parser.parse_args();REPO=args.repo.resolve();STATE=(args.state or REPO/'build').resolve();STATE.mkdir(parents=True,exist_ok=True)
(STATE/'SPINE-TEX-CURRENT-QA-LAUNCH.json').write_text(json.dumps({'started_utc':datetime.now(timezone.utc).isoformat(),'critical':True,'memory_cap':None,'scope':'Exact current subset/support/master bindings and embedded input completeness only; no Git, TeX or publication.'},indent=2)+'\n',encoding='utf-8')
RECEIPT = args.receipt or STATE / "SET-THEORY-SPINE-TEX-SOURCE-CURRENT.json"
QA_PATH = STATE / "SET-THEORY-SPINE-TEX-SOURCE-CURRENT-QA.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
receipt_sha=sha256(RECEIPT.read_bytes())
assert receipt['schema']=='openlogic-tamil-spine-tex-source/2' and receipt['mode']=='current-source-only'
for name,digest in receipt['input_bindings'].items():
    p=(REPO/name).resolve();assert p.is_relative_to(REPO) and p.is_file() and sha256(p.read_bytes())==digest,name
ASSET=Path(receipt['asset']['path']).resolve()
artifact = ASSET.read_bytes()
text = artifact.decode("utf-8")
assert len(artifact) == receipt["asset"]["bytes"]
assert sha256(artifact) == receipt["asset"]["sha256"]
assert ASSET.name == receipt["asset"]["filename"]

block_re = re.compile(
    r"\\begin\{filecontents\*\}\{([^}]+)\}\n(.*?)\\end\{filecontents\*\}\n",
    re.DOTALL,
)
matches = list(block_re.finditer(text))
blocks = {match.group(1): match.group(2).encode("utf-8") for match in matches}
assert len(blocks) == len(matches) == 21
assert all("/" not in name and "\\" not in name and ".." not in name for name in blocks)

rows = receipt["reader_units"]
assert len(rows) == 7
assert {row["unit_id"] for row in rows} == {
    f"OLP-{number:04d}" for number in range(558, 565)
}
for row in rows:
    name = f"olt-spine-unit-{row['unit_id']}.tex"
    committed = (REPO/row['source_path']).read_bytes()
    assert blocks[name] == committed, row["unit_id"]
    assert sha256(committed) == row["translation_sha256"]

required_embedded = {
    "olt-spine-open-logic.sty",
    "olt-spine-open-logic-locale.sty",
    "olt-spine-open-logic-referencing.sty",
    "olt-spine-open-logic-formulas.sty",
    "olt-spine-open-logic-tokenize.sty",
    "olt-spine-open-logic-selective.sty",
    "olt-spine-bussproofs-extra.sty",
    "olt-spine-ptolemaicastronomy.sty",
    "olt-spine-open-logic-config.sty",
    "olt-spine-open-logic-envs.sty",
    "olt-spine-tamil-config.sty",
    "olt-spine-tamil-pdf-math.sty",
    "olt-spine-open-logic.bib",
    "olt-spine-natbib-oup.bst",
}
assert required_embedded.issubset(blocks)
replacements = {
    r"\olpath/locale/\ollangid/open-logic-locale.sty": "olt-spine-open-logic-locale.sty",
    r"\olpath/open-logic-locale.sty": "olt-spine-open-logic-locale.sty",
    r"\olpath/sty/open-logic-referencing.sty": "olt-spine-open-logic-referencing.sty",
    r"\olpath/sty/open-logic-formulas.sty": "olt-spine-open-logic-formulas.sty",
    r"\olpath/sty/open-logic-tokenize.sty": "olt-spine-open-logic-tokenize.sty",
    r"\olpath/sty/open-logic-selective.sty": "olt-spine-open-logic-selective.sty",
    r"\olpath/sty/bussproofs-extra.sty": "olt-spine-bussproofs-extra.sty",
    r"\olpath/sty/ptolemaicastronomy.sty": "olt-spine-ptolemaicastronomy.sty",
    r"\olpath/open-logic-config.sty": "olt-spine-open-logic-config.sty",
    r"\olpath/locale/\ollangid/open-logic-envs.sty": "olt-spine-open-logic-envs.sty",
    r"\olpath/open-logic-envs.sty": "olt-spine-open-logic-envs.sty",
}
assert len(receipt["support_files"]) == len(required_embedded) == 14
for row in receipt["support_files"]:
    source = (REPO/row['source_path']).read_bytes()
    assert sha256(source) == row["source_sha256"]
    expected = source
    if row["source_path"].endswith(".sty"):
        rewritten = source.decode("utf-8")
        for old, new in replacements.items():
            rewritten = rewritten.replace(old, new)
        expected = rewritten.encode("utf-8")
    assert blocks[row["embedded_name"]] == expected, row["source_path"]
    assert sha256(expected) == row["embedded_sha256"]

executable = text[text.rindex(r"\documentclass") :]
assert "../" not in executable and "..\\" not in executable
for target in re.findall(r"\\input\{([^}]+)\}", executable):
    assert target in blocks, target
assert r"\bibliography{olt-spine-open-logic}" in executable
assert r"\bibliographystyle{olt-spine-natbib-oup}" in executable
assert executable.count(r"\TAIncludePath{content/set-theory/spine/spine.tex}") == 1
assert len(re.findall(r"^% Reader-Unit: OLP-\d{4} ", text, re.MULTILINE)) == 7
assert "pdftitle={திறந்த தருக்கவியல் — படிநிலைகளும் தரநிலைகளும்}" in executable
assert "GPT-5.6 Sol" in executable
assert b"c:\\users" not in artifact.lower()

master = (REPO/receipt['reader_master']['source_path']).read_bytes()
assert sha256(master) == receipt["reader_master"]["source_sha256"]
assert sha256(executable.encode("utf-8")) == receipt["reader_master"]["assembled_executable_sha256"]
pdf = REPO / receipt["reader_pdf"]["path"]
assert pdf.stat().st_size == receipt["reader_pdf"]["bytes"]
assert sha256(pdf.read_bytes()) == receipt["reader_pdf"]["sha256"]

qa = {
    "schema": "openlogic-tamil-spine-tex-source-qa/2",
    "result": "pass",
    "mode": "current-source-only",
    "historical_commit_replayed":False,
    "release_ready":False,
    "compiled_reader_equivalence_verified":False,
    "asset": receipt["asset"],
    "scope": {
        "counted_reader_units": len(rows),
        "exact_translation_blobs_verified": len(rows),
        "extra_units_outside_declared_subset": 0,
    },
    "embedded": {
        "filecontents_blocks": len(blocks),
        "project_support_files": len(required_embedded),
        "all_literal_executable_inputs_embedded": True,
        "bibliography_and_style_embedded": True,
    },
    "checks": {
        "asset_identity": True,
        "reader_unit_inventory": True,
        "translation_payloads_match_current_inputs": True,
        "project_local_input_completeness": True,
        "support_payloads_match_current_inputs_or_declared_path_rewrites": True,
        "reader_master_identity": True,
        "accepted_pdf_identity_and_preservation": True,
        "extra_units_absent": True,
        "personal_path_absent": True,
    },
}
for name,digest in receipt['input_bindings'].items():assert sha256((REPO/name).read_bytes())==digest,('Input changed during QA',name)
assert sha256(RECEIPT.read_bytes())==receipt_sha,'Assembly receipt changed during QA'
QA_PATH.write_text(
    json.dumps(qa, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
    newline="\n",
)
print(json.dumps(qa, ensure_ascii=False, indent=2))
