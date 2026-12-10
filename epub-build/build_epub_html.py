#!/usr/bin/env python3
"""Portable Linux port of build/build-epub-html.ps1; source-preserving overlays."""
from __future__ import annotations

def _olp_live_path(base, *parts):
    """Resolve edition-relative inputs after the audited locale migration."""
    import json as _olp_json
    from pathlib import Path as _olp_Path
    relative = _olp_Path(*parts).as_posix()
    mapping = _olp_json.loads((base / 'LIVE_PATH_MAP.json').read_text(encoding='utf-8'))
    destination = mapping['relative_files'].get(relative)
    if destination is None:
        destination = relative
        for old, new in sorted(mapping['relative_directories'].items(), key=lambda item: len(item[0]), reverse=True):
            if relative == old or relative.startswith(old + '/'):
                destination = new + relative[len(old):]
                break
    return base / destination

import argparse, collections, datetime, hashlib, json, os, re, shutil, subprocess, time
from pathlib import Path
from recover_stmary_glyph import recover as recover_stmary
EPOCH='1795996800' # 2026-11-30 00:00:00 UTC
KEYS=['pl:syn:sem:prop:semanticalfacts','fol:seq:ptn:prop:incons','fol:seq:prv:prop:provability-contr','fol:seq:prv:prop:provability-exhaustive','fol:seq:ppr:prop:provability-land-left','fol:seq:ppr:prop:provability-land-right','fol:seq:ppr:prop:provability-lor','fol:seq:ppr:prop:provability-lif-left','fol:seq:ppr:prop:provability-lif-right','fol:ntd:prv:prop:provability-contr','fol:ntd:prv:prop:provability-exhaustive','fol:ntd:ppr:prop:provability-land-left','fol:ntd:ppr:prop:provability-land-right','fol:ntd:ppr:prop:provability-lor','fol:ntd:ppr:prop:provability-lif-left','fol:ntd:ppr:prop:provability-lif-right','mod:bas:iso:thm:isom','mod:bas:dlo:thm:cantorQ','pt:seq:inv:prop:G3c-cont-adm']
KEYS += ['fol:axd:qua:sec','lam:syn:alp:sec','lam:int:bet:sec','lam:syn:eta:sec','fol:axd:prv:prop:prov-incons']
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--slug',choices=['complete-main','complete-companion'],required=True);p.add_argument('--records',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');p.add_argument('--pdf',action='store_true');p.add_argument('--reuse',action='store_true');a=p.parse_args()
 repo=a.repo.resolve();state=a.records.resolve();state.mkdir(parents=True,exist_ok=True)
 master='tamil-complete.tex' if a.slug=='complete-main' else 'tamil-source-companion.tex'
 root=repo/'epub'/'work'/a.slug;aux=root/'aux';html=root/'html';overlay=root/'adapter-translation'
 if not a.reuse:
  if root.exists():shutil.rmtree(root)
  aux.mkdir(parents=True);html.mkdir();shutil.copytree(repo,overlay)
  manifest=[]; seen=set(); script_repairs=0
  for f in sorted(overlay.rglob('*')):
   if not f.is_file():continue
   raw=f.read_text(encoding='utf-8-sig');s=raw
   # TeX4ht changes the caret catcode, so xparse's t^ token shorthand
   # must be expanded using the exact original tokenizer branches.
   def expand_capitalized_token(m):
    article,key,plural=m.groups()
    if article:return r'\Article{'+key+'}~'+r'\printtoken{'+('p' if plural else 's')+'}{'+key+'}'
    return r'\printtoken{'+('P' if plural else 'S')+'}{'+key+'}'
   s=re.sub(r'!!\^(a?)\{([^{}]+)\}(s?)',expand_capitalized_token,s)
   if f.suffix=='.tex':
    ids=set(re.findall(r'^% SEGMENT (OLP-\d{4})-',s,re.M))
    if ids:
     assert len(ids)==1,(f,ids)
     unit=next(iter(ids));assert unit not in seen;seen.add(unit)
     marker=r'\TAUnitAnchor{'+unit+'}'
     if r'\begin{document}' in s:s=s.replace(r'\begin{document}',r'\begin{document}'+'\n'+marker,1)
     else:s=marker+'\n'+s
    if a.slug=='complete-main':
     s,n=re.subn(r'([_^])\\([A-Za-z]+)\{([^{}]*)\}',lambda m:m[1]+'{'+m[0][1:]+'}',s);script_repairs+=n
     if f.stem=='frame-completeness':
      assert s.count(r'R^\Sigma \Delta_1\Delta_2.')==1
      s=s.replace(r'R^\Sigma \Delta_1\Delta_2.',r'R^{\Sigma} \Delta_1\Delta_2.')
     if f.stem=='interpretation-rules':
      blocks=re.findall(r'\\begin\{align\*\}.*?\\end\{align\*\}',s,re.S);assert len(blocks)==1
      block=blocks[0];assert block.count(r'\DisplayProof')==2
      repl=block.replace(r'\begin{align*}',r'\begin{center}').replace(r'\end{align*}',r'\end{center}')
      repl=re.sub(r'(?m)^[ \t]*&[ \t]*\r?\n','',repl)
      repl=re.sub(r'(?m)^[ \t]*\\\\[ \t]*\r?\n',lambda m:'\\par\n',repl).replace(r'& \Axiom',r'\Axiom')
      s=s.replace(block,repl)
    # maxwidth is a print-only lrbox; its contents stay in normal reflow.
    s=s.replace(r'\begin{maxwidth}','').replace(r'\end{maxwidth}','')
   if f.suffix=='.sty':s=s.replace('{Cambria}','{DejaVu Serif}').replace('{Times New Roman}','{DejaVu Serif}')
   if s!=raw:
    f.write_text(s,encoding='utf-8');manifest.append({'path':f.relative_to(overlay).as_posix(),'source_sha256':digest(_olp_live_path(repo, f.relative_to(overlay))),'adapter_sha256':digest(f)})
  if a.slug=='complete-main':assert script_repairs==65,script_repairs
  text=(repo/'build'/master).read_text(encoding='utf-8-sig')
  text=text.replace('../translation','../epub/work/'+a.slug+'/adapter-translation')
  text=text.replace('Nirmala UI','Noto Sans Tamil').replace('Consolas','DejaVu Sans Mono')
  text=text.replace(r'\usepackage[no-math]{fontspec}',r'\usepackage[no-math]{fontspec}'+r'\ifLuaTeX\directlua{luaotfload.add_fallback("ta-latin", {"DejaVu Serif:mode=node;"})}\fi')
  text=text.replace('Script=Tamil,Renderer=HarfBuzz,','Script=Tamil,Renderer=HarfBuzz,RawFeature={fallback=ta-latin},')
  text=re.sub(r'\\input\{[^}]*tamil-pdf-math.sty\}', '% PDF ActualText wrappers are not used in native MathML.',text)
  text='\\ifdefined\\partokencontext\\partokencontext=0\\relax\\fi\n'+text
  setup=r'''
\newcommand\TAUnitAnchor[1]{\typeout{TA-UNIT: #1}\ifdefined\HCode\HCode{<span id="unit-#1" class="source-unit-anchor"></span>}\fi}
'''
  setup+=Path(__file__).with_name('proof_picture_hooks.tex').read_text(encoding='utf-8')
  text=text.replace(r'\input{\olpath/sty/open-logic.sty}',r'\input{\olpath/sty/open-logic.sty}'+setup)
  label_input=''
  if a.slug=='complete-companion':
   wanted=set(KEYS+[k+'@cref' for k in KEYS]);defs=[]
   for line in (repo/'build/tamil-complete.aux').read_text().splitlines():
    m=re.match(r'^\\newlabel\{([^}]+)\}(\{.*\})$',line)
    if m and m[1] in wanted:
     fields=m[2][1:-1];prefix=r'\expandafter\gdef\csname r@'+m[1]+r'\endcsname{'
     original=prefix+fields+'}'
     if not m[1].endswith('@cref'):
      depth=1;end=1
      while depth:
       if fields[end]=='{':depth+=1
       if fields[end]=='}':depth-=1
       end+=1
      number=fields[1:end-1]
      linked=r'{\rEfLiNK{TAEXT:'+m[1]+'}{'+number+'}}'+fields[end:]
      # TeX4ht's cleveref expects a link-producing first field. A plain
      # PDF number there is printed twice. Preserve the PDF branch exactly.
      defs.append(r'\ifdefined\HCode'+prefix+linked+r'}\else'+original+r'\fi')
     else:defs.append(original)
   assert len(defs)==2*len(KEYS),len(defs)
   (aux/'main-volume-labels.tex').write_text('\n'.join(defs)+'\n')
   text=text.replace(r'\externaldocument{tamil-complete}[tamil-complete.pdf]','% Cross-volume labels imported explicitly below.')
   label_input=r'\input{../epub/work/'+a.slug+'/aux/main-volume-labels.tex}'+'\n'
   text=text.replace(r'\href{tamil-complete.pdf}{முதன்மை வாசிப்பு நூலைத் திறக்க}','முதன்மை EPUB வாசிப்பு நூல் தனியாக வழங்கப்படுகிறது')
   text=text.replace('பிற மேற்கோள்கள் முதன்மை நூலுக்கும் செல்கின்றன.','பிற மேற்கோள்கள் முதன்மை நூலின் இடங்களைச் சுட்டுகின்றன.')
  compat='\\ifdefined\\HCode\n\\catcode 33=12\\relax\n\\AtBeginDocument{\\catcode 33=13\\relax}\n\\fi\n'
  text=text.replace(r'\begin{document}',compat+label_input+r'\begin{document}',1)
  adapted=aux/(a.slug+'-epub-master.tex');adapted.write_text(text)
  # Reuse the current authoritative bibliography, not the old reader's data.
  shutil.copyfile(repo/'build'/master.replace('.tex','.bbl'),aux/(a.slug+'.bbl'))
  (state/(a.slug+'-adapter.json')).write_text(json.dumps({'source_date_epoch':EPOCH,'master':master,'master_sha256':digest(repo/'build'/master),'adapted_sha256':digest(adapted),'unit_markers':len(seen),'script_repairs':script_repairs,'overlays':manifest},ensure_ascii=False,indent=2)+'\n')
 if a.prepare_only:return
 env=os.environ.copy();env.update(SOURCE_DATE_EPOCH=EPOCH,FORCE_SOURCE_DATE='1',TZ='UTC')
 start=time.monotonic();adapted=aux/(a.slug+'-epub-master.tex')
 if a.pdf:
  out=root/'pdf';out.mkdir(exist_ok=True)
  shutil.copyfile(repo/'build'/master.replace('.tex','.bbl'),out/(a.slug+'.bbl'))
  cmd=['lualatex','-interaction=batchmode','-halt-on-error','-jobname='+a.slug,'-output-directory='+str(out),str(adapted)]
  log=state/(a.slug+'-pdf-console.log')
  with log.open('w') as fp:
   for i in range(3):
    r=subprocess.run(cmd,cwd=repo/'build',env=env,stdout=fp,stderr=subprocess.STDOUT);assert r.returncode==0,(cmd,r.returncode)
  target=repo/'readers'/master.replace('.tex','.pdf');target.parent.mkdir(exist_ok=True);shutil.copyfile(out/(a.slug+'.pdf'),target)
 else:
  cmd=['make4ht','-a','info','-l','-b','tex4ht','-f','html5','-d',str(html),'-B',str(aux),'-j',a.slug,str(adapted),'mathml,charset=utf-8,fn-in','','','-no-shell-escape -interaction=nonstopmode -halt-on-error']
  log=state/(a.slug+'-make4ht-console.log')
  if log.exists():
   k=1
   while log.with_name(log.stem+f'-attempt{k:02d}'+log.suffix).exists():k+=1
   shutil.copyfile(log,log.with_name(log.stem+f'-attempt{k:02d}'+log.suffix))
  with log.open('w') as fp:r=subprocess.run(cmd,cwd=repo/'build',env=env,stdout=fp,stderr=subprocess.STDOUT)
  (state/(a.slug+'-conversion.json')).write_text(json.dumps({'command':cmd,'cwd':str(repo/'build'),'exit_code':r.returncode,'seconds':time.monotonic()-start,'source_date_epoch':EPOCH},indent=2)+'\n')
  effective_code=recover_stmary(repo,a.slug,state,r.returncode)
  assert effective_code==0,(cmd,r.returncode)
  engine_log=(aux/(a.slug+'.log')).read_text(errors='replace')
  defects=[line for line in engine_log.splitlines() if 'Missing character:' in line or re.search(r'Package open-logic-tokenize Warning: Token .* undefined',line) or 'There were undefined references' in line]
  assert not defects,('Unresolved rendering defects in final TeX pass',defects[:20])
  # Absolute -B paths make make4ht also copy to a nested workspace path.
  # Its filters operate on aux files; collect exactly that authoritative set.
  if html.exists():shutil.rmtree(html)
  html.mkdir()
  for f in aux.rglob('*'):
   if f.is_file() and f.suffix.lower() in {'.html','.xhtml','.css','.svg','.png','.jpg','.jpeg','.gif','.webp','.woff','.woff2','.otf','.ttf'}:
    dest=html/f.relative_to(aux);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dest)
  assert list(html.glob('*.html'))
 print(json.dumps({'slug':a.slug,'pdf':a.pdf,'elapsed_seconds':time.monotonic()-start}))
if __name__=='__main__':main()
