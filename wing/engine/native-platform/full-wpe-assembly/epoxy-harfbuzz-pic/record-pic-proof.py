#!/usr/bin/env python3
"""Archive structure/relocation/interface inventory only, no target execution/link."""
from pathlib import Path
import collections,hashlib,json,re,subprocess,sys
R,D=map(lambda s:Path(s).resolve(),sys.argv[1:])
W=R/'webkit-native-work';F=R/'gtk-lane-work/deps/system'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def symbol_names(p):
    rows=subprocess.check_output(['nm','-P','-g','--defined-only',str(p)],text=True).splitlines()
    return {parts[0] for line in rows if len(parts:=line.split())>=2 and len(parts[1])==1}
def relocs(p):
    text=subprocess.check_output(['readelf','-rW',str(p)],text=True)
    in_alloc=False;absolute=0;by_type=collections.Counter()
    for line in text.splitlines():
        if line.startswith("Relocation section "):
            in_alloc=bool(re.search(r'\.rela\.(?:text|rodata|data|init_array)',line))
        elif in_alloc:
            bits=line.split()
            if len(bits)>=3 and bits[2].startswith('R_X86_64_'):
                by_type[bits[2]]+=1
                if bits[2] in ('R_X86_64_32','R_X86_64_32S'):absolute+=1
    return {'absolute32_allocatable_sections':absolute,'types':dict(by_type)}
def compare(name,old,new):
    member_lines=subprocess.check_output(['ar','t',str(new)],text=True).splitlines()
    info=subprocess.check_output(['readelf','-h',str(new)],text=True)
    assert info.count('REL (Relocatable file)')==len(member_lines)
    assert info.count('Advanced Micro Devices X86-64')==len(member_lines)
    a=symbol_names(old);b=symbol_names(new)
    return {'archive_bytes':new.stat().st_size,'sha256':sha(new),'old_sha256':sha(old),'native_et_rel_objects':len(member_lines),'members':member_lines,'old_relocations':relocs(old),'new_relocations':relocs(new),'old_defined_global_names':len(a),'new_defined_global_names':len(b),'added_defined_globals':sorted(b-a),'removed_defined_globals':sorted(a-b)}
outputs={}
for name,old,new in [('epoxy',W/'webkit-deps/system/lib/libepoxy.a',D/'epoxy-stage/system/lib/libepoxy.a'),('harfbuzz-icu',W/'staged/system/lib/libharfbuzz-icu.a',D/'harfbuzz-icu-stage/system/lib/libharfbuzz-icu.a'),('harfbuzz',F/'lib/libharfbuzz.a',D/'harfbuzz-stage/system/lib/libharfbuzz.a'),('harfbuzz-subset',W/'webkit-deps/system/lib/libharfbuzz-subset.a',D/'harfbuzz-subset-stage/system/lib/libharfbuzz-subset.a')]:
    if new.is_file():outputs[name]=compare(name,old,new)
print(json.dumps({'scope':'PIC native archive compilation + read-only metadata, no shared DSO link and no QEMU/runtime tests','llvm_version':'23.1.5','harfbuzz_source_sha256':sha(D/'harfbuzz-15.2.0.tar.xz'),'harfbuzz_current_header_config_sha256':sha(R/'clang-localized-runtime/libcxx/include/c++/v1/__config_site'),'archives':outputs},indent=2,sort_keys=True))
