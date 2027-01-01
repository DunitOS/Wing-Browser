#!/usr/bin/env python3
"""Read-only, content-checked coverage of Wing 9cd9e71's media prefix.
A union is a reconstruction plan, never the certified assembled prefix.
"""
import argparse
import hashlib
import json
from pathlib import Path
import stat

MANIFEST = "03702d38a579e28c0e2a6bc1fcebf5a8d7c7723db747f9054f7e35164d2fc0db"

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def coverage(inventory, roots):
    checked = {}
    counts = dict(exact=0, mismatch=0, absent=0)
    for name, want in sorted(inventory.items()):
        exact, mismatch = [], []
        for label, root in roots:
            p = root
            for part in Path(name).parts:
                p = p / part
                if p.is_symlink(): break
            else:
                if not p.exists() or not stat.S_ISREG(p.stat().st_mode):
                    continue
                actual = {'bytes':p.stat().st_size, 'sha256':digest(p)}
                if actual == want: exact.append(label)
                else: mismatch.append({'source':label,**actual})
                continue
            mismatch.append({'source':label, 'kind':'symlink-refused'})
        state = 'exact' if exact else 'mismatch' if mismatch else 'absent'
        counts[state] += 1
        checked[name] = {'state':state, 'expected':want, 'match_sources':exact}
        if mismatch: checked[name]['nonmatching_sources'] = mismatch
    return {'scope':'source coverage only; require full configure-media.sh gate on single final tree', 'counts':counts,'paths':checked}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('sources',nargs='+',metavar='NAME=ROOT')
    parser.add_argument('--json',type=Path)
    a = parser.parse_args()
    if digest(a.manifest) != MANIFEST: parser.error('wrong producer inventory')
    inv=json.loads(a.manifest.read_text())
    if len(inv)!=1412: parser.error('unexpected member count')
    roots = []
    for arg in a.sources:
        label, sep, path = arg.partition('=')
        root=Path(path)
        if not (sep and label and root.is_dir() and not root.is_symlink()) or any(label==old for old,_ in roots):
            parser.error('duplicate or invalid source: '+label)
        roots.append((label,root))
    out=coverage(inv,roots)
    if a.json:
        with a.json.open('x') as f: json.dump(out,f,sort_keys=True,indent=2);f.write('\n')
    print(json.dumps(out['counts'],sort_keys=True))
    return 0 if all(p['state']=='exact' for p in out['paths'].values()) else 2
if __name__=='__main__': raise SystemExit(main())
