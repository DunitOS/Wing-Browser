#!/usr/bin/env python3
"""Read-only verified native archive metadata; no linking or runtime test."""
from pathlib import Path
import hashlib, json, re, subprocess, sys
R,D=map(lambda p:Path(p).resolve(),sys.argv[1:3]); L=D/'stage/system/lib'; old=R/'full-wpe-assembly-work/prefix-v2/system/lib'
expected={'libjpeg.a','libpng.a','libwebp.a','libwebpdemux.a','libwebpmux.a','libsharpyuv.a'}
archives={}
for f in sorted(L.glob('*.a')):
    if f.name not in expected: continue
    header=subprocess.check_output(['readelf','-hW',str(f)],text=True)
    members=subprocess.check_output(['ar','t',str(f)],text=True).splitlines()
    count=len(members)
    assert count>0 and len(re.findall(r'Class:\s+ELF64',header))==count
    assert len(re.findall(r'Data:\s+2\x27s complement, little endian',header))==count
    assert len(re.findall(r'Type:\s+REL \(Relocatable file\)',header))==count
    assert len(re.findall(r'Machine:\s+Advanced Micro Devices X86-64',header))==count
    def abs32(path):
        n=0; section=''
        for line in subprocess.check_output(['readelf','-rW',str(path)],text=True).splitlines():
            if line.startswith('Relocation section '):
                section=re.search(r"'([^']+)'",line)[1]
            elif section.startswith(('.rela.text','.rela.data','.rela.rodata','.rela.init_array','.rela.fini_array')) and re.search(r'\bR_X86_64_32S?\b',line): n+=1
        return n
    def defined(path):
        s=set()
        for l in subprocess.check_output(['nm','-P','-g','--defined-only',str(path)],text=True).splitlines():
            fields=l.split()
            if len(fields)>=3: s.add(fields[0])
        return s
    a=old/f.name; assert a.is_file(),a
    o=abs32(a.resolve()); n=abs32(f); assert n==0,(f,n)
    prev=defined(a.resolve()); curr=defined(f)
    b=f.read_bytes(); archives[f.name]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'member_count':count,'object_format':'ELF64 LSB ET_REL x86-64','prior_selected_absolute32_relocations':o,'pic_selected_absolute32_relocations':n,'prior_global_defined_symbols':len(prev),'pic_global_defined_symbols':len(curr),'missing_global_defined_symbols':sorted(prev-curr),'new_global_defined_symbols':sorted(curr-prev)}
assert set(archives)==expected,(set(archives),expected)
print(json.dumps({'scope':'native PIC compilation with original pinned source/features; metadata only; no full shared link or guest runtime','archives':archives,'qualified_runtime':False},indent=2,sort_keys=True))
