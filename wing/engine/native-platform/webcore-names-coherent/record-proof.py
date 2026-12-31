#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,subprocess,sys
R,D=map(lambda p:Path(p).resolve(),sys.argv[1:])
G=R/'webcore-dom-integration-work/generated'
names=('HTMLNames','MathMLNames','SVGNames','XMLNames','XMLNSNames','XLinkNames','EventNames','TagName','Namespace','NodeName','WebKitFontFamilyNames')
generated={}
for name in names:
    for ext in ('h','cpp'):
        f=f'{name}.{ext}'
        a=(G/f).read_bytes();b=(D/'generated'/f).read_bytes()
        assert a==b
        generated[f]=hashlib.sha256(a).hexdigest()
objects={}
for name in (*names,'QualifiedName','QualifiedNameCache','CommonAtomStrings','ThreadGlobalData'):
    p=D/'objects'/f'{name}.o'
    log=D/'objects'/f'{name}.log'
    if p.is_file():
        h=subprocess.check_output(['readelf','-h',str(p)],text=True)
        assert 'REL (Relocatable file)' in h and 'Advanced Micro Devices X86-64' in h
        objects[name]={'status':'compiled','bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'elf_type':'ET_REL','machine':'EM_X86_64'}
    elif log.is_file():
        err=[line.strip().replace(str(R.parent),'<WORKSPACE>') for line in log.read_text().splitlines() if 'error:' in line]
        objects[name]={'status':'compile-error','first_error':err[0]} if err else {'status':'not-completed'}
    else:objects[name]={'status':'not-started'}
print(json.dumps({'scope':'coherent AT-SPI GLib DOM profile compile-only, no native link/runtime','generated_replay_matches':len(generated),'generated_sha256':generated,'objects':objects},indent=2,sort_keys=True))
