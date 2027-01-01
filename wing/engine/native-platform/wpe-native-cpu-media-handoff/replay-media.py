#!/usr/bin/env python3
"""Apply the exact developer-only CPU media source chain to the original verified WPE source."""
import argparse,hashlib,runpy,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CANON=runpy.run_path(str(ROOT.parent/'wpe-selected-graceful-close/verify-final-source.py'))['canonical']
BASE='3b54d8e43dca1328c58b17c96ddd730b5d9a3979551339b502548484a5d766a2'
VISUAL='7c626f73b96136e62f3c5da4d3e10998737e1e28342111a1d7835894a74a3f01'
MEDIA='37d1a15fd12abffbe00413ddfda92a2b633c5c2e248413a8efcd771bd4b93a07'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--verify-only',action='store_true');a=p.parse_args();s=a.source.resolve()
 def check(expected):
  actual=CANON(s);assert actual['sha256']==expected,actual;return actual
 if a.verify_only:print(check(MEDIA));return
 check(BASE)
 for line in (ROOT/'patches.sha256').read_text().splitlines():
  digest,name=line.split('  ',1); patch=ROOT/name;assert hashlib.sha256(patch.read_bytes()).hexdigest()==digest
  with patch.open('rb') as f:subprocess.run(['patch','--fuzz=0','-p1','--directory',str(s)],stdin=f,check=True)
  if name.startswith('patches/0001-'):check(VISUAL)
 print(check(MEDIA))
if __name__=='__main__':main()
