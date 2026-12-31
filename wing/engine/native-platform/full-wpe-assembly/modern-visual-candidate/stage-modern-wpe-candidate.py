#!/usr/bin/env python3
"""Stage selected real native packages for a separate modern WPE candidate.
Historical manifest/overlay are untouched; this validates actual exact selected
artifact hashes and refuses host/outside-root links or conflicting files.
No claim of a WPE link or guest runtime.
"""
from pathlib import Path
import argparse, hashlib, json, os, re, shutil, subprocess, sys
if not __debug__:
    raise SystemExit('Refuse python -O: exact staging invariants require assertions')
p=argparse.ArgumentParser(); p.add_argument('resume',type=Path);p.add_argument('output',type=Path);p.add_argument('--psl',required=True,type=Path);p.add_argument('--soup',required=True,type=Path); a=p.parse_args()
R=a.resume.resolve(strict=True); D=a.output.resolve(); A=R/'assembly'; repo=R.parent/'Wing-Browser/wing/engine/native-platform/full-wpe-assembly'; SDK=R/'sdk'; S=A/'stages'; WOFF=SDK/'woff2-current-work'; assert D.is_relative_to(SDK) and not D.exists(), D
sha=lambda x: hashlib.sha256(x.read_bytes()).hexdigest()
canonical_manifest=Path(__file__).with_name('expected-selected-files.json')
assert sha(canonical_manifest)=='b4673e88e558e962cb24adf1fb4340f197cf276874bda2d89d82d2612a9be437', 'canonical expected selected file manifest differs'
canonical=json.loads(canonical_manifest.read_bytes())['files']; assert len(canonical)==1090
old=json.loads((repo/'manifest.json').read_bytes())['archives']; replaces=json.loads((repo/'pic-replacements-final.json').read_bytes())['replacements']; expected={k:v['sha256'] for k,v in old.items()}; expected.update({k:v['new_sha256'] for k,v in replaces.items()})
# Explicit distinct new candidate, approved actual current native OpenSSL output.
# Old manifest fingerprint stays immutable, and this one must match exactly.
assert expected['libcrypto.a']=='0ac9ae9ff74f5efda4c1118259f05b6b9272b84ddbd2beaa01bd766d35bb9bf3'
expected['libcrypto.a']='c9fd2ae183828cb8be1e5c8ea573603457bd6ec04daa0262ce70ac1e8e931ed9'
# Actual approved rebuilt libsoup raw debug archive, with 81 native members,
# 0 allocated abs32 relocations, normalized output exact old 279cb763... .
assert expected['libsoup-3.0.a']=='0ae7b2e6952d3d6a1d5e0e789aa9b705de3761e90fd962ed03e6e767b0601772'
expected['libsoup-3.0.a']='79e9af2a02567d9be7d11348a3cf602ec32f39c69e5d9cdbc59a6057b4eb7c2c'
backend=R/'network/libgioopenssl-candidate-nodebug.a'; expected['libgioopenssl.a']='ab27565eafdf060f67b3bf98e713d3ebaeb321420b496781878913d95c307a98'
wp=json.loads((WOFF/'proof.json').read_bytes()); assert sha(WOFF/'proof.json')=='51ad384a8542bae9ecb38ec2572a77988f633ce7d2d8b2ac0d40ef7b3167519c'; expected.update({k:v['sha256'] for k,v in wp['native_pic_archives'].items()}); expected.update({k:v['sha256'] for k,v in wp['native_dsos'].items()})
# Exact source archive identities in the historical PIC stage and separate
# current WOFF2 proof; the package root choices are explicit, not discovered.
packages=['glib-core','gobject','gio','pcre2-pic','libffi-call-pic','nghttp2-pic','sqlite-pic-clang','openssl','libatomic','libgpg-error','libgcrypt','libjpeg-turbo','libpng','libwebp','libwebpdemux','libwebpmux','expat','freetype','fontconfig','libxkbcommon','libxml2','libxslt','libepoxy','harfbuzz-pic','harfbuzz-icu-pic','icu-pic-candidate','zlib']
roots=[(n,S/n/'system') for n in packages]+[('libpsl-selected',a.psl.resolve()/'system'),('libsoup-selected',a.soup.resolve()/'system'),('woff2-current',WOFF/'stage/system')]
for n,root in roots: assert root.is_dir() and root.resolve().is_relative_to(R), (n,root)
entries={}; files={}; duplicates=[]; artifacts={}
def add(src,rel,origin,expected_sha=None):
 src=src.resolve(strict=True); assert src.is_file() and src.is_relative_to(R),src
 rel=Path(rel); assert not rel.is_absolute() and '..' not in rel.parts and 'tasn1' not in str(rel).lower(),rel
 digest=sha(src); key=rel.as_posix()
 if expected_sha is not None: assert digest==expected_sha,(src,digest,expected_sha)
 if key in entries:
  assert entries[key]['sha256']==digest,('conflicting selected native files',key,entries[key],str(src)); duplicates.append({'path':key,'identical_source':str(src.relative_to(R))});return
 if rel.parent==Path('lib') and (rel.name.endswith('.a') or re.search(r'\.so(?:\.\d+)*$',rel.name)):
  exp=expected.get(src.name) or expected.get(rel.name);assert exp and digest==exp,('selected artifact digest mismatch/unlisted',rel,src,digest,exp)
  magic=src.open('rb').read(8); assert magic.startswith(b'!<arch>\n') if rel.name.endswith('.a') else magic.startswith(b'\x7fELF'),(rel,magic)
  artifacts[key]={'sha256':digest,'bytes':src.stat().st_size,'origin':origin,'source':str(src.relative_to(R))}
 files[key]=src; entries[key]={'sha256':digest,'bytes':src.stat().st_size,'origin':origin,'source':str(src.relative_to(R))}
for name,root in roots:
 for sub in ('include','lib','share/licenses'):
  top=root/sub
  if not top.is_dir(): continue
  for src in sorted(top.rglob('*')):
   assert not (src.is_symlink() and (src.is_dir() or not src.exists())),('invalid symlink',src)
   if src.is_file(): add(src,src.relative_to(root),name)
# Built-in upstream TLS archive belongs to top-level lib, never gio/modules.
# Its source provenance is actual normalized network candidate, exact old hash.
add(backend,'lib/libgioopenssl.a','normalized-native-GIO-backend-candidate',expected['libgioopenssl.a'])
licenses=S/'glib-networking-candidate/system/share/licenses/glib-networking'
for src in sorted(licenses.glob('*')): add(src,Path('share/licenses/glib-networking')/src.name,'native-GIO-backend-license')
meta=(repo/'gio-native-integration/stage-existing-pic-backend.sh').read_text(); matches=re.findall(r'cat > "\$D/system/lib/pkgconfig/gioopenssl\.pc" <<\x27PC\x27\n(.*?)\nPC\n',meta,re.S);assert len(matches)==1; pc=(matches[0]+'\n').encode(); key='lib/pkgconfig/gioopenssl.pc';assert key not in entries;entries[key]={'sha256':hashlib.sha256(pc).hexdigest(),'bytes':len(pc),'origin':'exact existing built-in GIO integration metadata','source':'Wing-Browser executable recipe literal'}
assert entries['lib/pkgconfig/sqlite3.pc']['sha256']=='2ad5e1d13f202b4e8956b595e3c2d4f72c3adf7431a758a54a0a10705bbb7b36'
mandatory={'GLib':['libglib-2.0.a','libgobject-2.0.a','libgio-2.0.a','libgthread-2.0.a','libgmodule-2.0.a'],'HarfBuzz':['libharfbuzz.a','libharfbuzz-icu.a'],'ICU':['libicuuc.a','libicui18n.a','libicudata.a'],'JPEG':['libjpeg.a'],'Epoxy':['libepoxy.a'],'LibGcrypt':['libgcrypt.a','libgpg-error.a'],'Soup3':['libsoup-3.0.a','libpsl.a'],'XkbCommon':['libxkbcommon.a'],'LibXml2':['libxml2.a'],'PNG':['libpng.a'],'SQLite3':['libsqlite3.a'],'WebP':['libwebp.a','libwebpdemux.a'],'ZLIB':['libz.a'],'Freetype':['libfreetype.a'],'LibXslt':['libxslt.a'],'TLS':['libgioopenssl.a','libssl.a','libcrypto.a'],'Atomic':['libatomic.a'],'WOFF2':['libwoff2dec.so.1.0.2','libwoff2common.so.1.0.2','libbrotlidec.so.1.2.1','libbrotlicommon.so.1.2.1']}
for fam,libs in mandatory.items(): assert all('lib/'+x in artifacts for x in libs),(fam,libs)
observed={k:{'bytes':v['bytes'],'sha256':v['sha256']} for k,v in entries.items()}
assert set(observed)==set(canonical), ('selected file inventory differs before copying', sorted(set(canonical)-set(observed))[:5],sorted(set(observed)-set(canonical))[:5])
for key,value in canonical.items(): assert observed[key]==value, ('selected file digest differs before copying',key)
# No partial output on conflict or bad digest. All regular copies have exact
# selected source identities; copying instead of linking avoids outside-root
# aliasing through the current SDK driver path guard. Do not copy target bin.
D.mkdir(); system=D/'system';system.mkdir()
for key,src in files.items():
 dst=system/key;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);assert sha(dst)==entries[key]['sha256'];os.chmod(dst,0o644)
out=system/'lib/pkgconfig/gioopenssl.pc';out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(pc)
report={'scope':'separate current modern WPEPlatform target-only dependency stage; exact historical output matches where checked, explicit actual candidate OpenSSL crypto and raw libsoup debug archive; not configured/linked/guest tested','legacy_api':False,'tls_backend':'static built-in archive source adapter, not dynamic GIO module','tasn1':'intentionally separate qualified extension, not absent dependency claim','artifact_hashes':artifacts,'files':entries,'identical_duplicate_files':duplicates,'mandatory_families_present_except_separate_tasn1':sorted(mandatory),'old_manifest_sha256':sha(repo/'manifest.json'),'old_pic_replacements_sha256':sha(repo/'pic-replacements-final.json'),'new_current_woff2_proof_sha256':sha(WOFF/'proof.json')}
(D/'selected-native-stage.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({'files':len(entries),'artifact_entries':len(artifacts),'families':sorted(mandatory),'identical_duplicates':len(duplicates)},indent=2))
