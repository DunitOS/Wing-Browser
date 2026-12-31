#!/usr/bin/env python3
"""Canonical actual final WebKit source tree check (content/executable/symlink)."""
import hashlib,json,os,stat,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent

def canonical(root):
    root=Path(root).resolve();h=hashlib.sha256();count=0
    for p in sorted(root.rglob('*'),key=lambda p:p.relative_to(root).as_posix()):
        name=p.relative_to(root).as_posix()
        if p.is_symlink():record=['link',name,os.readlink(p)]
        elif p.is_file():
            with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
            record=['file',name,bool(p.stat().st_mode&0o111),p.stat().st_size,digest]
        elif p.is_dir():continue
        else:raise SystemExit('unexpected source type '+name)
        h.update(json.dumps(record,separators=(',',':'),ensure_ascii=True).encode()+b'\n');count+=1
    return {'algorithm':'sha256 over sorted relative path JSON arrays, file executable-bit/size/content-sha or symlink target; newline framing','files_and_symlinks':count,'sha256':h.hexdigest()}
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: verify-final-source.py SOURCE_ROOT')
    actual=canonical(sys.argv[1]);expected=json.loads((HERE/'actual-final-source-tree.json').read_text());
    if actual!=expected:raise SystemExit('full final actual source tree differs: '+json.dumps(actual))
    print('Exact full selected source tree PASS',actual['files_and_symlinks'],actual['sha256'])
