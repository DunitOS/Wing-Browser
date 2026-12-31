#!/usr/bin/env python3
"""Assemble existing authorized native dependency outputs for a WPE build.

This stages dependency outputs, not a fully configured WPE build.
Missing required packages remain missing; no generated stub or host
library is accepted. No source download, compilation or guest execution.
"""
from pathlib import Path
import hashlib, json, os, sys
R, D = (Path(s).resolve() for s in sys.argv[1:3])
W = R / 'webkit-native-work'
roots = [W/'webkit-deps/system', R/'wpe-native-work/recipe-stage/system', R/'webkit-xslt-work/pb-stage1/system']
# Optional existing, previously qualified build output can be supplied explicitly.
if len(sys.argv)>3:
    roots.append(Path(sys.argv[3]).resolve())
for src in roots:
    assert src.is_dir() and src.is_relative_to(R), src
if D.exists() and any(D.iterdir()): raise SystemExit('Use a new empty staging directory; no existing files overwritten')
system=D/'system'; system.mkdir(parents=True,exist_ok=True)
entries={}; conflicts=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for src in roots:
    for sub in ('include','lib'):
        top=src/sub
        if not top.is_dir():continue
        for f in sorted(top.rglob('*')):
            if not f.is_file():continue
            rel=f.relative_to(src)
            if 'tasn1' in str(rel).lower():raise SystemExit('Unqualified required package present; stop before staging')
            target=f.resolve()
            assert target.is_relative_to(R),target
            dest=system/rel
            key=rel.as_posix()
            if dest.exists():
                if sha(dest)!=sha(target):conflicts.append({'path':key,'existing':entries[key],'new':str(target.relative_to(R))})
                continue
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.symlink_to(target)
            entries[key]=str(target.relative_to(R))
# Atomic fallback already qualified and not represented by a full package prefix.
f=W/'atomic/libatomic.a';assert f.is_file(); dest=system/'lib/libatomic.a';dest.symlink_to(f);entries['lib/libatomic.a']=str(f.relative_to(R))
# Real native, static archive inventory; byte hashes only, no component tests.
archives={}
for f in sorted((system/'lib').glob('*.a')):
    b=f.read_bytes();assert b.startswith((b'!<arch>\n',b'!<thin>\n')),f
    archives[f.name]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'source':entries[f'lib/{f.name}']}
required={'GLib':['libglib-2.0.a','libgio-2.0.a','libgthread-2.0.a','libgmodule-2.0.a','libgobject-2.0.a'], 'HarfBuzz':['libharfbuzz.a','libharfbuzz-icu.a'],'ICU':['libicuuc.a','libicui18n.a','libicudata.a'],'JPEG':['libjpeg.a'],'Epoxy':['libepoxy.a'],'LibGcrypt':['libgcrypt.a','libgpg-error.a'],'Soup3':['libsoup-3.0.a'],'Tasn1':['libtasn1.a'],'XkbCommon':['libxkbcommon.a'],'LibXml2':['libxml2.a'],'PNG':['libpng.a'],'SQLite3':['libsqlite3.a'],'WebP':['libwebp.a','libwebpdemux.a','libwebpmux.a'],'ZLIB':['libz.a'],'Freetype':['libfreetype.a'],'LibXslt':['libxslt.a'],'WPE':['libwpe-1.0.a']}
readiness={k:{'archives_present':[x for x in v if x in archives],'archives_missing':[x for x in v if x not in archives]} for k,v in required.items()}
report={'scope':'dependency archive and path inventory only; not full CMake configuration, linkage or runtime','source_prefixes':[str(p.relative_to(R)) for p in roots],'files':len(entries),'conflicts_kept_first':conflicts,'archives':archives,'family_readiness':readiness,'missing_required_families':[k for k,v in readiness.items() if v['archives_missing']],'actual_full_wpe_configured':False}
(D/'manifest.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'files':len(entries),'archive_count':len(archives),'missing':report['missing_required_families'],'conflicts':len(conflicts)},indent=2))
