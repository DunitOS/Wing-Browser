#!/usr/bin/env python3
"""Record completed native compile probes, including genuine compiler failures."""
from pathlib import Path
import hashlib,json,subprocess,sys
D=Path(sys.argv[1]).resolve();out={}
for dirname in ('probe','probe-glib','probe-glib-xml','probe-glib-xslt'):
    result={};root=D/dirname
    for n in ('Document','Node','Element','ContainerNode','HTMLDocument'):
        obj=root/(n+'.o');log=root/(n+'.log')
        if obj.is_file():
            info=subprocess.check_output(['readelf','-h',str(obj)],text=True)
            assert 'REL (Relocatable file)' in info and 'Advanced Micro Devices X86-64' in info
            result[n]={'status':'compiled','bytes':obj.stat().st_size,
              'sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),
              'elf_type':'ET_REL','machine':'EM_X86_64'}
        elif log.exists():
            lines=log.read_text().splitlines()
            errors=[line.strip().replace(str(D.parent.parent),'<WORKSPACE>') for line in lines if 'error:' in line]
            if errors: result[n]={'status':'compile-error','first_error':errors[0]}
            else: result[n]={'status':'not-completed'}
        else: result[n]={'status':'not-started'}
    out[dirname]=result
print(json.dumps({'scope':'compile-only isolated WebCore profile; no link or webpage runtime','target':'x86_64-unknown-dunit','probes':out},indent=2,sort_keys=True))
