#!/usr/bin/env python3
"""Apply the exact final selected controlled-native WPE source profile to pristine tar."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
PIN='f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c'

def sha(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def insist(condition,message):
    if not condition: raise SystemExit(message)
def verify(root,manifest):
    for line in manifest.read_text().splitlines():
        digest,name=line.split('  ',1);p=root/name
        insist(p.is_file() and not p.is_symlink() and sha(p)==digest,'exact source mismatch: '+name)
def absent(root,names):
    for name in names: insist(not (root/name).exists() and not (root/name).is_symlink(),'unexpected source path: '+name)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('tar',type=Path);p.add_argument('out',type=Path);p.add_argument('--historical-layers',action='store_true');a=p.parse_args();tar=a.tar.resolve();root=a.out.resolve()
    insist(sha(tar)==PIN,'wrong WPE release archive');insist(not root.exists(),'refusing to overwrite an existing WPE source tree')
    root.mkdir();subprocess.run(['tar','-xJf',str(tar),'--strip-components=1','-C',str(root)],check=True)
    verify(root,HERE/'upstream-pristine-preimages.sha256');new=(HERE/'upstream-new-paths.txt').read_text().splitlines();absent(root,new)
    def apply(path): subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(path)],cwd=root,check=True)
    if a.historical_layers:
        layers=HERE/'historical-source-layers';c=json.loads((layers/'chain.json').read_text());insist(c['ordered_layer_count']==20,'wrong actual layer count')
        for entry in c['layers']:
            for k,hs in [('normalized_layer_patch','normalized_layer_sha256'),('preimages','preimages_sha256'),('postimages','postimages_sha256'),('new_removed','new_removed_sha256')]:insist(sha(layers/entry[k])==entry[hs],entry['name']+' manifest mismatch')
            verify(root,layers/entry['preimages']);spec=json.loads((layers/entry['new_removed']).read_text());absent(root,spec['new']);apply(layers/entry['normalized_layer_patch']);verify(root,layers/entry['postimages']);absent(root,spec['removed'])
    else:
        insist(sha(HERE/'upstream-controlled-native-final.patch')=='02d62f366e8accb97df1a40373a7151fcae3a3b4b76e526f1e519e0e2c0f969a','wrong exact integrated patch');apply(HERE/'upstream-controlled-native-final.patch')
    verify(root,HERE/'upstream-final-postimages.sha256')
    inventory=json.loads((HERE/'upstream-tree-comparison.json').read_text());actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() or p.is_symlink()};insist(len(actual)==inventory['actual_files_and_symlinks'],'unexpected actual source inventory')
    # The exact pristine tar + checked paths/patches establish unchanged
    # files. The original qualification also compared all upstream members.
    subprocess.run([sys.executable,str(HERE/'verify-final-source.py'),str(root)],check=True)
    print('Exact selected controlled-native WPE final source:',len(actual),'files/symlinks, 96 checked modified/new postimages')
if __name__=='__main__': main()
