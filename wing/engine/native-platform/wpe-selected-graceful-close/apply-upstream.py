#!/usr/bin/env python3
"""Reconstruct previous exact controlled source, then the actual graceful delta."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'wpe-selected-controlled-native'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def insist(c,m):
    if not c:raise SystemExit(m)
def verify(root,m):
    for line in m.read_text().splitlines():
        digest,name=line.split('  ',1);p=root/name;insist(p.is_file() and not p.is_symlink() and sha(p)==digest,'exact source mismatch: '+name)
def apply(root,p):subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(p)],cwd=root,check=True)
def main():
    q=argparse.ArgumentParser(description=__doc__);q.add_argument('tar',type=Path);q.add_argument('out',type=Path);q.add_argument('--historical-layers',action='store_true');a=q.parse_args();root=a.out.resolve()
    insist(not root.exists(),'refusing to overwrite an existing WPE source tree')
    command=[sys.executable,str(OLD/'apply-upstream.py'),str(a.tar.resolve()),str(root)]
    if a.historical_layers:command.append('--historical-layers')
    subprocess.run(command,check=True)
    verify(root,HERE/'upstream-graceful-preimages.sha256')
    if a.historical_layers:
        layers=HERE/'historical-source-layers';c=json.loads((layers/'chain.json').read_text());insist(c['ordered_layer_count']==3,'wrong graceful layer count')
        for e in c['layers']:
            for k,h in [('normalized_layer_patch','normalized_layer_sha256'),('preimages','preimages_sha256'),('postimages','postimages_sha256')]:insist(sha(layers/e[k])==e[h],'exact graceful layer mismatch '+e['name'])
            verify(root,layers/e['preimages']);apply(root,layers/e['normalized_layer_patch']);verify(root,layers/e['postimages'])
    else:
        patch=HERE/'upstream-graceful-delta.patch';insist(sha(patch)=='7662094ce95a6ef97a5681cce8ce065c7d38dc00597a03da97a1f404700c2f6b','wrong exact integrated graceful delta');apply(root,patch)
    verify(root,HERE/'upstream-graceful-postimages.sha256')
    subprocess.run([sys.executable,str(HERE/'verify-final-source.py'),str(root)],check=True)
if __name__=='__main__':main()
