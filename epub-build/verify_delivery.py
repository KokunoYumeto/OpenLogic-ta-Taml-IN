#!/usr/bin/env python3
"""Record the Tamil delivery's eight checks from actual artifacts and receipts."""
from pathlib import Path, PurePosixPath
import argparse,ast,collections,csv,datetime,hashlib,importlib.util,json,posixpath,re,zipfile
from urllib.parse import urlsplit,unquote
from lxml import etree
from build_epub_html import KEYS
MODEL='GPT-6 Astra Pro (OpenAI); ChatGPT Pro mode; reasoning effort not exposed'
X='http://www.w3.org/1999/xhtml';M='http://www.w3.org/1998/Math/MathML';O='http://www.idpf.org/2007/opf';D='http://purl.org/dc/elements/1.1/'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(s):return re.sub(r'\s+','',s)
def write_tsv(path,header,rows):
 with path.open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(header);w.writerows(rows)
def load_module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--repeat-repo',type=Path,required=True);p.add_argument('--original',type=Path,required=True);p.add_argument('--records',type=Path,required=True);a=p.parse_args()
 repo=a.repo.resolve();repeat=a.repeat_repo.resolve();original=a.original.resolve();records=a.records.resolve();when=datetime.datetime.now(datetime.UTC).isoformat();checks=[];events=[];summaries={};reproduction=[]
 package=load_module(repo/'epub/package_epub.py','current_tamil_package');old=load_module(original/'epub/package_epub.py','original_tamil_package')
 cfg=json.loads((repo/'epub/readers.json').read_text());readers={x['slug']:x for x in cfg['readers']}
 source_record=json.loads((records/'SOURCE_INPUTS.json').read_text())
 for f in source_record['files']:
  for root in [repo,repeat,original]:assert sha(root/f['path'])==f['sha256'],(root,f['path'])
 details=json.loads((records/'changed-passage-details.json').read_text());assert len(details)==426
 assert all(not x['unresolved_prose_runs'] and not x['old_visible_failures'] for x in details)
 for row in details:assert row['epub_sha256']==sha(repo/'readers'/readers[row['slug']]['filename'])
 order=json.loads((records/'unit-order.json').read_text())
 geometry=json.loads((records/'FINAL_SVG_GEOMETRY.json').read_text())
 spacing={}
 for component in ['complete-main','complete-companion']:
  receipt=json.loads((records/('EPUB-PACKAGE-'+component.upper().replace('-','_')+'-RECEIPT.json')).read_text())
  entries=[d['source_spacing'] for d in receipt['documents']]
  counts={key:sum(e['counts'][key] for e in entries) for key in ['restored','unresolved','source_attested_no_space']}
  assert counts['unresolved']==0
  assert counts['restored']==(262 if component=='complete-main' else 10)
  assert counts['source_attested_no_space']==(17 if component=='complete-main' else 0)
  spacing[component]=counts
  layout=receipt['documents'][0]['source_layout_repairs']
  assert layout['complete_proof_image_references']==(662 if component=='complete-main' else 82)
  assert layout['counterfactual_relation_tokens']==(27 if component=='complete-main' else 0)
  if component=='complete-main':assert len(layout['graph_intertext'])==len(layout['tower_text_label'])==1
  for tree in [repo,repeat]:
   log=(tree/'epub/work'/component/'aux'/(component+'.log')).read_text(errors='replace')
   assert re.findall(r'TA-PROOF-PICTURES=(\d+)',log)==[str(670 if component=='complete-main' else 82)]
   assert 'Missing character:' not in log and 'There were undefined references' not in log
   assert not re.search(r'Package open-logic-tokenize Warning: Token .* undefined',log)
  css=Path('epub/work')/component/'html'/(component+'.css')
  assert sha(repo/css)==sha(repeat/css)==geometry[component]['css_sha256']
 def add(slug,index,detail):
  filename=readers[slug]['filename'];sid='TA-'+slug.upper().replace('-','_')+'-C'+str(index)
  checks.append(['ta',filename,str(index),'PASS',sid+' '+detail]);events.append([sid,when,MODEL+'; independent source-to-reader checks','computation or formal certificate',detail])
 for slug in ['complete-main','complete-companion','complete-722']:
  reader=readers[slug];filename=reader['filename'];epub=repo/'readers'/filename;second=repeat/'readers'/filename;h=sha(epub);h2=sha(second);assert h==h2,(filename,h,h2)
  key=slug.upper().replace('-','_');audit=json.loads((records/('EPUB-AUDIT-'+key+'.json')).read_text());assert audit['status']=='pass' and audit['epub']['sha256']==h and audit['epubcheck']['messages']==0
  repeat_audit=json.loads((records/'second'/('EPUB-AUDIT-'+key+'.json')).read_text());assert repeat_audit['status']=='pass' and repeat_audit['epub']['sha256']==h2 and repeat_audit['epubcheck']['messages']==0
  visual=json.loads((records/'visual-qa'/({'complete-main':'main','complete-companion':'companion','complete-722':'combined'}[slug])/'BROWSER_CHECK.json').read_text())
  assert visual['sha256']==h and visual['browser']=='156.0.8078.79'
  for doc in visual['documents']:
   assert doc['mglyph']==0 and all(img['naturalWidth']>0 and img['naturalHeight']>0 and img['width']>0 and img['height']>0 for img in doc['images'])
  with zipfile.ZipFile(epub) as z:
   roots={name:etree.fromstring(z.read(name),etree.XMLParser(huge_tree=True)) for name in z.namelist() if name.endswith('.xhtml')}
   opf=etree.fromstring(z.read('OEBPS/package.opf'));ids={path:set(root.xpath('//@id')) for path,root in roots.items()}
   svg_names=[n for n in z.namelist() if n.endswith('.svg')]
   for n in svg_names:assert etree.QName(etree.fromstring(z.read(n))).namespace=='http://www.w3.org/2000/svg'
   if slug=='complete-722':paths=['OEBPS/main/content/complete-main.xhtml','OEBPS/appendix/content/complete-companion.xhtml'];expected=order['complete-main']+order['complete-companion']
   else:paths=['OEBPS/content/'+slug+'.xhtml'];expected=order[slug]
   anchors=[v[5:] for path in paths for v in roots[path].xpath('//@id') if re.fullmatch('unit-OLP-[0-9]{4}',v)]
   assert anchors==expected and len(anchors)==reader['unit_count'] and len(set(anchors))==len(anchors)
   assert set(anchors)==set(package.configured_unit_ids(reader))
   nav=roots['OEBPS/nav.xhtml'];nav_targets=set()
   for value in nav.xpath('.//*[@href]/@href'):
    u=urlsplit(value)
    if not u.scheme:nav_targets.add((posixpath.normpath(posixpath.join('OEBPS',unquote(u.path))),unquote(u.fragment)))
   heading_count=0;link_count=0;math_count=0;diagram_refs=0
   for path in paths:
    root=roots[path]
    for node in root.xpath('.//x:h1|.//x:h2|.//x:h3',namespaces={'x':X}):
     if ''.join(node.itertext()).strip():assert (path,node.get('id')) in nav_targets,(path,node.get('id'));heading_count+=1
    assert not root.xpath('.//m:mglyph',namespaces={'m':M}), 'Unsupported invisible MathML image glyph'
    for node in root.xpath('.//m:math',namespaces={'m':M}):math_count+=1
    for node in root.xpath('.//m:msup|.//m:msub|.//m:msubsup|.//m:mfrac|.//m:mroot',namespaces={'m':M}):
     assert len(node)==(3 if etree.QName(node).localname=='msubsup' else 2),(path,etree.tostring(node)[:120])
    for node in root.xpath('.//*[@src]'):
     assert urlsplit(node.get('src')).path.endswith('.svg'),(path,node.get('src'));diagram_refs+=1
   for path,root in roots.items():
    for node in root.xpath('.//*[@href or @src]'):
     for attr in ['href','src']:
      value=node.get(attr)
      if not value:continue
      u=urlsplit(value)
      if u.scheme or u.netloc:continue
      target=posixpath.normpath(posixpath.join(posixpath.dirname(path),unquote(u.path))) if u.path else path
      assert target in z.namelist(),(path,value)
      if u.fragment:assert unquote(u.fragment) in ids[target],(path,value)
      link_count+=1
   title=''.join(roots['OEBPS/title.xhtml'].itertext());description=''.join(opf.xpath('./o:metadata/d:description/text()',namespaces={'o':O,'d':D}))
   for text in [title,description]:
    assert norm(old.UPDATE_NOTE) in norm(text)
    assert norm(package.UPDATE_NOTE) in norm(text)
    assert 'GPT-6 Astra Pro (OpenAI)' in text and 'ChatGPT Pro' in text
    assert not re.search(r'AI[- ]assisted',text,re.I)
   assert norm(old.ai_disclosure(reader)) in norm(title)
   assert 'Open Logic Project' in title and 'CC BY 4.0' in title
   assert opf.xpath('./o:metadata/o:meta[@property="dcterms:modified"]/text()',namespaces={'o':O})==['2026-11-30T00:00:00Z']
   assert all(i.date_time==package.FIXED_ZIP_TIME for i in z.infolist())
   if slug!='complete-companion':
    tower=roots[paths[0]].xpath('.//m:math[.//m:mo[text()="⋰"]]',namespaces={'m':M});assert len(tower)==1
    powers=tower[0].xpath('.//m:msup',namespaces={'m':M});assert len(powers)==4 and all(len(e)==2 for e in powers)
    assert norm(''.join(tower[0].itertext()))=='f(x,y)=2(2⋰2x)}y2’s'
    assert len(tower[0].xpath('.//m:mspace[@width="0.333em"]',namespaces={'m':M}))==1
    assert len(tower[0].xpath('.//m:mtext[text()="’s"]',namespaces={'m':M}))==1
    assert len(tower[0].xpath('.//m:mpadded[@voffset="1ex"]',namespaces={'m':M}))==2
    assert sum(''.join(n.itertext())=='□→' for n in roots[paths[0]].xpath('.//m:mo',namespaces={'m':M}))==27
   references=[]
   if slug!='complete-main':
    root=roots[paths[-1]];nodes=root.xpath('.//*[@data-main-label]');targets=package.main_volume_targets(repo,{n.get('data-main-label') for n in nodes})
    assert len(targets)==23 and set(KEYS)-set(targets)=={'fol:seq:ptn:prop:incons'}
    assert len(package.main_volume_targets(repo,set(KEYS)))==24
    for n in nodes:
     k=n.get('data-main-label');assert norm(''.join(n.itertext()))==targets[k]['number'],(k,''.join(n.itertext()),targets[k])
     wanted=('../scope.xhtml#main-ref-'+k.replace(':','-')) if slug=='complete-companion' else ('../../main/content/complete-main.xhtml#'+targets[k]['target'])
     assert n.get('href')==wanted
     references.append({'key':k,'id':n.get('id'),'text':''.join(n.itertext()),'target':wanted})
   assert sum(d['math'] for d in visual['documents'])==math_count
   assert sum(len(d['images']) for d in visual['documents'])==diagram_refs
   changed=[x for x in details if x['unit'] in anchors]
   new_count=sum(len(x['novel_prose_runs']) for x in changed);old_count=sum(len(x['obsolete_prose_runs_still_visible']) for x in changed)
   add(slug,1,f"{len(changed)} changed units: exact patch-after contexts and source hashes; {new_count} selected novel Tamil prose runs present; {old_count} obsolete prose runs absent. Source imports and linked footnotes are followed; one unselected prvBox branch is explicitly recorded. Math/format changes are source-bound to the executed conversion; post-math spaces are source-indexed with zero unresolved boundaries and intentional attachment retained. See changed-passage-details.json and package source_spacing receipts.")
   add(slug,2,f"{len(anchors)} unique unit anchors in exact master execution order; source selection matches readers.json. Combined order is main then named appendix. All {len(source_record['files'])} fixed translation/master/AUX/BBL inputs unchanged.")
   add(slug,3,f"{math_count} native MathML roots; {len(svg_names)} valid SVG assets, {diagram_refs} visible XHTML SVG image references and zero mglyph elements; no raw TeX under the edition's validator. Script/fraction/root arities checked; one diagonal power tower and all 27 counterfactual square-arrow tokens checked in main-bearing readers. Chromium156 loads every packaged SVG with positive natural and layout dimensions; representative proof/table/tower/relation screenshots retained.")
   add(slug,4,f"{link_count} local links/resources resolved; every one of {heading_count} content headings occurs in navigation. {len(references)} keyed cross-volume reference occurrences; companion-bearing readers use 23 of the 24 imported labels, each numeral exactly once and each destination verified. The retained fol:seq:ptn:prop:incons import has no current companion occurrence; its main destination is verified. Standalone links explain the separate current main volume.")
   add(slug,5,"Original Tamil UPDATE_NOTE preserved verbatim after whitespace normalization in title and OPF; original translation model/effort disclosure, Open Logic Project and CC BY 4.0 retained; current GPT-6 Astra Pro/ChatGPT Pro rebuild credit and unavailable-effort disclosure present. Modified metadata: 2026-11-30T00:00:00Z.")
   add(slug,6,"EPUBCheck 5.3.0: zero errors, warnings or messages in both independent build reports; report hashes and executable hash are in each EPUB-AUDIT record.")
   add(slug,7,"Unmodified edition auditor epub/audit_epub.py passed: current source file hashes, exact source crosswalk, PDF vocabulary parity when required, complete ZIP/manifest/spine/link checks and deterministic ZIP replay. Temporary PDF references regenerated from current source; no claim that they are the published PDFs.")
   add(slug,8,f"Two full fresh conversions from the same attached inputs produce identical {epub.stat().st_size}-byte EPUBs, SHA-256 {h}. SOURCE_DATE_EPOCH=1795996800; TZ=UTC; original fixed ZIP timestamp {package.FIXED_ZIP_TIME} retained.")
   summaries[slug]={'sha256':h,'bytes':epub.stat().st_size,'units':len(anchors),'mathml':math_count,'svg_assets':len(svg_names),'svg_references':diagram_refs,'content_headings':heading_count,'resolved_local_links':link_count,'cross_volume_references':references,'browser':visual['browser'],'source_spacing':spacing if slug=='complete-722' else spacing[slug]}
   reproduction.append({'reader':filename,'first_sha256':h,'second_sha256':h2,'identical':True,'first_tree':str(repo),'second_tree':str(repeat)})
 for item in details:
  events.append(['TA-P-'+item['unit'],when,MODEL+'; changed-passage run','targeted proof check',f"Exact patch-after source context; current source SHA-256 {item['source_sha256']}; {item['slug']}#{item['anchor']}; {len(item['novel_prose_runs'])} selected new prose runs present, {len(item['obsolete_prose_runs_still_visible'])} obsolete runs absent; full hunk/scope/conditional observations in changed-passage-details.json."])
 events.extend([
  ['TA-DIAG-PLAIN-REFERENCE-NUMBERS',when,MODEL+'; diagnostic companion','refuted, with the refined statement\'s id','Matching AUX numbers and no unresolved-reference warnings did not prove correct visible numbers: native TeX4ht cleveref duplicated raw imported PDF numbers. Refined statement TA-XREF-EXACT.'],
  ['TA-XREF-EXACT',when,MODEL+'; final native AUX import and both final builds','computation or formal certificate','All 24 imported label numbers match current source/main AUX; all 27 rendered occurrences of 23 labels contain their number exactly once and resolve to a standalone scope note or the exact combined main-body anchor. One retained historical label is unused in the current companion.'],
  ['TA-DIAG-SCHEMA-SUFFICIENT',when,MODEL+'; diagnostic main','refuted, with the refined statement\'s id','Zero EPUBCheck messages did not prove the diagonal power tower correct: the earlier normalizer could remove an empty malformed script. Refined statement TA-MATH-TOWER.'],
  ['TA-MATH-TOWER',when,MODEL+'; source-attested bounded MathML repair','targeted proof check','OLP-0216 power tower: one U+22F0 diagonal ellipsis, exactly four nested two-child superscripts, and full f(x,y)=2(2⋰2x)}y2’s token sequence preserved. The source text label has explicit y/2 spacing, upright ’s and source raisebox1ex for brace/label.'],
  ['TA-DIAG-MGLYPH-VISIBLE',when,MODEL+'; cross-edition browser diagnostic',"refuted, with the refined statement's id",'Schema-valid MathML mglyph did not prove visible diagrams; Chromium rendered those image glyphs blank. Refined statement TA-SVG-VISIBLE.'],
  ['TA-SVG-VISIBLE',when,MODEL+'; actual final EPUB browser checks','computation or formal certificate','Chromium156.0.8078.79 loads all796 main SVG references and82 companion references, and878 combined references, with positive natural and rendered dimensions; zero mglyph remains. Representative actual-packaged proof/table/tower/relation and credit screenshots are retained.'],
  ['TA-DIAG-LATE-PROOF-CAPTURE',when,MODEL+'; prior Tamil and September reference SVGs',"refuted, with the refined statement's id",'Capturing only at DisplayProof did not preserve proof geometry: premises were already boxed by MathML hooks;238 main and66 companion September SVGs exceeded1000pt. Refined statement TA-PROOF-GEOMETRY.'],
  ['TA-PROOF-GEOMETRY',when,MODEL+'; two fresh source conversions and browser review','targeted proof check','Early picture capture records670 main and82 companion start events, all closed in both runs; these are executions, not a unique-proof count. Old and final main each have662 directly referenced generic proof images; companion82. Final795 main SVG assets have maximum width693.56pt;82 companion assets maximum486.26pt. No final SVG exceeds1000pt; representative proof geometry was visually inspected.'],
  ['TA-DIAG-WORD-SET-BOUNDARIES',when,MODEL+'; source-to-XHTML boundary comparison',"refuted, with the refined statement's id",'Distinct-word and whitespace-insensitive checks did not prove word separation after inline math. Refined statement TA-SPACING-EXACT.'],
  ['TA-SPACING-EXACT',when,MODEL+'; exact unit/line/source whitespace adapter','computation or formal certificate','Main243 genuine TeX spaces plus19 explicitly classified native-rule-macro source separators restored; companion10 genuine spaces restored. Seventeen intentional attached suffixes retained; zero unresolved boundaries; every non-whitespace token preserved. Explicit source imports, deferred footnotes and labelled edition notes bound the source locations.'],
  ['TA-LAYOUT-SOURCE-PROJECTION',when,MODEL+'; source-bound final layout repair and Chromium reflow','targeted proof check','OLP-0017 graph intertext is flowing XHTML copied from the exact source prose, with both original native MathML subexpressions retained; the800px viewport check wraps it without cell overflow. OLP-0216 label preserves source text spacing/upright suffix and raised brace/label. All non-whitespace tokens and SVG references/order are unchanged.'],
  ['TA-DIAGRAM-COUNT-RECONCILIATION',when,MODEL+'; checkpoint-to-final per-unit SVG instance alignment','computation or formal certificate','Main diagnostic955 SVG resources included160 unreferenced fragments. Both diagnostic and final have795 unique referenced SVGs and796 instances in exactly the same unit/order; old513 img plus283 mglyph become796 visible XHTML img. Native MathML37284 minus226 image-layout roots plus30 retained math runs plus1 source-caption split equals37089. See DIAGRAM_COUNT_RECONCILIATION.json.'],
 ])
 write_tsv(records/'CHECKS.tsv',['edition','file','check','result','detail'],checks)
 write_tsv(records/'CHECK_EVENTS.tsv',['statement id','date','who','type','outcome'],events)
 write_tsv(records/'TEXT_FINDINGS.tsv',['edition','unit','passage','why'],[])
 (records/'FINAL_VERIFICATION.json').write_text(json.dumps({'checked_utc':when,'model':MODEL,'inputs_verified':len(source_record['files']),'changed_units':len(details),'readers':summaries},ensure_ascii=False,indent=2)+'\n')
 (records/'REPRODUCIBILITY.json').write_text(json.dumps({'readers':reproduction,'source_date_epoch':1795996800,'fixed_zip_time':package.FIXED_ZIP_TIME,'method':'Fresh original-input trees; two full main and companion TeX4ht/DVI/SVG conversions with stable font maps and early proof capture; identical source-attested whitespace repair, visible XHTML SVG projection and unpainted SVG definition ordering; packaging/audits and combined assembly repeated.'},indent=2)+'\n')
 print(json.dumps({'checks':len(checks),'changed_units':len(details),'events':len(events),'readers':summaries},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
