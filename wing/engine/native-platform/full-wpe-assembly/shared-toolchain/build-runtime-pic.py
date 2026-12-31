#!/usr/bin/env python3
"""Build native LLVM shared object targets from the configured localized runtime."""
import argparse, hashlib, json, os, re, shlex, struct, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('dunit_resume', type=Path)
p.add_argument('cmake_build', type=Path)
p.add_argument('output', type=Path)
a=p.parse_args()
R=a.dunit_resume.resolve(strict=True); D=a.cmake_build.resolve(strict=True); O=a.output.resolve()
L=R/'llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin'; S=R/'sysroot-strict-sdk'
B=R/'runtime/packages/builtins/libclang_rt.builtins-x86_64.a'
old=R/'clang-localized-runtime/libcxx/include/c++/v1/__config_site'
new=D/'include/c++/v1/__config_site'
assert old.read_bytes()==new.read_bytes(), 'libc++ header ABI configuration differs'
targets={'libunwind.so.1':'unwind_shared_objects.dir','libc++abi.so.1':'cxxabi_shared_objects.dir','libc++.so.1':'cxx_shared.dir'}
objects={name:[] for name in targets}
for item in json.loads((D/'compile_commands.json').read_text()):
    out=Path(item['output'])
    for name,target in targets.items():
        if target not in out.parts: continue
        flags=shlex.split(item['command'])
        assert ('--target=x86_64-unknown-dunit' in flags or any(x=='-target' and flags[i+1]=='x86_64-unknown-dunit' for i,x in enumerate(flags[:-1]))),item['file']
        assert {f'--sysroot={S}','--no-default-config','-nostdinc','-fPIC','-march=x86-64'}<=set(flags),item['file']
        path=(D/out).resolve()
        assert path.is_relative_to(D),path
        objects[name].append(path)
assert [len(x) for x in objects.values()]==[9,18,53], {k:len(v) for k,v in objects.items()}
paths=[str(p.relative_to(D)) for group in objects.values() for p in group]
assert len(paths)==len(set(paths))
subprocess.run(['ninja','-C',str(D),'-j2',*paths],check=True)
O.mkdir(parents=True,exist_ok=True); (O/'lib').mkdir(exist_ok=True)
common=[str(L/'ld.lld'),'-m','elf_x86_64',f'--sysroot={S}','--fatal-warnings','--no-undefined','--no-allow-shlib-undefined','-z','separate-loadable-segments','-z','noexecstack','-z','relro','-z','now','--eh-frame-hdr','-shared',f'-L{S}/lib']
deps={'libunwind.so.1':[],'libc++abi.so.1':['libunwind.so.1'],'libc++.so.1':['libc++abi.so.1','libunwind.so.1']}
def receipt(path):
    data=path.read_bytes()
    return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
proof={}
for name,group in objects.items():
    for obj in group:
        h=obj.read_bytes()[:20]
        assert h[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',h,16)==(1,62),obj
    lib=O/'lib'/name
    cmd=[*common,'-soname',name,'-o',str(lib),str(S/'lib/crti.o'),*map(str,group),*(str(O/'lib'/n) for n in deps[name]),str(B),'-l:libc.so',str(S/'lib/crtn.o')]
    subprocess.run(cmd,check=True)
    metadata=subprocess.check_output(['readelf','-W','-h','-l','-d',str(lib)],text=True)
    (O/(name+'.elf.txt')).write_text(metadata)
    assert 'DYN (Shared object file)' in metadata
    assert 'GNU_RELRO' in metadata and 'GNU_EH_FRAME' in metadata and 'BIND_NOW' in metadata
    assert not re.search(r'\((?:RPATH|RUNPATH|TEXTREL)\)|Requesting program interpreter',metadata)
    needed=re.findall(r'\(NEEDED\).*?\[([^]]+)\]',metadata)
    soname=re.findall(r'\(SONAME\).*?\[([^]]+)\]',metadata)
    assert soname==[name] and needed==[*deps[name],'libc.so'],(soname,needed)
    selector=lib.with_name(name[:-2])
    if selector.is_symlink():
        assert selector.readlink()==Path(name),selector
    elif selector.exists():
        raise ValueError(f'not replacing non-symlink linker selector: {selector}')
    else: selector.symlink_to(name)
    proof[name]={**receipt(lib),'needed':needed,'objects':[{**receipt(obj),'path':str(obj.relative_to(D))} for obj in group]}
    print(name,receipt(lib),'NEEDED',needed,flush=True)
proof['config_site']=receipt(new); proof['guest_validation']='not run; local native ELF metadata only'
(O/'proof.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
