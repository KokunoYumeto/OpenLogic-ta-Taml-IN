#!/usr/bin/env python3
"""Rebuild, audit and compare all three Tamil readers from the supplied tree.
Apply ../TOOL_CHANGES.patch to the attached ta/tree first; never edit translated
unit files. Required commands: make4ht, dvilualatex, lualatex, tex4ht, t4ht,
dvisvgm, pdftotext, Java and EPUBCheck 5.3.0.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,time
from pypdf import PdfWriter

def main():
 p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--epubcheck-jar',type=Path,required=True);p.add_argument('--repeat',type=int,default=2,choices=[1,2]);a=p.parse_args()
 repo=a.tree.resolve();out=a.output.resolve();jar=a.epubcheck_jar.resolve();out.mkdir(parents=True,exist_ok=True);records=out/'records';records.mkdir(exist_ok=True)
 script=Path(__file__).resolve().parent/'build_epub_html.py';env=os.environ.copy();env.update(SOURCE_DATE_EPOCH='1795996800',FORCE_SOURCE_DATE='1',TZ='UTC')
 runs=[]
 for index in range(1,a.repeat+1):
  runstate=repo/'epub'/'verification'/f'build-{index}';runstate.mkdir(parents=True,exist_ok=True);started=time.monotonic()
  def run(cmd,log):
   with (runstate/log).open('w') as f:r=subprocess.run([str(x) for x in cmd],env=env,stdout=f,stderr=subprocess.STDOUT)
   if r.returncode:raise RuntimeError(f'{cmd} failed; see {runstate/log}')
  for slug in ['complete-main','complete-companion']:
   args=[sys.executable,script,'--repo',repo,'--slug',slug,'--records',runstate]
   run(args,slug+'-driver.log')
   run(args+['--reuse','--pdf'],slug+'-pdf-driver.log')
   run([sys.executable,repo/'epub/package_epub.py',slug,'--repo',repo,'--state',runstate],slug+'-package.log')
   run([sys.executable,repo/'epub/audit_epub.py',slug,'--repo',repo,'--state',runstate,'--epubcheck-jar',jar],slug+'-audit.log')
  writer=PdfWriter()
  for n in ['tamil-complete.pdf','tamil-source-companion.pdf']:writer.append(str(repo/'readers'/n))
  with (repo/'readers/openlogic-ta-Taml-IN-complete-722.pdf').open('wb') as f:writer.write(f)
  run([sys.executable,repo/'build/assemble-complete-722-epub.py','--repo',repo,'--state',runstate],'complete-722-package.log')
  run([sys.executable,repo/'epub/audit_epub.py','complete-722','--repo',repo,'--state',runstate,'--epubcheck-jar',jar],'complete-722-audit.log')
  hashes={}
  for slug in ['complete-main','complete-companion','complete-722']:
   name='openlogic-ta-Taml-IN-'+slug+'.epub';f=repo/'readers'/name;hashes[name]=hashlib.sha256(f.read_bytes()).hexdigest();shutil.copyfile(f,out/name)
   key=slug.upper().replace('-','_')
   shutil.copyfile(runstate/f'EPUBCHECK-{key}.json',out/(name+'.epubcheck.json'))
   shutil.copyfile(runstate/f'EPUB-AUDIT-{key}.json',out/f'EPUB-AUDIT-{key}.json')
  runs.append({'build':index,'seconds':time.monotonic()-started,'sha256':hashes})
  for f in runstate.iterdir():
   if f.is_file():shutil.copyfile(f,records/(f'build-{index}-'+f.name))
 report={'source_date_epoch':1795996800,'runs':runs,'independent_full_builds':len(runs),'equal':len(runs)==2 and runs[0]['sha256']==runs[1]['sha256']}
 (records/'REPRODUCIBILITY.json').write_text(json.dumps(report,indent=2)+'\n')
 if a.repeat==2 and not report['equal']:raise RuntimeError('Independent EPUB builds differ; inspect REPRODUCIBILITY.json')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
