#!/usr/bin/env python3
"""Compare the actual generated ordinary WPE link objects and static-role response."""
import argparse, collections, hashlib, json, re, shlex
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('build',type=Path);p.add_argument('--media-prefix',type=Path);p.add_argument('--media-receipt',type=Path);p.add_argument('--audio-receipt',type=Path);p.add_argument('--out',type=Path)
a=p.parse_args(); build=a.build.resolve(strict=True)
def require(cond,message):
    if not cond: raise SystemExit(message)
def rel(path):
    t=Path(path); t=t if t.is_absolute() else build/t
    return str(t.resolve().relative_to(build))
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
rules=(build/'CMakeFiles/rules.ninja').read_text()
require(re.search(r'^rule CXX_SHARED_LIBRARY_LINKER__WebKit_.*?\n(?:  .*\n)*?  rspfile_content = \$in_newline \$LINK_PATH \$LINK_LIBRARIES$',rules,re.M),'Unexpected actual CMake shared-link response rule; review, do not infer graph')
# CMake's generated role Ninja graph uses literal file paths (none with spaces
# in this selected native build). Refuse syntax that this exact reader has not
# modelled rather than silently normalizing an incomplete object set.
def chunk(rule):
    matches=[]
    with (build/'build.ninja').open() as f:
        for line in f:
            if not line.startswith('build ') or f': {rule}' not in line: continue
            require('$ ' not in line and not line.endswith('$\n'),'Unexpected Ninja path escaping/continuation')
            body=line.strip().split(': ',1)[1]
            own=body.split(' | ',1)[0].split()[1:]
            variables={}
            for line in f:
                if not line.startswith('  '): break
                key,sep,value=line.strip().partition(' = ')
                if sep:variables[key]=value
            matches.append((own,variables))
    require(len(matches)==1,f'Expected one actual link stanza {rule}; got {len(matches)}')
    return matches[0]
shared_input,shared=chunk('CXX_SHARED_LIBRARY_LINKER__WebKit_')
require('LINK_LIBRARIES' in shared and 'LINK_FLAGS' in shared,'Missing actual shared link vars')
files=[]
def add(args):
    for token in args:
        if token.startswith('@') and token.endswith('.rsp'):
            rsp=build/rel(token[1:])
            require(rsp.is_file(),f'Response file absent {rsp}')
            add(shlex.split(rsp.read_text()))
        elif token.endswith('.o'):
            files.append(rel(token))
# Rule explicitly passed $in_newline and LINK_LIBRARIES in its generated response;
# WebKit subtarget responses are additional real LINK_FLAGS inputs.
add(shared_input)
add(shlex.split(shared['LINK_LIBRARIES']))
add(shlex.split(shared['LINK_FLAGS']))
role_rsp=list(build.glob('Source/WebKit/DunitStaticRoleObjects-*.rsp'))
require(len(role_rsp)==1,'Expected one actual role object response')
role=[rel(x) for x in shlex.split(role_rsp[0].read_text()) if x.endswith('.o')]
ordinary=collections.Counter(files);roles=collections.Counter(role)
require(all(v==1 for v in ordinary.values()) and all(v==1 for v in roles.values()),'Duplicate actual object input in a shared/role link')
missing=sorted(ordinary.keys()-roles.keys());extra=sorted(roles.keys()-ordinary.keys())
require(not missing and not extra,f'Actual role object mismatch: missing={missing[:25]}, extra={extra[:25]}')
result={'scope':'real configured graph only; not a compile/link/runtime claim','ordinary_object_count':len(files),'role_object_count':len(role),'role_response_sha256':sha(role_rsp[0]),'same_complete_object_set':True,'object_owner_counts':dict(collections.Counter(re.search(r'/CMakeFiles/([^/]+)\.dir/', '/'+f).group(1) for f in role)),'ninja_graph_sha256':sha(build/'build.ninja'),'media_graph_checked':False}
if a.media_prefix or a.media_receipt or a.audio_receipt:
    require(a.media_prefix and a.media_receipt and a.audio_receipt,'Need all exact media + audio evidence')
    prefix=a.media_prefix.resolve(strict=True);pc=(build/'CMakeCache.txt').read_text()
    options=dict(re.findall(r'^([A-Za-z0-9_]+):[^=]+=(.*)$',pc,re.M))
    on=['DUNIT_NATIVE_CPU_MEDIA_ROLE_CANDIDATE','DUNIT_STATIC_ROLE_AGGREGATE','DUNIT_SELECTED_COHORT_RUNTIME_CANDIDATE','DUNIT_GSTREAMER_STATIC_CPU','DUNIT_GSTREAMER_PCM_SERVICE','USE_GSTREAMER','ENABLE_VIDEO','ENABLE_WEB_AUDIO','ENABLE_MEDIA_SOURCE']
    off=['USE_GSTREAMER_FULL','USE_GSTREAMER_GL','USE_GSTREAMER_MPEGTS','USE_GSTREAMER_WEBRTC','ENABLE_GPU_PROCESS','ENABLE_WEBGL','ENABLE_WPE_PLATFORM_DRM','ENABLE_WPE_PLATFORM_WAYLAND','ENABLE_MEDIA_STREAM','ENABLE_MEDIA_RECORDER','ENABLE_WEB_RTC','ENABLE_ENCRYPTED_MEDIA','ENABLE_WEB_CODECS','ENABLE_MEDIA_SOURCE_IN_WORKERS']
    for k in on:require(options.get(k) in ('ON','1','TRUE'),f'Missing actual ON option {k}')
    for k in off:require(options.get(k) in ('OFF','0','FALSE'),f'Missing explicit OFF option {k}')
    require(Path(options.get('DUNIT_GSTREAMER_PREFIX','')).resolve()==prefix,'Actual media prefix differs')
    expected=json.loads(a.media_receipt.read_text())['shared_prefix_files']
    expected.update(json.loads(a.audio_receipt.read_text())['stage_files'])
    # Actual closure emitted by CMake from real pkg-config and selected archive.
    paths=list(build.glob('Source/WebKit/DunitMediaRoleArchives-*.txt'))
    require(len(paths)==1,'Missing actual role media archive inventory')
    selected=[]
    for item in paths[0].read_text().splitlines():
        if not item.endswith('.a'):continue
        f=Path(item).resolve(strict=True)
        try:key=str(f.relative_to(prefix/'system'))
        except ValueError:raise SystemExit(f'Media archive outside exact selected stage: {f}')
        require(key in expected and expected[key]=={'bytes':f.stat().st_size,'sha256':sha(f)},f'Media archive digest mismatch {key}')
        selected.append(str(f))
    require(len(selected)==len(set(selected)),'Duplicate selected media archive')
    required=[k for k in expected if k.startswith('lib/gstreamer-1.0/') and k.endswith('.a')]
    required += ['lib/'+f for f in ('libgstreamer-1.0.a','libgstbase-1.0.a','libgstallocators-1.0.a','libgstapp-1.0.a','libgstaudio-1.0.a','libgstvideo-1.0.a','libgsttag-1.0.a','libgstpbutils-1.0.a','libgstfft-1.0.a','libgstcodecparsers-1.0.a','libgstrtp-1.0.a','libgstriff-1.0.a','libvpx.a','libopus.a','libwing-pcm-sink.a')]
    require(set(str((prefix/'system'/k).resolve()) for k in required)<=set(selected),'Actual media closure missing selected libraries')
    for target in ('DunitStaticWebProcess','DunitStaticNetworkProcess','DunitStaticWingUI','DunitStaticWingHeadlessProbe'):
        _,v=chunk(f'CXX_EXECUTABLE_LINKER__{target}_')
        require('@'+str(role_rsp[0]) in v.get('LINK_FLAGS',''),f'{target} omits exact role object response')
        libs={str(Path(x).resolve()) for x in shlex.split(v.get('LINK_LIBRARIES','')) if x.endswith('.a') and Path(x).is_absolute()}
        require(set(selected)<=libs,f'{target} misses verified media archive(s)')
    # Verify the actual generated native compile commands include the
    # specific real WPE implementation, not just archive flags.
    required_sources={'DunitGStreamerStaticPlugins.cpp','DunitAudioEndpoint.cpp','GStreamerCommon.cpp','MediaPlayerPrivateGStreamer.cpp','GStreamerVideoFrameConverter.cpp','VideoFrameGStreamer.cpp','VideoSinkGStreamer.cpp','AppendPipeline.cpp','WebProcessMainWPE.cpp'}
    observed={}
    for c in json.loads((build/'compile_commands.json').read_text()):
        f=Path(c['file']);names={f.name}
        if f.name.startswith('UnifiedSource') and f.is_file():
            names.update(Path(x).name for x in re.findall(r'^#include "([^"]+)"',f.read_text(),re.M))
        hit=names&required_sources
        if not hit:continue
        command=c.get('command') or ' '.join(c.get('arguments',[]))
        require('target-cxx' in command and 'DUNIT_WING_PRIVATE_AUDIO_RUNTIME=1' in command,
                f'Actual media source missing native compile/explicit audio definition: {hit}')
        for name in hit:
            observed.setdefault(name,[]).append(str(f))
    require(observed.keys()==required_sources,f'Missing genuine media compile sources: {sorted(required_sources-observed.keys())}')
    result.update(media_graph_checked=True,media_archive_count=len(selected),media_role_archive_inventory_sha256=sha(paths[0]),actual_media_compile_sources=observed)
if a.out:a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps(result,indent=2,sort_keys=True))
