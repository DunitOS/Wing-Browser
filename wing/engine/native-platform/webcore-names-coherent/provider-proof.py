#!/usr/bin/env python3
"""Read actual symbol definitions in compiled names objects, no linking."""
from pathlib import Path
import collections,json,subprocess,sys
R,D=map(lambda p:Path(p).resolve(),sys.argv[1:])
W=R/'webcore-dom-witness-work'
P=R/'webcore-idl-bindings-work'
names=list(sorted((D/'objects').glob('*.o')))
others=[P/'probe-glib-xslt/Document.o',*[P/f'probe-glib/{n}.o' for n in ('Node','ContainerNode','Element','HTMLDocument')],*sorted((W/'support').glob('*.o')),*sorted((W/'support-public').glob('*.o'))]
def symbols(path):
    defs=set();refs=set()
    for line in subprocess.check_output(['nm','-P','-g',str(path)],text=True).splitlines():
        bits=line.split()
        if len(bits)<2:continue
        s,k=bits[:2]
        if k=='U':refs.add(s)
        elif k not in ('w','v'):defs.add(s)
    return defs,refs
def demangle(names):
    names=sorted(names)
    if not names:return {}
    d=subprocess.check_output(['c++filt'],input='\n'.join(names)+'\n',text=True).splitlines()
    assert len(names)==len(d)
    return dict(zip(names,d))
definitions=collections.defaultdict(list)
for path in (*others,*names):
    for sym in symbols(path)[0]:definitions[sym].append(str(path.relative_to(R)))
targets={'witness':W/'dom-witness.o','ProcessWarming':W/'support/ProcessWarming.o'}
out={}
for name,path in targets.items():
    refs=symbols(path)[1]
    direct=demangle(refs)
    matched={d:definitions[s] for s,d in direct.items() if s in definitions}
    remaining=sorted(d for s,d in direct.items() if s not in definitions)
    out[name]={'direct_strong_refs':len(refs),'matched_to_actual_native_objects':matched,'not_in_current_object_set':remaining}
# Inspect the actual function-specific relocation section, rather than
# treating unrelated ProcessWarming prewarm functions as required by the
# detached document witness.
relocations=subprocess.check_output(['readelf','-rW',str(targets['ProcessWarming'])],text=True)
target_section=".rela.text._ZN7WebCore14ProcessWarming15initializeNamesEv"
active=False;refs=set()
for line in relocations.splitlines():
    if line.startswith("Relocation section "):
        active=repr(target_section) in line
    elif active:
        fields=line.split()
        if len(fields)>=5 and fields[2].startswith('R_X86_64_'):refs.add(fields[4])
assert len(refs)==10
direct=demangle(refs)
out['ProcessWarming.initializeNames.function_relocations']={'direct_strong_refs':len(refs),'matched_to_actual_native_objects':{d:definitions[sym] for sym,d in direct.items() if sym in definitions},'not_in_current_object_set':sorted(d for sym,d in direct.items() if sym not in definitions)}
print(json.dumps({'scope':'Static exact direct mangled-symbol matches among actual compiled ET_REL objects; no link, no reachability or native execution claim','compiled_names_object_count':len(names),'targets':out},indent=2,sort_keys=True))
