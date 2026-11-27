#!/usr/bin/env python3
"""Stage a source-bound local review bundle without release or publication approval."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

REVISION = '9620cc73f9c8e0ad003c514a5d3748f29611c4c0'
MANIFEST_SHA = '5a6fef5c16c15a5b2f90f874c268512cfd6ed2e846bdfa850a67304a4c05a155'
EDITORIAL_COMMENT = re.compile(b"(?m)^([ \\t]*%)[ \\t]*(?:Protected frozen token retained for alignment:[^\\r\\n]*|SOURCE (?:CORRECTION|ISSUE) TA-[^\\r\\n]*|(?:[^\\r\\n]*\\bTA-REAUDIT-\\d+\\b[^\\r\\n]*|(?:Church's\\ thesis;\\ the\\ preceding\\ paragraph\\ distinguishes\\ thesis\\ and\\ theorem\\.|the\\ archive\\ biography\\ records\\ five\\ months\\ actually\\ served\\.|to\\ the\\ age\\ at\\ which\\ his\\ parents\\ died\\.|mathematical\\ term,\\ not\\ merely\\ an\\ unbounded\\ quantity\\.|not\\ the\\ solution\\ of\\ a\\ problem\\.)[ \\t]*(?=\\r?$)))")
MODULAR_IDENTITY = re.compile(rb'(?m)^% Exact modular target bytes: [0-9]+; SHA256: [a-f0-9]{64}$')
LEGACY_CORRECTION_COMMENT = re.compile(
    rb'(?m)^([ \t]*%)[ \t]*(?:LOCAL )?SOURCE CORRECTION '
    rb'(?:OLSIZ-\d+|TA-SIZ-LOCAL-\d+)[^\r\n]*')
INLINE_CORRECTION_COMMENT = re.compile(
    rb'(?<!\\)(%)[ \t]*SOURCE CORRECTION TA-REAUDIT-\d+:[^\r\n]*')
ADDITIONAL_WORKFLOW_COMMENT = re.compile(
    rb'(?m)^([ \t]*%)[ \t]*(?:(?:EDITORIAL (?:PRESENTATION|HYPOTHESIS CLARIFICATION)'
    rb'|RENDER LOCALIZATION) TA-(?:STH|RENDER)-[0-9]+:'
    rb'|Frozen source unit ends after this lead-in; the ordinary alpha chapter carries the definition\.)'
    rb'[^\r\n]*')
PRIVATE_READER_HISTORY = re.compile(
    rb'\b(?:OLFUN|OLSIZ|TA-SIZ-LOCAL|TA-ARI|TA-INF|TA-REAUDIT)-\d+\b'
    rb'|translation/(?:arithmetization|functions|infinite|size)-notes\.tex')
PRIVATE_TEXT = re.compile(
    rb'(?i)[A-Z]:[\\/]+(?:Users|interlanguage-task-state|interlanguage-production)[\\/]+'
    rb'|sol\d+-reaudit[/\\]|fresh_source_target_review_receipt|canonical_record_count')
SCHOLARLY_NOTICE = re.compile(rb'https?://|\\cite|licen[cs]e|copyright|ISBN|DOI|attribution|courtesy',re.I)
PUBLICATION_SUPPORT = {
    'LICENSE.md','NOTICE.md','README.md','evidence/SOURCE_MANIFEST.jsonl',
    'build/tamil-complete.tex','build/tamil-source-companion.tex',
    'build/build-tamil.ps1','build/build-epub-html.ps1','build/epub-bibliography.mk4','build/reader-build-snapshot.py',
    'build/reader-requirements.txt','build/audit-complete-reader-assembly.py',
    'build/assemble-complete-direct-tex.py','build/assemble-complete-722-tex.py',
    'build/assemble-complete-722-reader.py','build/audit-complete-722-reader.py',
    'build/assemble-complete-722-epub.py',
    'epub/readers.json','epub/package_epub.py','epub/audit_epub.py',
    'epub/generation_inputs.py','epub/requirements.txt',
    'translation/tamil-bibliography.bib',
    'translation/tamil-config.sty','translation/tamil-pdf-math.sty','translation/tamil-reader-rendering.sty',
    'translation/relations-notes.tex','translation/sets-notes.tex',
    'upstream/LICENSE.md','upstream/README.md','upstream/open-logic-config.sty',
    'upstream/open-logic-envs.sty','upstream/open-logic-locale.sty',
    'upstream/open-logic-complete-config.sty','upstream/open-logic-complete.tex',
}
UPSTREAM_RESOURCE_SUFFIXES = {
    '.tex','.sty','.cls','.clo','.cfg','.def','.fd','.enc','.bib','.bst','.tikz',
    '.svg','.png','.jpg','.jpeg','.pdf','.eps','.txt','.md','.xmp','.lua',
}


# The bundled English master uses the OpenLogic and CC graphics. These
# sponsor graphics are only used by the optional upstream textbook class.
OPTIONAL_SPONSOR_GRAPHICS = {
    'upstream/assets/logos/aboer-print.png',
    'upstream/assets/logos/aboer-screen.png',
    'upstream/assets/logos/ti-print.pdf',
    'upstream/assets/logos/ti-screen.pdf',
}


def publication_upstream_resources(repo):
    for folder in ('assets', 'bib', 'include', 'locale', 'sty'):
        for path in (repo / 'upstream' / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() in UPSTREAM_RESOURCE_SUFFIXES:
                name = path.relative_to(repo).as_posix()
                if name not in OPTIONAL_SPONSOR_GRAPHICS:
                    yield name


def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            value.update(block)
    return value.hexdigest()

def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def resolve(root, name):
    path = Path(name)
    return (path if path.is_absolute() else root/path).resolve()

def member_name(name):
    return bool(name) and '\\' not in name and ':' not in name and all(
        part not in ('','.', '..') for part in name.split('/'))

def repo_file(repo, name):
    require(member_name(name), 'Unsafe repository-relative path: '+str(name))
    path = (repo/name).resolve()
    require(path.is_relative_to(repo), 'Repository path escaped its root')
    return path

def check_file(path, row):
    require(path.is_file() and path.stat().st_size==row['bytes'] and digest(path)==row['sha256'],
            'Exact artifact identity failed: '+str(path))

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def checked_destination(repo, requested, identifier):
    root = (repo/'release/working').resolve()
    target = resolve(repo,requested) if requested else root/('complete-722-candidate-'+identifier)
    require(target.is_relative_to(root) and target!=root,
            'Candidate destination must be a new directory below release/working')
    require(not target.exists(), 'Candidate destination already exists; preserve it')
    return target

WORKFLOW_COMMENT_PATTERNS = (
    EDITORIAL_COMMENT,
    LEGACY_CORRECTION_COMMENT,
    INLINE_CORRECTION_COMMENT,
    ADDITIONAL_WORKFLOW_COMMENT,
)

def strip_workflow_comments(payload):
    require(not any(SCHOLARLY_NOTICE.search(match[0])
                    for pattern in WORKFLOW_COMMENT_PATTERNS
                    for match in pattern.finditer(payload)),
            'Source projection would discard a scholarly notice or source locator')
    for pattern in WORKFLOW_COMMENT_PATTERNS:
        payload = pattern.sub(rb'\1',payload)
    return payload

def check_reader_tex_for_private_history(name, payload):
    if name.startswith(('translation/', 'build/tamil-')) and name.endswith('.tex'):
        require(not PRIVATE_READER_HISTORY.search(payload),
                'Source projection contains private workflow material: '+name)

def check_publication_source(repo, state, receipt, manifest_rows, direct_paths):
    path = resolve(state,receipt['archive'])
    unpacked_project = (path.parent/'unpacked').resolve()
    require((path.is_relative_to(state) or unpacked_project==repo)
            and path.is_file() and digest(path)==receipt['archive_sha256'],
            'Publication source projection identity failed')
    require(receipt.get('source_target_pairs')==722 and receipt.get('unpacked_direct_sources_byte_identical') is True
            and receipt.get('unpacked_main_preparation_passed') is True,
            'Source projection has no exact unpacked regeneration evidence')
    expected = PUBLICATION_SUPPORT | set(direct_paths)
    expected.update(prefix+row['source_path'] for row in manifest_rows for prefix in ('upstream/','translation/'))
    expected.update(publication_upstream_resources(repo))
    extracted = path.parent/'unpacked'
    standalone = {}
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        require(len(names)==len(set(names))==receipt['archive_members']
                and all(member_name(name) for name in names), 'Source projection contains duplicate or unsafe members')
        require(set(names)==expected|{'SOURCE_PACKAGE_MANIFEST.json'},
                'Source projection differs from the scholarly file allowlist')
        require(archive.testzip() is None, 'Source projection failed ZIP readback')
        package = json.loads(archive.read('SOURCE_PACKAGE_MANIFEST.json'))
        require(package.get('source_revision')==REVISION and package.get('units')==722
                and set(package['files'])==expected, 'Source projection manifest differs')
        for name,identity in package['files'].items():
            payload = archive.read(name)
            require(len(payload)==identity['bytes'] and hashlib.sha256(payload).hexdigest()==identity['sha256'],
                    'Source projection member identity failed: '+name)
            if Path(name).suffix.lower() not in {'.png','.jpg','.jpeg','.pdf','.eps'}:
                require(not PRIVATE_TEXT.search(payload)
                        and not any(pattern.search(payload) for pattern in WORKFLOW_COMMENT_PATTERNS),
                        'Source projection contains private workflow material: '+name)
                check_reader_tex_for_private_history(name,payload)
            if name in direct_paths:
                working = strip_workflow_comments(direct_paths[name].read_bytes())
                require(MODULAR_IDENTITY.sub(b'%',working)==MODULAR_IDENTITY.sub(b'%',payload),
                        'Source projection changed substantive standalone TeX: '+name)
                standalone[name] = repo_file(extracted.resolve(),name)
                check_file(standalone[name],identity)
            elif name=='evidence/SOURCE_MANIFEST.jsonl':
                require(identity['sha256']==MANIFEST_SHA,'Source projection changed the frozen manifest')
            elif name not in {'NOTICE.md','README.md'}:
                working = repo_file(repo,name).read_bytes()
                if name.startswith(('translation/','build/tamil-')):
                    working = strip_workflow_comments(working)
                require(payload==working,'Source projection differs from current scholarly input: '+name)
    return path, standalone

def validate(repo, state, args):
    tracked = {}
    def read(path):
        result = load(path)
        tracked[str(path.resolve())] = digest(path)
        return result
    manifest_path = repo/'evidence/SOURCE_MANIFEST.jsonl'
    require(digest(manifest_path)==MANIFEST_SHA, 'Frozen source manifest changed')
    manifest = [json.loads(line) for line in manifest_path.read_text(encoding='utf-8').splitlines() if line.strip()]
    require(len(manifest)==722 and len({row['unit_id'] for row in manifest})==722, 'Frozen source scope differs')
    for row in manifest:
        source = repo_file(repo,'upstream/'+row['source_path'])
        require(row['source_commit']==REVISION and source.stat().st_size==row['source_bytes']
                and digest(source)==row['source_sha256'], 'Frozen source unit changed: '+row['unit_id'])
    assembly_path = state/'COMPLETE-READER-ASSEMBLY-QA.json'
    if not assembly_path.is_file():
        assembly_path = repo/'evidence/COMPLETE-READER-ASSEMBLY-QA.json'
    assembly = read(assembly_path)
    require(assembly.get('result')=='pass' and assembly['scope']['frozen_units']==722
            and assembly['scope']['duplicate_unit_loads']==0 and assembly['scope']['unaccounted_units']==0,
            'Current source assembly is incomplete')
    require({row['unit_id'] for row in assembly['units']}=={row['unit_id'] for row in manifest},
            'Source assembly unit IDs differ')
    for row in assembly['units']:
        require(digest(repo_file(repo,'translation/'+row['source_path']))==row['translation_sha256'],
                'Stale source assembly target: '+row['unit_id'])
    for row in assembly['masters']:
        require(digest(repo_file(repo,row['path']))==row['sha256'], 'Stale modular master')
    pdf_module = load_module('candidate_pdf_builds',repo/'build/assemble-complete-722-reader.py')
    bindings = {}
    pdfs = {}
    for role, stem in [('main','tamil-complete'),('companion','tamil-source-companion')]:
        path = repo/'build'/f'{stem}.pdf'
        snapshot = getattr(args,role+'_snapshot').resolve()
        bindings[role] = pdf_module.check_current_build(repo,state,path,f'{stem}.tex',snapshot)
        expected = sorted('translation/'+row['source_path'] for row in assembly['units'] if row['volume']==role)
        require(bindings[role]['translated_content_inputs']==expected, 'Actual PDF source partition differs: '+role)
        pdfs[role] = path
        tracked[str(snapshot)] = digest(snapshot)
    combined_path = args.combined_reader_receipt.resolve()
    combined = read(combined_path)
    require(combined.get('validation_mode')=='current-build' and combined.get('source_revision')==REVISION
            and combined['source_units']=={'main':695,'appendix':27,'total':722,'duplicated':0},
            'Combined reader is not an actual current source-bound assembly')
    require(combined['evidence_sha256']['COMPLETE-READER-ASSEMBLY-QA.json']==digest(assembly_path),
            'Combined reader source assembly is stale')
    for role in bindings:
        require(combined['inputs'][role]['build_binding']==bindings[role], 'Combined reader build snapshot differs')
        check_file(pdfs[role],combined['inputs'][role])
    combined_pdf = repo_file(repo,combined['output']['path'])
    check_file(combined_pdf,combined['output'])
    preservation = read(args.preservation_qa.resolve())
    preserved_pdf = preservation['combined_pdf']
    require(preservation.get('schema')=='openlogic-tamil-complete-722-pdf-navigation/2'
            and preservation.get('status')=='pass'
            and resolve(repo,preserved_pdf['path'])==combined_pdf
            and preservation['combined_pages']==combined['output']['pages'],
            'Combined preservation QA is stale')
    check_file(combined_pdf,preserved_pdf)
    require(preservation['source_pdf_sha256']=={role:digest(path) for role,path in pdfs.items()},
            'Combined preservation QA checks other components')
    require(preservation['counts']['page_streams_identical']==combined['output']['pages']
            and preservation['counts']['page_rasters_identical']==combined['output']['pages'],
            'Combined preservation QA does not cover every page')
    direct_path = repo/'evidence/COMPLETE-DIRECT-TEX-QA.json'
    direct = read(direct_path)
    require(direct.get('result')=='pass' and direct['assembly_qa_sha256']==digest(assembly_path), 'Direct source QA is stale')
    direct_rows = {row['volume']:row for row in direct['artifacts']}
    require(set(direct_rows)=={'main','companion'}, 'Direct source volume coverage differs')
    for row in direct_rows.values():
        check_file(repo_file(repo,row['path']),row)
        require(digest(repo_file(repo,row['master']))==row['master_sha256'], 'Direct source master changed')
    direct_combined = read(repo/'build/tamil-complete-722-direct.qa.json')
    require(direct_combined['source_units']==722 and direct_combined['aligned_segment_markers']==direct['aligned_segment_markers']
            and direct_combined['direct_assembly_receipt_sha256']==digest(direct_path),
            'Combined direct source is stale')
    direct_tex = repo_file(repo,direct_combined['output']['path'])
    check_file(direct_tex,direct_combined['output'])
    publication = read(args.source_projection_receipt.resolve())
    working_direct = {direct_combined['output']['path']:direct_tex}
    working_direct.update({row['path']:repo_file(repo,row['path']) for row in direct_rows.values()})
    source_zip, clean_tex = check_publication_source(repo,state,publication,manifest,working_direct)
    require((source_zip.parent/'unpacked').resolve()==repo,
            'Stage readers from the unpacked clean source used for their build')
    generation = load_module('candidate_epub_generation',repo/'epub/generation_inputs.py')
    epubs = {}
    for slug, count in [('complete-main',695),('complete-companion',27),('complete-722',722)]:
        suffix = slug.upper().replace('-','_')
        audit = read(state/f'EPUB-AUDIT-{suffix}.json')
        require(audit.get('status')=='pass' and audit.get('source_revision')==REVISION
                and audit['reader']['slug']==slug and audit['source_coverage']['exact_unit_ids']==count
                and audit.get('reproducible_zip') is True, 'Actual EPUB audit is incomplete: '+slug)
        require('generation_inputs' in audit, 'Historical EPUB audit lacks actual generation origin: '+slug)
        proof_path = Path(audit['generation_inputs']['path']).resolve()
        require(digest(proof_path)==audit['generation_inputs']['sha256']==audit['generation_inputs_sha256'],
                'EPUB generation proof changed: '+slug)
        tracked[str(proof_path)] = digest(proof_path)
        reader, _ = generation.selection(repo,slug)
        epub = resolve(repo,audit['epub']['path'])
        check_file(epub,audit['epub'])
        generation.verify_package(repo,proof_path,reader,epub)
        checker = audit['epubcheck']
        require(checker['version']=='5.3.0' and checker['exit_code']==0 and checker['messages']==0,
                'Required EPUBCheck audit failed: '+slug)
        for key in ('jar','report'):
            check_file(resolve(state,checker[key]['path']),checker[key])
        report = read(resolve(state,checker['report']['path']))
        require(report.get('messages')==[] and report.get('checker',{}).get('checkerVersion')=='5.3.0',
                'Actual EPUBCheck report does not support the receipt')
        crosswalk_path = state/f'EPUB-SOURCE-CROSSWALK-{suffix}.json'
        require(digest(crosswalk_path)==audit['source_crosswalk_sha256'], 'EPUB crosswalk changed')
        crosswalk = read(crosswalk_path)
        if slug in ('complete-main','complete-722'):
            parity = crosswalk['reference_pdf_vocabulary']
            expected = {'main':bindings['main']} if slug=='complete-main' else bindings
            require(parity.get('pass') is True and parity['verified_build_bindings']==expected,
                    'EPUB PDF vocabulary reference is stale')
            check_file(pdfs['main'] if slug=='complete-main' else combined_pdf,parity['pdf'])
        epubs[slug] = epub
    assets = [('01-openlogic-ta-Taml-IN-complete-722.pdf',combined_pdf),
              ('02-openlogic-ta-Taml-IN-complete-722.tex',clean_tex[direct_combined['output']['path']]),
              ('03-openlogic-ta-Taml-IN-complete-source.zip',source_zip),
              ('04-openlogic-ta-Taml-IN-complete-722.epub',epubs['complete-722']),
              ('tamil-complete.pdf',pdfs['main']),
              ('openlogic-ta-Taml-IN-complete-main.epub',epubs['complete-main']),
              ('tamil-complete.tex',clean_tex[direct_rows['main']['path']]),
              ('tamil-source-companion.pdf',pdfs['companion']),
              ('openlogic-ta-Taml-IN-complete-companion.epub',epubs['complete-companion']),
              ('tamil-source-companion.tex',clean_tex[direct_rows['companion']['path']])]
    identities = [{'name':name,'source_path':str(path),'bytes':path.stat().st_size,'sha256':digest(path)} for name,path in assets]
    return assets, {'inputs':tracked,'asset_identities':identities,'build_bindings':bindings}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--state',type=Path,help='Exact current receipt directory; defaults to build/')
    parser.add_argument('--main-snapshot',type=Path,required=True)
    parser.add_argument('--companion-snapshot',type=Path,required=True)
    parser.add_argument('--combined-reader-receipt',type=Path,required=True)
    parser.add_argument('--preservation-qa',type=Path,required=True)
    parser.add_argument('--source-projection-receipt',type=Path,required=True,
                        help='Verified clean editable-source projection and its unpacked direct TeX files')
    parser.add_argument('--destination',type=Path,help='New directory below release/working; default is unique')
    args = parser.parse_args()
    repo = args.repo.resolve()
    state = (args.state or repo/'build').resolve()
    identifier = uuid.uuid4().hex
    state.mkdir(parents=True,exist_ok=True)
    launch_path = state/f'COMPLETE-RELEASE-CURRENT-STAGING-{identifier}-LAUNCH.json'
    launch_path.write_text(json.dumps({'started_utc':datetime.now(timezone.utc).isoformat(),
        'critical':True,'memory_cap':None,'scope':'Local current-artifact review staging only; no TeX, Git, network, messages or publication',
        'release_ready':False},indent=2)+'\n',encoding='utf-8')
    destination = checked_destination(repo,args.destination,identifier)
    assets, bindings = validate(repo,state,args)
    destination.mkdir(parents=True,exist_ok=False)
    inventory = []
    for number, ((name,source),identity) in enumerate(zip(assets,bindings['asset_identities']),1):
        target = destination/name
        shutil.copyfile(source,target)
        check_file(target,identity)
        inventory.append({'order':number,**identity,'path':str(target)})
    _, after = validate(repo,state,args)
    require(after==bindings,'Staging inputs changed during the copy; candidate remains unapproved')
    receipt = {'schema':'openlogic-tamil-complete-722-local-candidate/2',
        'staged_utc':datetime.now(timezone.utc).isoformat(),'source_revision':REVISION,
        'status':'current-artifacts-copied-for-review','destination':str(destination),
        'assets':inventory,'validation_bindings':bindings,'release_ready':False,
        'limitations':'Exact current source, PDF build/preservation and EPUB origin/format identities only. Full semantic, native, quotation, visual, accessibility and direct-render equivalence remain separate; no publication authorization or approval is conferred.'}
    (destination/'LOCAL-CANDIDATE-RECEIPT.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':receipt['status'],'destination':str(destination),'assets':len(inventory),'release_ready':False}))
    return 0

if __name__=='__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print('ERROR: '+str(error),file=sys.stderr)
        raise
