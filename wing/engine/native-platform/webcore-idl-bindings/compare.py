#!/usr/bin/env python3
"""Compare two independent generation outputs; only output path relocation is expected."""
from pathlib import Path
import hashlib, json, sys
first, second = [Path(p).resolve() for p in sys.argv[1:]]
a={p.name for p in first.iterdir()}
b={p.name for p in second.iterdir()}
assert a == b, (sorted(a-b), sorted(b-a))
byte_identical=0
relocated=[]
for name in sorted(a):
    s=(first/name).read_bytes()
    t=(second/name).read_bytes()
    if s == t:
        byte_identical += 1
        continue
    assert name == 'supplemental_dependency.tmp'
    assert s.replace(str(first).encode(),b'<OUTPUT>') == t.replace(str(second).encode(),b'<OUTPUT>')
    relocated.append(name)
assert len(a)==byte_identical+len(relocated)
files={p:hashlib.sha256((first/p).read_bytes()).hexdigest() for p in ('JSDOMWindow.h','JSNode.h','JSCustomElementRegistry.h','JSNode.cpp','JSDOMWindow.cpp','JSCustomElementRegistry.cpp')}
print(json.dumps({'inventory': len(a), 'byte_identical':byte_identical,'relocated':relocated,'sha256':files,'idl_inputs':len((first/'idl-files.txt').read_text().splitlines()),'supplemental_targets':len((first/'supplemental_dependency.tmp').read_text().splitlines()),'generated_headers':sum(p.startswith('JS') and p.endswith('.h') for p in a),'generated_cpp':sum(p.startswith('JS') and p.endswith('.cpp') for p in a)},indent=2,sort_keys=True))
