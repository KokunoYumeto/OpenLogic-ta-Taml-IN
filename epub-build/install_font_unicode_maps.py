#!/usr/bin/env python3
"""Derive physical newtx maps from TeX4ht's correct ntxsyc Unicode mapping.

Run before conversion, after newtx and TeX4ht are installed. The newtx virtual
fonts ntxsyc/ntxbsyc map identical character slots to physical txsyc/txbsyc;
TeX4ht processes the physical fonts. Verify these virtual maps with vftovp if
using another newtx release. Only header/footer and CSS font names change.
"""
from pathlib import Path
import argparse,hashlib,json

def main():
 p=argparse.ArgumentParser();p.add_argument('--texmf',type=Path,required=True);p.add_argument('--record',type=Path);a=p.parse_args()
 root=a.texmf/'tex4ht/ht-fonts';source=root/'unicode/txsyc/ntxsyc.htf';original=source.read_text()
 assert original.startswith('ntxsyc 0 152\n') and original.count('ntxsyc 0 152')==2
 records=[]
 for font,relative in [('txsyc','unicode/txsyc/txsyc.htf'),('txbsyc','unicode/txfonts/txbsyc.htf')]:
  dest=root/relative;prior=hashlib.sha256(dest.read_bytes()).hexdigest() if dest.exists() else None
  content=original.replace('ntxsyc 0 152',font+' 0 152').replace('htfcss:  ntxsyc','htfcss:  '+font).replace("font-family: 'txsyc'","font-family: '"+font+"'")
  dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(content)
  records.append({'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'destination':str(dest),'prior_sha256':prior,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
 result=json.dumps(records,indent=2)+'\n'
 if a.record:a.record.write_text(result)
 print(result)
if __name__=='__main__':main()
