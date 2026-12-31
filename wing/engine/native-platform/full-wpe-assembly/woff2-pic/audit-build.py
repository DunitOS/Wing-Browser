#!/usr/bin/env python3
"""Audit the real CMake-compiled PIC objects and installed native ELF products."""
from pathlib import Path
import argparse,hashlib,json,re,shlex,struct,subprocess
p=argparse.ArgumentParser()
p.add_argument('lane',type=Path)
a=p.parse_args()
D=a.lane.resolve(); L=D/'stage/system/lib'
def digest(path):
    b=path.read_bytes()
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def relocations(obj):
    b=obj.read_bytes()
    assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(1,62),obj
    shoff=struct.unpack_from('<Q',b,40)[0]
    shsize,n=struct.unpack_from('<HH',b,58)
    assert shsize>=64
    heads=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*shsize) for i in range(n)]
    found=0
    for s in heads:
        typ=s[1]
        if typ not in (4,9): continue
        target=heads[s[7]]
        if not (target[2]&2): continue # Only allocated target sections.
        step=s[9]
        assert step in (16,24)
        for offset in range(s[4],s[4]+s[5],step):
            kind=struct.unpack_from('<Q',b,offset+8)[0]&0xffffffff
            if kind in (10,11): found+=1
    return found
builds={}
for folder,targets in (
 ('brotli-build',('brotlicommon','brotlidec','brotlienc','brotlicommon-static','brotlidec-static','brotlienc-static')),
 ('woff2-build',('woff2common','woff2dec','woff2enc')),
 ('woff2-static-build',('woff2common','woff2dec','woff2enc'))):
    B=D/folder; C=B/'compile_commands.json'
    objects=[]
    for item in json.loads(C.read_text()):
        path=Path(item['output'])
        if not any(t+'.dir' in path.parts for t in targets): continue
        # The driver itself always selects x86_64 Dunit, and CMake graph selects
        # PIC for both original static and shared targets.
        flags=shlex.split(item['command'])
        assert '-fPIC' in flags,item['file']
        assert Path(flags[0]).name in ('target-cc','target-cxx')
        obj=B/path
        r=relocations(obj)
        assert not r,f'{obj} contains {r} allocated ABS32/32S relocations'
        objects.append({'path':str(path),**digest(obj),'absolute_32_alloc_relocations':r})
    assert objects
    builds[folder]={'objects':objects,'compile_commands':digest(C)}
dsos={}
for path in sorted(L.glob('*.so.*')):
    if path.is_symlink(): continue
    metadata=subprocess.check_output(['readelf','-W','-h','-l','-d',str(path)],text=True)
    assert 'DYN (Shared object file)' in metadata
    assert 'Advanced Micro Devices X86-64' in metadata
    assert 'GNU_RELRO' in metadata and 'GNU_EH_FRAME' in metadata and 'BIND_NOW' in metadata
    assert not re.search(r'\((RPATH|RUNPATH|TEXTREL)\)|Requesting program interpreter',metadata)
    soname=re.findall(r'\(SONAME\).*?\[([^]]+)\]',metadata)
    needed=re.findall(r'\(NEEDED\).*?\[([^]]+)\]',metadata)
    assert len(soname)==1 and (L/soname[0]).resolve()==path.resolve()
    assert not any('/' in x for x in needed)
    dsos[path.name]={**digest(path),'soname':soname[0],'needed':needed}
archives={path.name:digest(path) for path in sorted(L.glob('*.a')) if not path.is_symlink()}
print('CMake PIC objects', {k:len(v['objects']) for k,v in builds.items()})
source={
 'brotli-1.2.1.tar.gz':{'url':'https://github.com/google/brotli/archive/refs/tags/v1.2.1.tar.gz','release':'https://github.com/google/brotli/releases/tag/v1.2.1','tag_commit_prefix':'db24a98'},
 'woff2-1.0.2.tar.gz':{'url':'https://github.com/google/woff2/archive/refs/tags/v1.0.2.tar.gz','release':'https://github.com/google/woff2/releases/tag/v1.0.2','tag_commit_prefix':'1bccf20'}}
for name,value in source.items(): value.update(digest(D/name))
env={'PKG_CONFIG_PATH':'','PKG_CONFIG_LIBDIR':str(L/'pkgconfig'),'PKG_CONFIG_SYSROOT_DIR':str(D/'stage')}
import os
e={**os.environ,**env}
pc={}
for name,version in [('libbrotlicommon','1.2.1'),('libbrotlidec','1.2.1'),('libbrotlienc','1.2.1'),('libwoff2common','1.0.2'),('libwoff2dec','1.0.2'),('libwoff2enc','1.0.2')]:
    actual=subprocess.check_output(['pkg-config','--modversion',name],env=e,text=True).strip()
    assert actual==version
    pc[name]={'version':actual,**digest(L/'pkgconfig'/(name+'.pc'))}
proof={'source':source,'builds':builds,'native_dsos':dsos,'native_pic_archives':archives,'pkg_config':pc,'scope':'Original upstream CMake library targets; native PIC object and ELF/link metadata only. No execution, browser page or security qualification claimed. Archive hashes are recorded from official HTTPS source downloads, not a purported independent vendor checksum.'}
(D/'proof.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
print(json.dumps(dsos,indent=2))
