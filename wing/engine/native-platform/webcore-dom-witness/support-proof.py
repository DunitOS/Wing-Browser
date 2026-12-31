#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,subprocess,sys
D=Path(sys.argv[1]).resolve();out={}
for dirname in ('support','support-public'):
    result={};root=D/dirname
    if not root.is_dir():continue
    for log in sorted(root.glob('*.log')):
        name=log.stem;obj=root/(name+'.o')
        if obj.is_file():
            info=subprocess.check_output(['readelf','-h',str(obj)],text=True)
            assert 'REL (Relocatable file)' in info and 'Advanced Micro Devices X86-64' in info
            result[name]={'status':'compiled','bytes':obj.stat().st_size,'sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),'elf_type':'ET_REL','machine':'EM_X86_64'}
        else:
            errors=[line.strip().replace(str(D.parent.parent),'<WORKSPACE>') for line in log.read_text().splitlines() if 'error:' in line]
            result[name]={'status':'compile-error','first_error':errors[0]} if errors else {'status':'not-completed'}
    out[dirname]=result
print(json.dumps({'scope':'compile-only native supporting modules, no executable linkage or runtime','target':'x86_64-unknown-dunit','probes':out},indent=2,sort_keys=True))
