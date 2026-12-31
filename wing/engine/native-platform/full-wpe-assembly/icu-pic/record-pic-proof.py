#!/usr/bin/env python3
"""Record native archive metadata only; not a shared link or guest test."""
from pathlib import Path
import hashlib, json, re, subprocess, sys
R,D=map(lambda p:Path(p).resolve(),sys.argv[1:]); L=D/'stage/system/lib'; old=R/'webkit-native-work/staged/system/lib'
def run(*args):return subprocess.check_output(args,text=True,stderr=subprocess.STDOUT)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metadata(p):
 h=run('readelf','-hW',str(p)); members=run('ar','t',str(p)).splitlines()
 assert len(members)==len(re.findall(r'Type:\s+REL \(Relocatable file\)',h))==len(re.findall(r'Machine:\s+Advanced Micro Devices X86-64',h))==len(re.findall(r'Class:\s+ELF64',h)),p
 groups={};sec=''
 for line in run('readelf','-rW',str(p)).splitlines():
  if line.startswith('Relocation section '):
   m=re.search(r"'([^']+)'",line);sec=m.group(1) if m else ''
  elif sec.startswith(('.rela.text','.rela.data','.rela.rodata','.rela.init_array','.rela.fini_array')) and re.search(r'\bR_X86_64_32S?\b',line):groups[sec]=groups.get(sec,0)+1
 return {'bytes':p.stat().st_size,'sha256':sha(p),'native_elf64_x86_64_et_rel_members':len(members),'absolute_32bit_relocations_in_selected_allocatable_section_names':sum(groups.values()),'sections':groups}
rows={}
for n in ('libicuuc.a','libicui18n.a','libicudata.a'):
 v=metadata(L/n);before=metadata(old/n);rows[n]={'pic_build':v,'prior_static_build':before};assert v['absolute_32bit_relocations_in_selected_allocatable_section_names']==0,(n,v)
 assert v['native_elf64_x86_64_et_rel_members']==before['native_elf64_x86_64_et_rel_members'],n
assert rows['libicudata.a']['pic_build']['sha256']==rows['libicudata.a']['prior_static_build']['sha256']=='0fb30f9583288c3e7bffd06e945f840fdfa3b3f41139bc6b8b2c0cac369beac9'
report={'scope':'native PIC static archive compilation and ELF relocation metadata only; no shared library linkage or guest runtime','source_sha256':'06fa63ecb521048f8082f12ad988f6b678d90cbd88aafce24cbc94902b191d99','upstream_data_sha256':'208a8392975e81a351fd9e3759f7a2c7a5659c97ef258c7a7435e2d9c31a61ce','compile_driver':'-fPIC, actual Dunit clang target. Same upstream port and feature flags, static archive target; never imports host ICU','archives':rows,'runtime_tested':False}
print(json.dumps(report,indent=2,sort_keys=True))
