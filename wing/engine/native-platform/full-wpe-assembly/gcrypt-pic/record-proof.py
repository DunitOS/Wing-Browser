#!/usr/bin/env python3
"""Record existing native compile artifacts; not a shared link or guest test."""
from pathlib import Path
import hashlib, json, re, subprocess, sys
R,D=map(lambda p:Path(p).resolve(),sys.argv[1:]); W=R/'webkit-native-work'
P=W/'package-candidate'; records={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metadata(p):
    hdr=subprocess.check_output(['readelf','-h',str(p)], text=True)
    assert hdr.count('ELF64')==hdr.count('REL (Relocatable file)')==hdr.count('Advanced Micro Devices X86-64')>0,p
    rel=subprocess.check_output(['readelf','-rW',str(p)],text=True)
    section=''; count=0
    for line in rel.splitlines():
        if line.startswith('Relocation section '):
            section=re.search(r"'([^']+)'",line)[1]
        elif section.startswith(('.rela.text','.rela.data','.rela.rodata','.rela.init_array','.rela.fini_array')):
            count+=bool(re.search(r'\bR_X86_64_32S?\b',line))
    syms=set()
    for line in subprocess.check_output(['nm','-g','--defined-only','-P',str(p)],text=True).splitlines():
        v=line.split()
        if len(v)>=2 and len(v[1])==1 and not line.endswith(':'):syms.add((v[0],v[1]))
    return {'sha256':sha(p),'bytes':p.stat().st_size,'members':hdr.count('ELF64'),'machine':'EM_X86_64','type':'ET_REL','absolute_32bit_relocations_in_selected_allocatable_section_names':count}, syms
for name,old,stage,headers in [('libgpg-error',W/'gpg-error-recipe-test/system',D/'gpg-stage/system',['gpg-error.h','gpgrt.h']),('libgcrypt',W/'gcrypt-recipe-test/system',D/'gcrypt-stage/system',['gcrypt.h'])]:
    a=old/'lib'/f'{name}.a'; b=stage/'lib'/f'{name}.a'
    oldm,olds=metadata(a); newm,news=metadata(b)
    headers_same={h:sha(old/'include'/h)==sha(stage/'include'/h) for h in headers}
    oldnames=dict(olds); newnames=dict(news)
    assert set(oldnames)==set(newnames), name
    changes=[(n,oldnames[n],newnames[n]) for n in sorted(oldnames) if oldnames[n]!=newnames[n]]
    assert all(x[1:] == ('R','D') for x in changes), name
    records[name]={'prior_qualified_archive':oldm,'new_pic_archive':newm,'headers_byte_identical':headers_same,'prior_defined_symbol_names':len(oldnames),'new_defined_symbol_names':len(newnames),'same_defined_symbol_names':True,'symbol_type_changes':changes,'recipe_sha256':sha(D/'recipe'/name/'build.sh'),'target_cc_sha256':sha(D/'recipe'/name/'source/target-cc')}
    assert newm['absolute_32bit_relocations_in_selected_allocatable_section_names']==0, name
    assert all(headers_same.values()), name
feature_pattern=r'^        Enabled cipher algorithms:.*?^        Try using PPC crypto:.*?$'
old=re.search(feature_pattern,(W/'gcrypt-recipe-test.log').read_text(),flags=re.M|re.S)[0]
new=re.search(feature_pattern,(D/'gcrypt-build.log').read_text(),flags=re.M|re.S)[0]
assert old == new; assert 'Random number generator:   getentropy' in new
(D/'configure-feature-summary.txt').write_text(new+'\n')
print(json.dumps({'scope':'PIC native x86-64 static archive compile/relocation metadata only; not a shared link or runtime qualification','archives':records,'configure_feature_summary_sha256':sha(D/'configure-feature-summary.txt'),'configure_feature_summary_matches_prior_qualified_recipe':True},indent=2,sort_keys=True))
