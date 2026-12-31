#!/usr/bin/env python3
"""Read-only verified native archive metadata; no linking or runtime test."""
from pathlib import Path
import hashlib, json, re, subprocess, sys
R,D=map(lambda p:Path(p).resolve(),sys.argv[1:3]); L=D/'stage/system/lib'; old=R/'full-wpe-assembly-work/prefix-v2/system/lib'
expected={'libpcre2-8.a','libpcre2-posix.a','libffi-call.a'}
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
# Independently verify the existing FFI runtime call boundary: only a
# separately validated non-callable GOT linker anchor may be excluded.
f=L/'libffi-call.a';sym=subprocess.check_output(['readelf','-Ws',str(f)],text=True)
rel=subprocess.check_output(['readelf','-rW',str(f)],text=True)
anchor=[line.strip() for line in sym.splitlines() if line.split() and line.split()[-1]=='_GLOBAL_OFFSET_TABLE_']; assert anchor
assert all(line.split()[3:7]==['NOTYPE','GLOBAL','DEFAULT','UND'] for line in anchor)
anchor_rel=[line.strip() for line in rel.splitlines() if '_GLOBAL_OFFSET_TABLE_' in line]; assert all(line.split()[2] in ('R_X86_64_GOTPC32','R_X86_64_GOTPC64') for line in anchor_rel)
pic_rel_count=sum(bool(re.search(r'R_X86_64_(REX_)?GOTPCREL(X)?\s',line)) for line in rel.splitlines()); assert pic_rel_count>0
ns=subprocess.check_output(['nm','-g',str(f)],text=True)
assert not re.search(r'\b(ffi_[a-zA-Z0-9_]*(closure|tramp|raw|efi64|win64|call_go)|mmap|mprotect|memfd_create|open_temp_exec_file|dlopen)\b',ns)
undef=sorted(set(m[1] for l in ns.splitlines() if (m:=re.fullmatch(r'\s*U\s+(\S+)',l))))
callable_undef=sorted(x for x in undef if not x.startswith('ffi_') and x!='_GLOBAL_OFFSET_TABLE_'); assert callable_undef==['abort','free','malloc','memcpy','realloc']
header=(D/'stage/system/include/libffi-call/ffitarget.h').read_text(); assert '#define FFI_DUNIT_CALL_ONLY 1' in header and '#define FFI_CLOSURES 0' in header
headers={name: (D/'stage/system/include'/name).read_bytes()==(R/'full-wpe-assembly-work/prefix-v2/system/include'/name).read_bytes() for name in ('pcre2.h','pcre2posix.h','libffi-call/ffi.h','libffi-call/ffitarget.h')}
print(json.dumps({'scope':'native PIC compilation with original pinned source/features; metadata only; no full shared link or guest runtime', 'archives':archives,'ffi_call_only_audit':{'exact_callable_undefined':callable_undef,'validated_non_callable_anchor_symtab':anchor,'explicit_anchor_relocations':anchor_rel,'actual_gotpcrel_relocation_count':pic_rel_count,'ffi_closures':0,'ffi_dunit_call_only':1,'forbidden_symbols_absent':True},'prior_headers_byte_identical':headers,'qualified_runtime':False},indent=2,sort_keys=True))
