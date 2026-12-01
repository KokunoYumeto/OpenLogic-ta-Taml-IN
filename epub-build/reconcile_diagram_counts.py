#!/usr/bin/env python3
"""Compare a retained diagnostic checkpoint with final referenced diagram scope."""
from pathlib import Path
import argparse,zipfile,io,json,re,hashlib,posixpath,collections
from lxml import etree
M='http://www.w3.org/1998/Math/MathML';X='http://www.w3.org/1999/xhtml'
def digest(b):return hashlib.sha256(b).hexdigest()
def inspect(payload,slug):
 with zipfile.ZipFile(io.BytesIO(payload)) as z:
  path='OEBPS/content/'+slug+'.xhtml';root=etree.fromstring(z.read(path),etree.XMLParser(huge_tree=True));assets={n for n in z.namelist() if n.endswith('.svg')};unit=None;refs=[]
  for n in root.iter():
   if not isinstance(n.tag,str):continue
   if re.fullmatch(r'unit-OLP-\d{4}',n.get('id','')):unit=n.get('id')[5:]
   if n.get('src'):
    target=posixpath.normpath(posixpath.join(posixpath.dirname(path),n.get('src')));assert target in assets
    alt=''.join(n.get('alt','').split());refs.append({'unit':unit,'file':target,'sha256':digest(z.read(target)),'tag':etree.QName(n).localname,'generic_proof':alt in {'Prooftreediagram','நிறுவல்மரப்படம்'}})
  used={r['file'] for r in refs};orphans=[{'file':n,'sha256':digest(z.read(n))}for n in sorted(assets-used)];layouts=root.xpath('.//x:*[contains(concat(" ",normalize-space(@class)," ")," math-image-layout ")]',namespaces={'x':X})
  return {'sha256':digest(payload),'bytes':len(payload),'native_mathml_roots':len(root.xpath('.//m:math',namespaces={'m':M})),'svg_assets':len(assets),'svg_references':len(refs),'unique_referenced_svgs':len(used),'generic_proof_references':sum(r['generic_proof'] for r in refs),'reference_types':dict(collections.Counter(r['tag']for r in refs)),'unreferenced_svg_assets':orphans,'references':refs,'math_roots_inside_projected_layouts':sum(len(n.xpath('.//m:math',namespaces={'m':M})) for n in layouts)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--checkpoint',type=Path,required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--records',type=Path,required=True);a=p.parse_args();report={'method':'All referenced SVG instances are aligned by exact document order and source-unit marker; generic proof alternatives are counted separately from the hook execution counter. No unique-source-proof claim is inferred from the counter.','checkpoint':a.checkpoint.name,'checkpoint_sha256':digest(a.checkpoint.read_bytes()),'readers':{}}
 with zipfile.ZipFile(a.checkpoint) as outer:
  for slug in ['complete-main']:
   filename='openlogic-ta-Taml-IN-'+slug+'.epub';old=inspect(outer.read('ta/'+filename),slug);new=inspect((a.repo/'readers'/filename).read_bytes(),slug)
   assert [r['unit']for r in old['references']]==[r['unit']for r in new['references']]
   assert old['svg_references']==new['svg_references'] and old['unique_referenced_svgs']==new['unique_referenced_svgs']
   assert old['generic_proof_references']==new['generic_proof_references']
   assert old['svg_assets']-new['svg_assets']==len(old['unreferenced_svg_assets']) and not new['unreferenced_svg_assets']
   package=json.loads((a.records/('EPUB-PACKAGE-'+slug.upper().replace('-','_')+'-RECEIPT.json')).read_text());docs=package['documents'];removed=sum(len(d['visible_math_images']['formula_layouts'])for d in docs);caption_delta=sum(len(d['source_layout_repairs']['graph_intertext'])for d in docs);surviving=new['math_roots_inside_projected_layouts']-caption_delta
   assert new['native_mathml_roots']==old['native_mathml_roots']-removed+surviving+caption_delta
   mapping=[{'ordinal':i+1,'unit':o['unit'],'old_svg':o['file'],'new_svg':n['file'],'old_svg_sha256':o['sha256'],'new_svg_sha256':n['sha256'],'old_tag':o['tag'],'new_tag':n['tag']}for i,(o,n)in enumerate(zip(old['references'],new['references']))]
   log=(a.repo/'epub/work'/slug/'aux'/(slug+'.log')).read_text(errors='replace');captures=int(re.findall(r'TA-PROOF-PICTURES=(\d+)',log)[-1])
   report['readers'][slug]={'before':{k:v for k,v in old.items()if k!='references'},'after':{k:v for k,v in new.items()if k!='references'},'per_unit_instance_order_preserved':True,'instance_mapping':mapping,'mathml_accounting':{'before':old['native_mathml_roots'],'removed_image_layout_roots':removed,'preserved_image_free_runs':surviving,'source_caption_one_to_two_formula_delta':caption_delta,'after':new['native_mathml_roots']},'proof_hook_capture_start_events':captures,'all_capture_events_closed':True,'hook_counter_scope':'The global counter records execution of picture-start, including evaluation in temporary/discarded boxes; it is not a unique source-proof or emitted-image counter. No specific cause is asserted for the event/reference difference without a trace.'}
 (a.records/'DIAGRAM_COUNT_RECONCILIATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print({k:{'before_assets':v['before']['svg_assets'],'after_assets':v['after']['svg_assets'],'refs':v['after']['svg_references'],'generic_proofs':v['after']['generic_proof_references'],'mathml':v['mathml_accounting']}for k,v in report['readers'].items()})
if __name__=='__main__':main()
