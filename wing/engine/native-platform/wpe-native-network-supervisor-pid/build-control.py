#!/usr/bin/env python3
"""Replay exact selected native Network PID source/target and bounded parser control."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PROOF=json.loads((HERE/'proof.json').read_text())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def insist(condition,message):
    if not condition: raise SystemExit(message)
def manifest(name):
    return {f:h for h,f in (line.split('  ',1) for line in (HERE/name).read_text().splitlines())}

p=argparse.ArgumentParser(description=__doc__)
for name in ('sdk','source','build','prefix','runtime','out','dunit-os'):
    p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args()
sdk,source,build,prefix,runtime,out,dunit=[getattr(a,k).resolve() for k in ('sdk','source','build','prefix','runtime','out','dunit_os')]
work=sdk/'webkit-native-work'
insist(out.is_relative_to(work) and not out.exists() and not out.is_relative_to(build) and not out.is_relative_to(source),'fresh isolated output under SDK/webkit-native-work required')
insist(source.is_relative_to(work) and build.is_relative_to(work),'actual selected native source/build required')
insist(sha(sdk/'sysroot-strict-sdk/lib/libc.a')==PROOF['native_libc_sha256'],'native libc mismatch')
insist(sha(dunit/'userspace/libdunit/src/process.rs')==PROOF['exact_os_env_producer_sha256'],'exact sealed env producer mismatch')
insist(sha(dunit/'userspace/system_apps/init/src/cohort_supervisor.rs')==PROOF['exact_os_supervisor_sha256'],'exact supervisor mismatch')
insist(sha(HERE/'native-network-supervisor-pid.patch')==PROOF['source_patch_sha256'],'source patch mismatch')
pre,post=manifest('preimages.sha256'),manifest('postimages.sha256'); new=set((HERE/'new-paths.txt').read_text().splitlines());insist(set(post)==set(pre)|new and not set(pre)&new,'bad pre/new/post manifests')
actual={f:sha(source/f) for f in post if (source/f).is_file()};insist(actual in (pre,post),'unknown/mixed upstream source preimages')
out.mkdir();copy=out/'source'
for f,h in actual.items():
    dest=copy/f;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/f,dest)
if actual==pre:
    subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(HERE/'native-network-supervisor-pid.patch')],cwd=copy,check=True)
for f,h in post.items(): insist(sha(copy/f)==h,f'actual source postimage mismatch: {f}')
base='Source/WebKit/NetworkProcess/soup/';session=base+'NetworkSessionSoup.cpp'
insist(sha(source/session)==PROOF['host_target']['unchanged_NetworkSessionSoup_preimage_sha256'],'actual unchanged NetworkSessionSoup mismatch')
shutil.copyfile(source/session,copy/session)
header=copy/base

# Actual production helper pure state control. Host test is not kernel authority.
control=HERE/'network-supervisor-identity-control.cpp'
subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(header),str(control),'-o',str(out/'host-control')],check=True)
subprocess.run([str(out/'host-control')],check=True)
env=os.environ.copy()
for key in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','LIBRARY_PATH','LD_LIBRARY_PATH','CFLAGS','CXXFLAGS','CPPFLAGS','LDFLAGS'):
    env.pop(key,None)
env.update(DUNIT_WPE_PREFIX=str(prefix),DUNIT_SHARED_RUNTIME=str(runtime),DUNIT_WPE_BUILD_ROOT=str(work))
cc=sdk/'full-wpe-assembly-work/shared-toolchain/target-cxx'
subprocess.run([str(cc),'--target=x86_64-unknown-dunit','-std=c++20','-fPIC','-Wall','-Wextra','-Werror','-I'+str(header),'-c',str(control),'-o',str(out/'native-control.o')],env=env,check=True)
subprocess.run([str(cc),'--target=x86_64-unknown-dunit','-static','-Wl,--gc-sections','-o',str(out/'native-control'),str(out/'native-control.o')],env=env,check=True)
insist(sha(out/'native-control.o')==PROOF['host_target']['native_parser_object_sha256'],'native parser object mismatch')
insist(sha(out/'native-control')==PROOF['host_target']['native_parser_elf_sha256'],'native parser ELF mismatch')
subprocess.run([sys.executable,str(dunit/'tools/check_userspace_elf.py'),str(out/'native-control')],check=True)
print('Actual exact native parser replay:',sha(out/'native-control'),flush=True)

# Actual common owner includes real NetworkProcessMain and unchanged Session.
# Retain its complete upstream unity list and genuine generated headers.
commands=json.loads((build/'compile_commands.json').read_text()); matches=[e for e in commands if e['file'].endswith('UnifiedSource-NetworkProcess-12.cpp')]
insist(len(matches)==1,'missing actual common selected NetworkProcess owner');e=matches[0];args=shlex.split(e['command']);insist(Path(args[0]).resolve()==cc.resolve() and '-DDUNIT_WING_PRIVATE_COHORT_RUNTIME=1' in args,'unexpected native selected compiler/flags')
text=Path(e['file']).read_text()
for name in ('NetworkProcessMainSoup.cpp','NetworkSessionSoup.cpp'):
    old=f'#include "NetworkProcess/soup/{name}"'; insist(text.count(old)==1,'actual generated unity list changed');text=text.replace(old,f'#include "{copy/base/name}"')
unity=out/'UnifiedSource-NetworkProcess-12.cpp';unity.write_text(text)
cmd=[];i=0
while i<len(args):
    if args[i:i+2] in [['-Xclang','-include-pch'],['-Xclang','-include']] and i+3<len(args) and args[i+2]=='-Xclang' and 'cmake_pch.' in args[i+3]:i+=4;continue
    if args[i]=='-o':cmd+=['-o',str(out/'NetworkProcess-12.o')];i+=2;continue
    cmd.append(str(unity) if args[i]==e['file'] else args[i]);i+=1
cmd+=['-MD','-MF',str(out/'NetworkProcess-12.d')]
(out/'NetworkProcess-12.command.txt').write_text(shlex.join(cmd)+'\n')
subprocess.run(cmd,cwd=e['directory'],env=env,check=True)
deps=(out/'NetworkProcess-12.d').read_text()
for name in ('DunitPrivateNetworkStartup.h','DunitPrivateNetworkSupervisorIdentity.h','NetworkProcessMainSoup.cpp','NetworkSessionSoup.cpp'):
    insist(str(copy/base/name) in deps and str(source/base/name) not in deps,'exact isolated source/header not used: '+name)
print('Actual genuine native common NetworkProcess source compile PASS (isolated path may change assertion strings):',sha(out/'NetworkProcess-12.o'))
