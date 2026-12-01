#!/usr/bin/env python3
"""Package/audit completed conversions with retained console and stage timings."""
from pathlib import Path
import argparse,datetime,json,subprocess,sys,time

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--records',type=Path,required=True);p.add_argument('--epubcheck-jar',type=Path,required=True);p.add_argument('--companion-only',action='store_true');a=p.parse_args();repo=a.repo.resolve();records=a.records.resolve();jar=a.epubcheck_jar.resolve()
 stages=[]
 for slug in (['complete-companion'] if a.companion_only else ['complete-main','complete-companion']):
  stages.extend([(slug+'-package',[sys.executable,repo/'epub/package_epub.py',slug,'--repo',repo,'--state',records]),(slug+'-audit',[sys.executable,repo/'epub/audit_epub.py',slug,'--repo',repo,'--state',records,'--epubcheck-jar',jar])])
 stages.extend([('complete-722-package',[sys.executable,repo/'build/assemble-complete-722-epub.py','--repo',repo,'--state',records]),('complete-722-audit',[sys.executable,repo/'epub/audit_epub.py','complete-722','--repo',repo,'--state',records,'--epubcheck-jar',jar])])
 for name,cmd in stages:
  started=datetime.datetime.now(datetime.UTC).isoformat();tic=time.monotonic()
  with (records/(name+'-console.log')).open('w') as f:r=subprocess.run([str(x) for x in cmd],stdout=f,stderr=subprocess.STDOUT)
  row={'stage':name,'started_utc':started,'finished_utc':datetime.datetime.now(datetime.UTC).isoformat(),'seconds':time.monotonic()-tic,'exit_code':r.returncode,'command':[str(x) for x in cmd]}
  with (records/'STAGE_TIMINGS.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
  print(json.dumps(row),flush=True)
  if r.returncode:raise SystemExit(r.returncode)
if __name__=='__main__':main()
