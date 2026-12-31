#!/usr/bin/env python3
"""Rebuild the exact selected DWM-owned native Rust frontend and 11-file UI stage."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
OS_PIN='821d808d5701a4f0cd996497fe7c384cfc6aa225'
RUST_PIN='rustc 1.103.0-nightly (86e1353db 2026-12-29)'

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def insist(condition,message):
    if not condition:raise SystemExit(message)
def verify(root,manifest):
    for line in manifest.read_text().splitlines():
        digest,name=line.split('  ',1);p=root/name;insist(p.is_file() and sha(p)==digest,'exact input mismatch: '+name)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('wing','dunit-os','llvm-bin','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--verified-seal',type=Path,help='previous exact qualified 2874 nonrelocatable sealed ET_REL; no unchecked substitute')
    a=p.parse_args();wing,osroot,llvm,out=[getattr(a,k).resolve() for k in ('wing','dunit_os','llvm_bin','out')]
    insist(not out.exists(),'fresh selected frontend work directory required')
    insist(subprocess.check_output(['git','-C',str(osroot),'rev-parse','HEAD'],text=True).strip()==OS_PIN,'exact approved native OS commit required')
    verify(wing,HERE/'frontend-controlled-postimages.sha256');verify(osroot,HERE/'sdk-selected-source-inputs.sha256')
    insist(sha(osroot/'userspace/x86_64-unknown-none.json')=='99016bcfce389d6ce03df774a1cd0e453604d305e60f450766a3a4b6848fa0d2','wrong native Rust target')
    script=wing/'wing/engine/native-platform/mixed-runtime/staticlib.ld';insist(sha(script)=='b4987f08820ff72c050410bedd25b6edc528148c91ebf992be36c1f85bc14bdf','wrong Rust staticlib link script')
    env=os.environ.copy();env['RUSTUP_TOOLCHAIN']='nightly-2026-12-30'
    for k in ('RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','CARGO_BUILD_TARGET','RUSTC_WRAPPER','RUSTC_WORKSPACE_WRAPPER'):env.pop(k,None)
    insist(subprocess.check_output(['rustc','--version'],env=env,text=True).strip()==RUST_PIN,'wrong qualified Rust toolchain')
    insist('LLD 23.1.5' in subprocess.check_output([str(llvm/'ld.lld'),'--version'],text=True),'wrong qualified LLVM LLD')
    out.mkdir();sdk=out/'sdk';sdk.mkdir();
    # Source only from exact already-approved OS commit; never mutate user tree.
    proc=subprocess.Popen(['git','-C',str(osroot),'archive',OS_PIN,'abi','protocols','runtime','userspace'],stdout=subprocess.PIPE)
    subprocess.run(['tar','-xf','-','-C',str(sdk)],stdin=proc.stdout,check=True);proc.stdout.close();insist(proc.wait()==0,'SDK source archive failed')
    verify(sdk,HERE/'sdk-selected-source-inputs.sha256')
    stage=sdk/'build/wing-native-frontend-candidate';stage.mkdir(parents=True)
    for rec in json.loads((HERE/'rust-frontend-source-inputs.json').read_text())['files']:
        src=wing/rec['source'];dest=stage/rec['destination'];insist(sha(src)==rec['sha256'] and src.stat().st_size==rec['bytes'],'actual Rust source input changed: '+rec['source']);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
    ui=out/'ui-input';ui.mkdir();obj=ui/'wing-sdk.o'
    if a.verified_seal:
        insist(sha(a.verified_seal)=='2874b736bc83d63e0638536cdfc014f6b8ec24845b94a2af3d64f2a378b89132','supplied Rust artifact is NOT the actual qualified seal')
        shutil.copyfile(a.verified_seal,obj)
        archive=None
    else:
        env['CARGO_TARGET_DIR']=str(out/'rust-target')
        subprocess.run(['cargo','build','-j1','--offline','--locked','--lib','--release','--target',str(sdk/'userspace/x86_64-unknown-none.json'),'-Z','build-std=core,alloc','-Z','build-std-features=compiler-builtins-mem','-Z','json-target-spec','--features','private-wing-dwm-cohort-fixture,acceptance-trace'],cwd=stage,env=env,check=True)
        archive=out/'rust-target/x86_64-unknown-none/release/libwing.a';insist(archive.is_file(),'actual Rust native staticlib absent')
        subprocess.run([str(llvm/'ld.lld'),'-r','--gc-sections','-T',str(script),'--undefined=wing_sdk_native_run_selected',str(archive),'-o',str(obj)],check=True)
        subprocess.run(['objcopy','--remove-section=.llvmbc','--remove-section=.llvmcmd','--strip-debug','--keep-global-symbol=wing_sdk_native_run_selected','--strip-unneeded',str(obj)],check=True)
    names=lambda command:sorted(line.split()[-1] for line in subprocess.check_output([str(llvm/'llvm-nm'),*command,str(obj)],text=True).splitlines() if line.strip())
    insist(names(['--defined-only','--extern-only'])==['wing_sdk_native_run_selected'],'wrong sealed Rust export')
    insist(names(['--undefined-only'])==sorted((HERE/'rust-ffi-imports.txt').read_text().splitlines()),'unexpected sealed Rust imports')
    # CMake pins all 11 exact selected files. Do not copy previous object/build cache.
    for line in (HERE/'selected-ui-final-inputs.sha256').read_text().splitlines():
        digest,name=line.split('  ',1)
        if name=='wing-sdk.o':continue
        src=wing/'wing/engine/native-platform'/name;insist(sha(src)==digest,'wrong actual selected UI source: '+name);dest=ui/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
    print('Actual native selected frontend ET_REL:',sha(obj),flush=True)
    if archive:print('Actual Rust archive fingerprint:',sha(archive),flush=True)
    insist(sha(obj)=='2874b736bc83d63e0638536cdfc014f6b8ec24845b94a2af3d64f2a378b89132','fresh relocatable differed from exact HISTORICAL seal; do not activate or relax CMake pin. See README.')
    verify(ui,HERE/'selected-ui-final-inputs.sha256');headless=out/'headless-input';headless.mkdir();src=HERE/'selected-headless-pagecheck.cpp';insist(sha(src)=='45ac8c4752577ac4fb132143dc27d0adbb1b7096b116e9d20c5f6b290130649e','wrong optional headless source');shutil.copyfile(src,headless/src.name);print('Exact 11-input selected UI stage:',ui)
if __name__=='__main__':main()
