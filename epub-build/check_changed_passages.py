#!/usr/bin/env python3
"""Trace every supplied Tamil patch file to a compiled unit and its EPUB anchor.

Checks source after-lines against the exact supplied patch, source hashes and
source-preserving build overlays, executed unit markers, and novel contiguous
Tamil prose runs where the patch contains them. Detailed observations are kept
separately from the compact changed-unit TSV; metadata-only changes are explicit.
"""
from __future__ import annotations
import argparse, collections, csv, hashlib, json, re, unicodedata, zipfile
from pathlib import Path
from lxml import etree
NS={'x':'http://www.w3.org/1999/xhtml'}
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(s):return re.sub(r'\s+','',unicodedata.normalize('NFC',s))
def strip_comments(text):
 out=[]
 for line in text.splitlines():
  stop=len(line)
  for i,char in enumerate(line):
   if char!='%':continue
   k=i-1
   while k>=0 and line[k]=='\\':k-=1
   if (i-1-k)%2==0:stop=i;break
  out.append(line[:stop])
 return '\n'.join(out)
def selected_conditionals(text):
 # These two settings are explicit in the loaded upstream configuration
 # (prvBox) and current Tamil master (FOL). Unknown tags remain untouched.
 known={'FOL':True,'prvBox':True};excluded=[]
 def group(s,start):
  while start<len(s) and s[start].isspace():start+=1
  assert s[start]=='{',(start,s[start:start+40])
  depth=1;i=start+1
  while depth:
   if s[i]=='\\':i+=2;continue
   if s[i]=='{':depth+=1
   if s[i]=='}':depth-=1
   i+=1
  return s[start+1:i-1],i
 def project(s):
  out=[];pos=0
  while True:
   m=re.search(r'\\iftag\s*\{',s[pos:])
   if not m:out.append(s[pos:]);break
   start=pos+m.start();out.append(s[pos:start]);tag,end=group(s,start+len('\\iftag'));yes,end=group(s,end);no,end=group(s,end)
   if tag in known:
    excluded.append({'tag':tag,'value':known[tag],'unselected_source':no if known[tag] else yes})
    out.append(project(yes if known[tag] else no))
   else:out.append(s[start:end])
   pos=end
  return ''.join(out)
 return project(strip_comments(text)),excluded
def chunks(text):
 out=[]
 for block in re.split(r'(?m)^--- before/',text)[1:]:
  lines=block.splitlines();path=lines[0];hunks=[];cur=None
  for line in lines[2:]:
   m=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',line)
   if m:
    cur={'old_start':int(m[1]),'new_start':int(m[3]),'lines':[]};hunks.append(cur)
   elif cur is not None:cur['lines'].append(line)
  out.append((path,hunks))
 return out
def unit_texts(payload):
 root=etree.fromstring(payload,etree.XMLParser(huge_tree=True));d={};order=[];current=None;links=collections.defaultdict(set)
 for event,node in etree.iterwalk(root,events=('start','end')):
  if not isinstance(node.tag,str):continue
  if event=='start':
   ident=node.get('id','')
   if re.fullmatch('unit-OLP-[0-9]{4}',ident):
    current=ident[5:];assert current not in d,current;d[current]=[];order.append(current)
   if current is not None and node.text:d[current].append(node.text)
   if current is not None and re.fullmatch(r'#fn[^#]+',node.get('href','')) and not node.get('href').endswith('-bk'):
    links[current].add(node.get('href')[1:])
  elif current is not None and node.tail:d[current].append(node.tail)
 notes={}
 byid={n.get('id'):n for n in root.iter() if isinstance(n.tag,str) and n.get('id')}
 for unit,targets in links.items():
  notes[unit]={}
  for target in sorted(targets):
   node=byid[target]
   parents=[p for p in node.iterancestors() if 'footnotetext' in p.get('class','').split()]
   assert len(parents)==1,(unit,target)
   notes[unit][target]=norm(''.join(parents[0].itertext()))
 return {k:norm(''.join(v)) for k,v in d.items()},order,notes

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--patch',type=Path,required=True);p.add_argument('--records',type=Path,required=True);a=p.parse_args();repo=a.repo.resolve();records=a.records.resolve()
 cfg=json.loads((repo/'epub/readers.json').read_text());readers={x['slug']:x for x in cfg['readers'] if x['slug'] in {'complete-main','complete-companion','complete-722'}}
 texts={};orders={};hashes={};notes={}
 for slug in ['complete-main','complete-companion']:
  fn=repo/'readers'/readers[slug]['filename'];hashes[slug]=sha(fn.read_bytes())
  with zipfile.ZipFile(fn) as z:texts[slug],orders[slug],notes[slug]=unit_texts(z.read('OEBPS/content/'+slug+'.xhtml'))
  executed=re.findall(r'TA-UNIT: (OLP-\d{4})',(repo/'epub/work'/slug/'aux'/f'{slug}.log').read_text(errors='replace'))
  assert executed==orders[slug],(slug,len(executed),len(orders[slug]))
  r=readers[slug];wanted=r.get('unit_ids',[f'OLP-{x:04}' for x in range(r['first_unit'],r['last_unit']+1) if f'OLP-{x:04}' not in r.get('omit_units',[])])
  assert set(wanted)==set(orders[slug]),(slug,set(wanted)-set(orders[slug]),set(orders[slug])-set(wanted))
 # A section can import a separately numbered rule-table unit and then
 # resume its own prose. Its continuation lies after that child's marker.
 # Follow only explicit source subfile edges, never arbitrary nearby units.
 children={}
 for f in (repo/'translation').rglob('*.tex'):
  raw=f.read_text(encoding='utf-8-sig');ids=set(re.findall(r'^% SEGMENT (OLP-\d{4})-',raw,re.M))
  if len(ids)!=1:continue
  unit=next(iter(ids));children[unit]=[]
  for name in re.findall(r'\\subfile\{([^{}]+)\}',strip_comments(raw)):
   child=(f.parent/name).with_suffix('.tex')
   if not child.is_file():continue
   ci=set(re.findall(r'^% SEGMENT (OLP-\d{4})-',child.read_text(encoding='utf-8-sig'),re.M))
   if len(ci)==1:children[unit].append(next(iter(ci)))
 def descendants(unit,seen=None):
  seen=set() if seen is None else seen
  assert unit not in seen,('cyclic source import',unit)
  result=[]
  for child in children.get(unit,[]):result.extend([child]+descendants(child,seen|{unit}))
  return result
 details=[];rows=[]
 for path,hunks in chunks(a.patch.read_text(encoding='utf-8-sig')):
  source=(repo/path).read_text(encoding='utf-8-sig');lines=source.splitlines();units=set(re.findall(r'^% SEGMENT (OLP-\d{4})-',source,re.M));assert len(units)==1,(path,units);unit=next(iter(units));slug='complete-main' if unit in texts['complete-main'] else 'complete-companion'
  scope=[unit]+[u for u in descendants(unit) if u in texts[slug]]
  locations={'unit-'+u:texts[slug][u] for u in scope}
  for u in scope:locations.update(notes[slug].get(u,{}))
  visible='\n'.join(locations.values())
  added=[];removed=[];observations=[]
  for h in hunks:
   after=[x[1:] for x in h['lines'] if x[:1] in {' ','+'}];before=[x[1:] for x in h['lines'] if x[:1] in {' ','-'}]
   start=h['new_start']-1
   assert lines[start:start+len(after)]==after,(path,h['new_start'],'patch after-context differs')
   aa=[x[1:] for x in h['lines'] if x.startswith('+')];rr=[x[1:] for x in h['lines'] if x.startswith('-')]
   added.extend(aa);removed.extend(rr)
   observations.append({'after_line':h['new_start'],'after_lines':len(after),'after_context_sha256':sha('\n'.join(after).encode()),'patch_matches_current_source':True})
  content_added=[strip_comments(s) for s in added if strip_comments(s).strip()];content_removed=[strip_comments(s) for s in removed if strip_comments(s).strip()]
  # Contiguous prose runs avoid interpreting TeX control words as visible text.
  runs=lambda ss:set(norm(x) for s in ss for x in re.findall(r'[\u0B80-\u0BFF]+(?:[ \t]+[\u0B80-\u0BFF]+){1,}',s) if len(norm(x))>=16)
  new_runs=runs(content_added)-runs(content_removed);old_runs=runs(content_removed)-runs(content_added)
  # Only these two observed exceptions need conditional interpretation;
  # this checker deliberately does not pretend to be a full TeX engine.
  selected,excluded=selected_conditionals(source) if unit in {'OLP-0069','OLP-0454'} else (strip_comments(source),[])
  unselected={x:[e['tag'] for e in excluded if x in norm(e['unselected_source'])] for x in new_runs if x not in norm(selected)}
  unselected={x:tags for x,tags in unselected.items() if tags}
  new_runs-=set(unselected)
  visible_new={x:x in visible for x in sorted(new_runs)}
  # A removed phrase can legitimately occur elsewhere in the same current
  # unit. Only absence claims for phrases absent in current source are made.
  # Remove TeX command names and grouping after selecting the edition's
  # known conditional branches. This recognizes retained wording that now
  # surrounds a macro, instead of misidentifying it as obsolete prose.
  current=norm(re.sub(r'\\[A-Za-z@]+\*?','',selected).replace('{','').replace('}',''))
  obsolete={x:x in visible for x in sorted(old_runs) if x not in current}
  record={'unit':unit,'source':path,'source_sha256':sha((repo/path).read_bytes()),'slug':slug,'epub_sha256':hashes[slug],'anchor':'unit-'+unit,'patch_hunks':observations,'content_added_lines':len(content_added),'content_removed_lines':len(content_removed),'metadata_only':not content_added and not content_removed,'novel_prose_runs':visible_new,'obsolete_prose_runs_still_visible':obsolete,'executed_and_rendered':True}
  details.append(record)
  record['source_subfile_continuation_units']=scope[1:]
  record['linked_footnotes']={u:sorted(notes[slug].get(u,{})) for u in scope if notes[slug].get(u)}
  record['unselected_conditional_prose_runs']=unselected
  record['novel_prose_locations']={x:[k for k,v in locations.items() if x in v] for x in sorted(new_runs)}
  # Do not silently claim a phrase test passed: unresolved phrases cause an
  # explicit failure and must be investigated against the actual renderer.
  bad_new=[x for x,b in visible_new.items() if not b];bad_old=[x for x,b in obsolete.items() if b]
  record['unresolved_prose_runs']=bad_new;record['old_visible_failures']=bad_old
  status='PASS' if not bad_new and not bad_old else 'INVESTIGATE'
  rows.append(['ta',unit,path,readers[slug]['filename']+'!OEBPS/content/'+slug+'.xhtml#unit-'+unit,status])
 (records/'changed-passage-details.json').write_text(json.dumps(details,ensure_ascii=False,indent=2)+'\n')
 with (records/'CHANGED_PASSAGES.tsv').open('w') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['edition','unit','source file','reader file and anchor where the new text stands','result']);w.writerows(sorted(rows,key=lambda r:r[1]))
 (records/'unit-order.json').write_text(json.dumps(orders,indent=2)+'\n')
 print(json.dumps({'changed_units':len(rows),'pass':sum(r[-1]=='PASS' for r in rows),'investigate':sum(r[-1]!='PASS' for r in rows),'new_runs':sum(len(x['novel_prose_runs']) for x in details),'old_runs':sum(len(x['obsolete_prose_runs_still_visible']) for x in details)}))
if __name__=='__main__':main()
