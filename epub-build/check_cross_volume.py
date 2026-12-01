#!/usr/bin/env python3
"""Prove each bounded imported companion reference names a current main target."""
import argparse,importlib.util,json,re,zipfile
from pathlib import Path
from lxml import etree

def group(s,start):
 assert s[start]=='{';depth=0
 for k in range(start,len(s)):
  if s[k]=='{':depth+=1
  elif s[k]=='}':
   depth-=1
   if depth==0:return s[start+1:k],k+1
 raise ValueError('Unbalanced AUX record')
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--records',type=Path,required=True);a=p.parse_args();repo=a.repo.resolve()
 spec=importlib.util.spec_from_file_location('adapter',Path(__file__).with_name('build_epub_html.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 old=(repo/'build/tamil-complete.aux').read_text();new=(repo/'epub/work/complete-main/aux/complete-main.aux').read_text();rows=[]
 with zipfile.ZipFile(repo/'readers/openlogic-ta-Taml-IN-complete-main.epub') as z:
  root=etree.fromstring(z.read('OEBPS/content/complete-main.xhtml'),etree.XMLParser(huge_tree=True));ids=set(root.xpath('//@id'))
 for key in m.KEYS:
  prefix=r'\newlabel{'+key+'}'
  o=next(x for x in old.splitlines() if x.startswith(prefix));n=next(x for x in new.splitlines() if x.startswith(prefix))
  outer,_=group(o,len(prefix));number,_=group(outer,0)
  outer,_=group(n,len(prefix));rendered,_=group(outer,0)
  assert rendered.startswith(r'\rEfLiNK'),(key,rendered)
  target,pos=group(rendered,len(r'\rEfLiNK'));display,_=group(rendered,pos)
  reader_number=re.sub(r'^\\csname :autoref\\endcsname\{[^}]*\}','',display)
  canonical=lambda s:re.sub(r'[{}\s]','',s)
  assert canonical(reader_number)==canonical(number),(key,number,reader_number)
  assert target in ids,(key,target)
  rows.append({'label':key,'source_aux_number':number,'reader_number':reader_number,'main_epub_anchor':'OEBPS/content/complete-main.xhtml#'+target,'combined_epub_anchor':'OEBPS/main/content/complete-main.xhtml#'+target,'pass':True})
 a.records.mkdir(parents=True,exist_ok=True)
 (a.records/'CROSS_VOLUME_REFERENCE_TARGETS.json').write_text(json.dumps({'label_count':len(rows),'ordinary_and_cleveref_records':2*len(rows),'targets':rows},ensure_ascii=False,indent=2)+'\n')
 print('Verified',len(rows),'current main-volume targets and displayed numbers.')
if __name__=='__main__':main()
