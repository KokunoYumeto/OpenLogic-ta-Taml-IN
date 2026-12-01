#!/usr/bin/env python3
"""Render the legacy St Mary arrow glyph as SVG using its actual IDV request."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess

def recover(repo,slug,records,converter_code=0):
 aux=Path(repo)/'epub/work'/slug/'aux';html=aux/(slug+'.html');lg=aux/(slug+'.lg')
 if slug!='complete-main' or not html.exists() or not lg.exists():return converter_code
 needs=re.findall(r'^--- needs --- '+re.escape(slug)+r'\.idv\[(\d+)\] ==> (\S+) ---$',lg.read_text(),re.M)
 match=[(int(page),name) for page,name in needs if name=='stmary10-2d.png']
 if not match:return converter_code
 assert len(match)==1,match
 page,png=match[0];text=html.read_text();pattern=r'src=([\'\"])stmary10-2d\.(?:png|svg)\1';count=len(re.findall(pattern,text))
 if not count:return converter_code
 missing=[name for _,name in needs if not (aux/name).is_file() or not (aux/name).stat().st_size]
 if converter_code and set(missing)!={png}:return converter_code
 cmd=['dvisvgm','-n','-p',str(page),'--exact','-c','1.4,1.4','--embed-bitmaps','-o','stmary10-2d.svg',slug+'.idv']
 r=subprocess.run(cmd,cwd=aux,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 (Path(records)/(slug+'-glyph-recovery.log')).write_text(r.stdout)
 svg=aux/'stmary10-2d.svg';assert r.returncode==0 and svg.exists() and b'<svg' in svg.read_bytes(),r.stdout
 text=re.sub(pattern,lambda m:'src='+m[1]+'stmary10-2d.svg'+m[1],text)
 # Only this recovered operator's formerly unknown alternative is replaced.
 def fix_alt(m):
  tag=m[0]
  if re.search(r'src=[\'\"]stmary10-2d\.svg[\'\"]',tag):
   tag=re.sub(r'alt=([\'\"])(?:\?\?\?)?\1',lambda x:'alt='+x[1]+'left-right arrow equality'+x[1],tag)
  return tag
 text=re.sub(r'<img\b[^>]*>',fix_alt,text)
 html.write_text(text)
 if (aux/png).exists():(aux/png).unlink()
 (Path(records)/(slug+'-glyph-recovery.json')).write_text(json.dumps({'original_converter_exit_code':converter_code,'idv_page':page,'requested_assets':len(needs),'replaced_references':count,'svg_sha256':hashlib.sha256(svg.read_bytes()).hexdigest(),'dvisvgm_exit_code':r.returncode},indent=2)+'\n')
 return 0
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--slug',default='complete-main');p.add_argument('--records',type=Path,required=True);p.add_argument('--converter-code',type=int,default=0);a=p.parse_args();raise SystemExit(recover(a.repo.resolve(),a.slug,a.records.resolve(),a.converter_code))
