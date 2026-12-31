#!/usr/bin/env python3
"""Create an isolated WPE prefix with explicit native PIC archive replacements.

This never alters the existing validated prefix or fills any missing required
package. Only existing basename-matching archives can be replaced. The caller
must supply approved PIC builds of the same upstream library/ABI; no linker
success or runtime qualification is inferred from this staging operation.
"""
from pathlib import Path
import hashlib,json,sys,subprocess,re
R,B,D=map(lambda p:Path(p).resolve(),sys.argv[1:4])
assert B.is_relative_to(R) and D.is_relative_to(R)
if D.exists() and any(D.iterdir()):raise SystemExit('Choose a fresh empty output directory')
base=B/'system'; new=D/'system';new.mkdir(parents=True,exist_ok=True)
for src in sorted(base.rglob('*')):
 if src.is_file():
  rel=src.relative_to(base); assert 'tasn1' not in str(rel).lower()
  target=src.resolve();assert target.is_relative_to(R)
  dst=new/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.symlink_to(target)
records={}
for arg in sys.argv[4:]:
 name,raw=arg.split('=',1); src=Path(raw).resolve(); assert src.is_file() and src.is_relative_to(R) and src.name==name and name.endswith('.a') and 'tasn1' not in name.lower()
 dst=new/'lib'/name;assert dst.is_symlink() and dst.exists(),name
 old=dst.resolve(); assert old.is_relative_to(R)
 def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
 # Metadata sanity only; not a shared link or guest test.
 p=subprocess.run(['readelf','-rW',str(src)],capture_output=True,text=True,check=True); sec=''; bad=0
 for line in p.stdout.splitlines():
  if line.startswith('Relocation section '):
   m=re.search(r"'([^']+)'",line);sec=m.group(1) if m else ''
  elif sec.startswith(('.rela.text','.rela.data','.rela.rodata','.rela.init_array','.rela.fini_array')) and re.search(r'\bR_X86_64_32S?\b',line):bad+=1
 if bad: raise SystemExit(f'PIC metadata review still required: {name}, {bad} selected absolute32 relocations')
 records[name]={'old_sha256':sha(old),'new_sha256':sha(src),'source':str(src.relative_to(R)),'selected_alloc_section_abs32_relocations':bad}
 dst.unlink();dst.symlink_to(src)
(D/'pic-overlay.json').write_text(json.dumps({'scope':'explicit native archive replacements with matching source/profile, no runtime or full link claim','base':str(B.relative_to(R)),'replacements':records},indent=2,sort_keys=True)+'\n')
print('PIC replacements staged:',len(records))
