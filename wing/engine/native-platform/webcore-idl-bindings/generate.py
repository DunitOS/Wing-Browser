#!/usr/bin/env python3
"""Replay genuine upstream WebCore IDL generation using the isolated native probe feature profile."""
from pathlib import Path
import re, subprocess, sys
WC, COHERENT, OUT = (Path(p).resolve() for p in sys.argv[1:])
OUT.mkdir(parents=True, exist_ok=True)
cmake = (WC / 'CMakeLists.txt').read_text()
# Exactly the unconditional non-Apple production lists; do not include test support.
cmake = re.sub(r'if \(USE_APPLE_INTERNAL_SDK\).*?endif \(\)', '', cmake, flags=re.S)
names = ('NON_SVG_IDL_FILES', 'SVG_IDL_FILES', 'SUPPLEMENTAL_IDL_FILES', 'IDL_FILES')
inputs = []
for m in re.finditer(r'(?m)^\s*(?:set\(|list\(APPEND )WebCore_(' + '|'.join(names) + r')\s+([^)]*)\)', cmake):
    for line in m[2].splitlines():
        line = line.split('#')[0].strip()
        if not line or line.startswith('${WebCore_') and line.endswith('}'):
            continue
        if line.startswith('${WebCore_DERIVED_SOURCES_DIR}/'):
            path = COHERENT / 'generated' / line.split('/', 1)[1]
        else:
            assert re.fullmatch(r'[A-Za-z0-9_+./-]+\.idl', line), line
            path = WC / line
        assert path.is_file(), path
        inputs.append(path)
assert len(inputs) == len(set(inputs)), 'Duplicate inputs'
(OUT / 'idl-files.txt').write_text(''.join(f'{p}\n' for p in inputs))
config = (COHERENT / 'coherent-profile' / 'cmakeconfig.h').read_text()
defines = 'LANGUAGE_JAVASCRIPT ' + ' '.join(sorted(set(re.findall(r'^#define (ENABLE_\w+) 1$', config, re.M))))
(OUT / 'features.txt').write_text(defines+'\n')
scripts=WC/'bindings/scripts'
common=['--defines',defines,'--idlFileNamesList',str(OUT/'idl-files.txt'),'--idlAttributesFile',str(scripts/'IDLAttributes.json')]
opt={'supplementalDependencyFile':'supplemental_dependency.tmp','isoSubspacesHeaderFile':'DOMIsoSubspaces.h','clientISOSubspacesHeaderFile':'DOMClientIsoSubspaces.h','constructorsHeaderFile':'DOMConstructors.h'}
for scope in ('window','workerGlobalScope','shadowRealmGlobalScope','dedicatedWorkerGlobalScope','serviceWorkerGlobalScope','sharedWorkerGlobalScope','workletGlobalScope','paintWorkletGlobalScope','audioWorkletGlobalScope'):
    opt[scope+'ConstructorsFile']=('DOMWindow' if scope=='window' else scope[0].upper()+scope[1:])+'Constructors.idl'
subprocess.run(['perl',str(scripts/'preprocess-idls.pl'),*common,*[arg for k,v in opt.items() for arg in ('--'+k,str(OUT/v))]],check=True)
# All non-supplemental production IDLs listed by upstream.
targets=[line.split()[0] for line in (OUT/'supplemental_dependency.tmp').read_text().splitlines() if line.strip()]
assert len(targets)>1000
print(f'{len(inputs)} inputs, {len(targets)} binding targets',flush=True)
subprocess.run(['perl',str(scripts/'generate-bindings.pl'),*common,'--generator','JS','--outputDir',str(OUT),'--supplementalDependencyFile',str(OUT/'supplemental_dependency.tmp'),*targets],check=True)
