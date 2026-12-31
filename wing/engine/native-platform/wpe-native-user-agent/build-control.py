#!/usr/bin/env python3
"""Replay the bounded native UA witness using the same actual selected WPE graph."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROOF = json.loads((HERE / 'proof.json').read_text())

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def insist(condition, message):
    if not condition:
        raise SystemExit(message)

def manifest(name):
    return [(line.split('  ', 1)[0], line.split('  ', 1)[1])
            for line in (HERE / name).read_text().splitlines()]

p = argparse.ArgumentParser(description=__doc__)
for name in ('sdk', 'source', 'build', 'prefix', 'runtime', 'out', 'dunit-os'):
    p.add_argument('--' + name, type=Path, required=True)
a = p.parse_args()
sdk, source, build, prefix, runtime, out, dunit = [
    getattr(a, k).resolve() for k in ('sdk', 'source', 'build', 'prefix', 'runtime', 'out', 'dunit_os')]
work = sdk / 'webkit-native-work'
insist(out.is_relative_to(work) and not out.exists() and not out.is_relative_to(build)
       and not out.is_relative_to(source), 'output must be a fresh isolated directory under SDK/webkit-native-work')
insist(build.is_relative_to(work) and source.is_relative_to(work), 'require actual native WPE source/build')
insist(sha(sdk / 'sysroot-strict-sdk/lib/libc.a') == PROOF['native_libc_sha256'], 'native musl archive mismatch')
insist(sha(HERE / 'native-ua-source.patch') == PROOF['source_patch_sha256'], 'source patch mismatch')
pre, post = dict((f, h) for h, f in manifest('preimages.sha256')), dict((f, h) for h, f in manifest('postimages.sha256'))
insist(set(pre) == set(post), 'bad source manifests')
actual = {f: sha(source / f) for f in pre}
insist(actual in (pre, post), 'unknown/mixed upstream source preimages')
for f,h in PROOF['exact_genuine_sources'].items():
    insist(sha(source / f) == h, f'genuine upstream source mismatch: {f}')
out.mkdir()
copy = out / 'source'
for f in pre:
    target = copy / f
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / f, target)
if actual == pre:
    subprocess.run(['patch', '--batch', '--forward', '--fuzz=0', '-p1', '-i', str(HERE/'native-ua-source.patch')], cwd=copy, check=True)
for f,h in post.items():
    insist(sha(copy/f) == h, f'exact postimage mismatch: {f}')

env = os.environ.copy()
for key in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','LIBRARY_PATH','LD_LIBRARY_PATH','CFLAGS','CXXFLAGS','CPPFLAGS','LDFLAGS'):
    env.pop(key, None)
env.update(DUNIT_WPE_PREFIX=str(prefix), DUNIT_SHARED_RUNTIME=str(runtime), DUNIT_WPE_BUILD_ROOT=str(work))
compiler = sdk/'full-wpe-assembly-work/shared-toolchain/target-cxx'
commands = json.loads((build/'compile_commands.json').read_text())

def record(suffix):
    matches = [e for e in commands if e['file'].endswith(suffix)]
    insist(len(matches) == 1, f'actual native compile command not unique: {suffix}')
    insist(Path(shlex.split(matches[0]['command'])[0]).resolve() == compiler.resolve(), 'unexpected compiler')
    return matches[0]

ua_entry = record('UnifiedSource-platform-26.cpp')
insist('UserAgentGLib.cpp' in Path(ua_entry['file']).read_text() and
       'UserAgentQuirks.cpp' in Path(ua_entry['file']).read_text(), 'actual unity source mismatch')

def compile_file(entry, original, name):
    args = shlex.split(entry['command']); cmd = []; i = 0
    while i < len(args):
        if (args[i:i+2] in [['-Xclang','-include-pch'],['-Xclang','-include']]
                and i+3 < len(args) and args[i+2]=='-Xclang' and 'cmake_pch.' in args[i+3]):
            i += 4; continue
        if args[i] == '-o':
            cmd += ['-o', str(out/(name+'.o'))]; i += 2; continue
        cmd.append(str(original) if args[i] == entry['file'] else args[i]); i += 1
    cmd += ['-MD','-MF',str(out/(name+'.d'))]
    (out/(name+'.command.txt')).write_text(shlex.join(cmd)+'\n')
    subprocess.run(cmd, cwd=entry['directory'], env=env, check=True)
    insist(str(original) in (out/(name+'.d')).read_text(), 'actual depfile lacks checked source')
    return out/(name+'.o')

mine = [compile_file(ua_entry, copy/'Source/WebCore/platform/glib/UserAgentGLib.cpp','UserAgent'),
        compile_file(ua_entry, source/'Source/WebCore/platform/glib/UserAgentQuirks.cpp','UserAgentQuirks'),
        compile_file(ua_entry, HERE/'native-ua-witness-v2.cpp','witness-v2')]
diag = compile_file(record('WebKitProtocolHandler.cpp'),copy/'Source/WebKit/UIProcess/API/glib/WebKitProtocolHandler.cpp','ProtocolHandler')
insist(sha(diag)==PROOF['native_target_compile']['WebKitProtocolHandler_sha256'], 'diagnostic object mismatch')
for obj in (mine[0], diag):
    symbols = subprocess.check_output(['nm','-uC',str(obj)],text=True)
    insist(not re.search(r'\buname\b',symbols),'unchecked native uname reference remains')
    if obj == mine[0]: insist('isValidUserAgentHeaderValue' in symbols and ' U abort' in symbols, 'genuine validator/abort must remain')

# Read objects only from the actual configured selected graph. No copying old
# role objects or mixing other graph outputs. Their exact original bytes are pinned.
resp = shlex.split((build/'Source/WebKit/DunitStaticRoleObjects-Release.rsp').read_text())
objs = [Path(x) for x in resp if '/WTF.dir/' in x or '/bmalloc.dir/' in x]
insist(len(objs)==355,'unexpected current native WTF/bmalloc owner list')
for part, name in [(75,'HTTPParsers.cpp'),(76,'RFC7230.cpp')]:
    unity = record(f'UnifiedSource-platform-{part}.cpp')
    insist(name in Path(unity['file']).read_text(), f'actual unity dependency changed: {name}')
    objs.append(build/unity['output'])
actual_object_manifest = [(sha(x),'CONTROL/'+x.name) for x in mine] + [
    (sha(x),'BUILD/'+str(x.relative_to(build))) for x in objs]
insist(actual_object_manifest == manifest('input-objects.sha256'), 'exact native input object digest/order mismatch')

# The actual selected static CMake role owns the genuine target archive group.
# Retain that group exactly. Emit no host lookup flags or fake providers.
text=(build/'build.ninja').read_text()
m=re.search(r'^build bin/Wing-dunit-static-candidate:.*\n(?:  .*\n)*',text,re.M)
insist(m is not None,'missing genuine selected role linker graph')
libs=shlex.split(re.search(r'^  LINK_LIBRARIES = (.*)',m.group(),re.M).group(1))
libs=libs[:libs.index('-Wl,--end-group')+1]
seen={}
for arg in libs:
    if arg.startswith('-'): continue
    obj=Path(arg); obj=obj if obj.is_absolute() else build/obj
    key=str(obj).replace(str(build)+'/', 'BUILD/').replace(str(prefix)+'/', 'PREFIX/')
    insist(key.startswith(('BUILD/','PREFIX/')),'undeclared target link input root')
    if key not in seen: seen[key]=sha(obj)
insist([(h,f) for f,h in seen.items()] == manifest('input-archives.sha256'),'actual archive hash/order mismatch')
exe=out/'native-ua-witness-v2'
cmd=[str(compiler),'--target=x86_64-unknown-dunit','-static','-Wl,--gc-sections','-Wl,--disable-new-dtags',
     f'-Wl,-Map={exe}.map','-o',str(exe),*map(str,mine+objs),*libs]
(out/'link-command.txt').write_text(shlex.join(cmd)+'\n')
subprocess.run(cmd,cwd=build,env=env,check=True)
insist(sha(exe)==PROOF['native_link']['sha256'],'fresh linked witness not byte-identical')
subprocess.run([sys.executable,str(dunit/'tools/check_userspace_elf.py'),str(exe)],check=True)
print(f'Actual native UA fixture exact replay PASS {sha(exe)} {exe.stat().st_size} bytes')
