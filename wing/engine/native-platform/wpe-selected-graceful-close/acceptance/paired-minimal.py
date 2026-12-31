#!/usr/bin/env python3
"""Prepare exact already-built native inputs or assemble a paired Minimal developer ISO (never boot)."""
from __future__ import annotations
import argparse,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path,PurePosixPath
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
HEX=re.compile(r'[0-9a-f]{64}\Z')
def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p:Path):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rel(s):
    p=PurePosixPath(s);need(s and s==str(p) and not p.is_absolute() and '\0' not in s and all(x not in ('','.','..') for x in p.parts),'unsafe relative file');return s
def pin(p,h,n=None):
    need(p.is_file() and not p.is_symlink() and HEX.fullmatch(h) and sha(p)==h and (n is None or p.stat().st_size==n),f'bad exact input {p}')
def cp(src,dst):
    need(src.is_file() and not src.is_symlink() and not dst.exists() and not dst.is_symlink(),'fresh file copy required');dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
def write_json(path,obj):
    need(path.parent.is_dir() and not path.exists() and not path.is_symlink(),'fresh receipt required')
    with path.open('x') as f:json.dump(obj,f,sort_keys=True,indent=2);f.write('\n')
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
def run(cmd,root=None):subprocess.run([str(x) for x in cmd],cwd=root,check=True)
def inventory(path):
    result={}
    for ln in path.read_text().splitlines():
        h,sep,k=ln.partition('  ');need(sep and HEX.fullmatch(h),'invalid exact manifest');k=rel(k);need(k not in result,'duplicate manifest path');result[k]=h
    return result

def baseline():
    rec=json.loads((HERE/'baseline.json').read_text());need(rec.get('schema')=='dunit-wing-paired-minimal-input-baseline-v2-grace-only','wrong baseline')
    for n,h in inventory(HERE/'SHA256SUMS').items():pin(HERE/n,h)
    need(sha(HERE/'positive-overlay-original.sha256')==rec['reference']['original_overlay_manifest_sha256'],'original verified base manifest changed')
    need(sha(HERE/'dwm-base-reduced.sha256')==rec['reference']['reduced_base_manifest_sha256'],'reduced base manifest changed')
    original=inventory(HERE/'positive-overlay-original.sha256');reduced=inventory(HERE/'dwm-base-reduced.sha256');excluded=rec['reference']['excluded_actual_test_roles'];need(len(original)==111 and len(reduced)==108 and len(excluded)==3 and original==reduced|excluded and not(set(reduced)&set(excluded)),'incorrect exact reduced base inventory')
    observed={}
    for f in (HERE/'dwm-base-reduced').rglob('*'):
        need(not f.is_symlink(),'no symlink in reduced base')
        if f.is_file():observed[f.relative_to(HERE/'dwm-base-reduced').as_posix()]=sha(f)
    need(observed==reduced,'reduced base content mismatch')
    # Genuine newly qualified init, not a synthetic base substitution. The old paired reference provides only the six measured Minimal extras.
    previous=HERE/'lineage/previous-baseline.json'; pin(previous,rec['previous_baseline_sha256']); pin(HERE/'lineage/previous-SHA256SUMS',rec['previous_baseline_integrity_manifest_sha256']); old=json.loads(previous.read_text()); need(old['reference']==rec['previous_paired_minimal_reference'] and old['minimal_archive_extras']==rec['minimal_archive_extras'] and old['native_build_inputs']==rec['native_build_inputs'] and old['limine_source_inputs']==rec['limine_source_inputs'],'previous exact paired reference lineage changed')
    pin(HERE/'lineage/previous-positive-overlay.sha256',old['reference']['original_overlay_manifest_sha256']); pin(HERE/'lineage/previous-dwm-base-reduced.sha256',old['reference']['reduced_base_manifest_sha256']); oldreduced=inventory(HERE/'lineage/previous-dwm-base-reduced.sha256'); oldfull=inventory(HERE/'lineage/previous-positive-overlay.sha256'); need(set(oldreduced)==set(reduced) and set(oldfull)==set(original) and {k for k in reduced if oldreduced[k]!=reduced[k]}=={'app/init'} and {k for k in original if oldfull[k]!=original[k]}=={'app/init',*excluded},'non-engine base changed outside exact grace init')
    p=HERE/'lineage/proof-graceful-x86_64.json'; pin(p,rec['reference']['actual_guest_proof_sha256']); proof=json.loads(p.read_text()); cases=proof['guest']['cases']; positive=cases['positive']; need(set(cases)=={'positive','nonzero-network','legacy-retire'} and all(c['official_harness_exit']==0 and c['independent_verifier_exit']==0 and c['missing_markers']==0 and c['forbidden_hits']==0 and c['kernel_sha256']==rec['reference']['kernel_sha256'] and {k.lstrip('/'):h for k,h in c['unchanged_minimal_extras'].items()}=={k:v['sha256'] for k,v in rec['minimal_archive_extras'].items()} for c in cases.values()),'native grace OS-only proof missing or not exact')
    need(positive['overlay_manifest_sha256']==rec['reference']['original_overlay_manifest_sha256'] and positive['iso_sha256']==rec['reference']['iso_sha256'] and positive['root_archive_sha256']==rec['reference']['root_archive_sha256'] and positive['durable_qemu_receipt_bundle_sha256']==rec['reference']['actual_guest_durable_receipt_sha256'],'wrong actual grace fixture receipt'); init=rec['reference']['base_init']; need(init=={'path':'app/init',**positive['role_and_service_input_sha256']['/app/init']} and rec['exact_reduced_base_delta_from_previous']=={'app/init':{'old_sha256':oldreduced['app/init'],'new_sha256':reduced['app/init']}} and reduced['app/init']==init['sha256'] and reduced['system/libexec/wing-native-dwm']==rec['reference']['base_dwm_sha256'],'wrong actual grace base owner'); pin(HERE/'dwm-base-reduced/app/init',init['sha256'],init['bytes'])
    return rec

def source(root,rec):
    # A disposable clone, not a worktree with tracked edits or arbitrary user data.
    s=rec['source_requirements'];need(root.is_dir() and (root/'.git').is_dir(),'dedicated real Git clone required')
    need(git(root,'rev-parse','HEAD')==s['os_commit'] and git(root,'rev-parse','HEAD^{tree}')==s['os_tree'],'baseline OS source changed; requalify exact inputs first')
    need(not git(root,'status','--porcelain','--untracked-files=no'),'clean tracked source required')
    for n,h in s['os_source_file_sha256'].items():pin(root/n,h)
    for n,key in (('userspace/system_apps/gui_server','dwm_gitlink'),('toolchains/dunit-musl','musl_gitlink'),('toolchains/dunit-tcc','tcc_gitlink')):
        line=git(root,'ls-tree','HEAD',n).split();need(len(line)>=3 and line[0]=='160000' and line[2]==s[key],f'changed gitlink {n}')

def native(root,rec):
    for n,s in rec['native_build_inputs'].items():pin(root/'build'/n,s['sha256'],s['bytes'])
    for n,s in rec['limine_source_inputs'].items():pin(root/'limine'/n,s['sha256'],s['bytes'])
    need((root/'limine/limine').is_file() and not (root/'limine/limine').is_symlink() and os.access(root/'limine/limine',os.X_OK),'actual host Limine built helper missing')
    with tempfile.TemporaryDirectory(prefix='paired-minimal-check-',dir=root) as tmp:
        tmp=Path(tmp)
        for n in ('dsh','dufetch','calc','fsck_dunit'):
            run(['strip','--strip-all','-o',tmp/n,root/'build/userspace'/n]);s=rec['minimal_archive_extras']['app/'+n];pin(tmp/n,s['sha256'],s['bytes'])
        p=rec['minimal_archive_extras']['assets/exec-path'];pin(root/'assets/exec-path',p['sha256'],p['bytes'])
        actual=(json.dumps(json.loads((root/'images/minimal/profile.json').read_text()),sort_keys=True)+'\n').encode();s=rec['minimal_archive_extras']['system/share/dunit-image.json'];need(len(actual)==s['bytes'] and hashlib.sha256(actual).hexdigest()==s['sha256'],'Minimal metadata bytes changed')

def prepare(root,rec,out):
    need(not (root/'build').exists() and not (root/'limine').exists(),'fresh disposable source clone without pre-existing build/limine required')
    for n,s in rec['native_build_inputs'].items():
        p=HERE/'native-build-inputs'/n;pin(p,s['sha256'],s['bytes']);cp(p,root/'build'/n)
    for n,s in rec['limine_source_inputs'].items():
        p=HERE/'limine-source'/n;pin(p,s['sha256'],s['bytes']);cp(p,root/'limine'/n)
    run(['cc','-O2','-o',root/'limine/limine',root/'limine/limine.c']);native(root,rec)
    run([sys.executable,root/'tools/check_userspace_elf.py',*[root/'build/userspace'/n for n in ('dsh','dufetch','calc','fsck_dunit')]],root)
    write_json(out,{'schema':'dunit-wing-paired-minimal-prepared-v1','status':'actual source/native inputs and local toolchain strip exact, no final role or guest','baseline_sha256':sha(HERE/'baseline.json'),'os_commit':rec['source_requirements']['os_commit'],'native_build_inputs':rec['native_build_inputs'],'limine_source_inputs':rec['limine_source_inputs'],'local_limine_host_tool_sha256':sha(root/'limine/limine'),'minimal_archive_extras':rec['minimal_archive_extras']})
    print('PREPARED exact raw kernel/four apps and actual local Limine; host strip matches all four accepted archive programs. No guest.')

def assemble(root,rec,prep,stage,out):
    native(root,rec)
    pr=json.loads(prep.read_text());need(pr.get('schema')=='dunit-wing-paired-minimal-prepared-v1' and pr.get('baseline_sha256')==sha(HERE/'baseline.json') and pr.get('os_commit')==rec['source_requirements']['os_commit'] and pr.get('local_limine_host_tool_sha256')==sha(root/'limine/limine'),'exact prepared receipt required')
    need(not out.exists() and not out.is_symlink(),'fresh output directory required')
    for n in ('initrd.img','installer-esp.img','installer-bios.bin','iso','installed-limine.conf'):
        f=root/'build'/n;need(not f.exists() and not f.is_symlink(),'fresh prepared build requires no previous ISO/payload')
    identity=stage/'identity-staged.json';manifest=stage/'overlay.sha256';overlay=stage/'overlay'; r=json.loads(identity.read_text())
    need(r.get('status')=='staged only, not ISO or guest acceptance' and r.get('schema')=='dunit-wing-native-visual-image-v1' and r.get('os_commit')==rec['source_requirements']['os_commit'] and r.get('dwm_commit')==rec['source_requirements']['dwm_gitlink'],'actual final native role stage receipt required')
    need(r.get('trace_build')=={'c_define':'WING_ACCEPTANCE_TRACE=1','rust_feature':'acceptance-trace'} and r.get('overlay_sha_manifest_sha256')==sha(manifest) and HEX.fullmatch(r.get('final_role_build_receipt_sha256','')),'non-final or changed stage')
    expected=inventory(manifest);actual={}
    for p in overlay.rglob('*'):
        need(not p.is_symlink(),'symlink in actual stage')
        if p.is_file():actual[p.relative_to(overlay).as_posix()]=sha(p)
    need(actual==expected,'staged overlay changed')
    base=inventory(HERE/'dwm-base-reduced.sha256'); need(all(actual.get(n)==h for n,h in base.items() if n not in ('assets/dwm/default.toml','system/share/dwm/default.toml')),'actual stage protected grace base changed'); init=rec['reference']['base_init']; need(r['roles']['init']=={'path':'/app/init','sha256':init['sha256'],'bytes':init['bytes']} and r['roles']['dwm']['sha256']==rec['reference']['base_dwm_sha256'] and r['roles']['dwm']['path']=='/system/libexec/wing-native-dwm','actual qualified grace PID1/DWM stage identity mismatch')
    for key in ('ui','web','network'):
        s=r['roles'][key]; n=s['path'].lstrip('/');need(n=='system/libexec/wing-native-'+key and s['sha256'] not in rec['rejected_fixture_sha256'] and actual.get(n)==s['sha256'],'fixture or missing final browser role');pin(overlay/n,s['sha256'],s['bytes'])
    for n in ('system/services/gui-server.toml','system/boot-services/native-wing-cohort.conf','system/libexec/wing-bootstrap-wrong-sender'):
        need(n not in actual,'stock/old/test cohort unexpectedly active')
    need(r['limine_config_sha256']==sha(root/'limine_dwm.conf'),'changed canonical boot config')
    # Official installer ESP regeneration, not retained stock ESP. Target is a fresh regular build file, never /dev or existing media.
    esp=root/'build/installer-esp.img';need(not esp.resolve().is_relative_to('/dev'),'device target forbidden')
    run([sys.executable,root/'tools/install_disk.py',esp,'--esp-image-only','--no-build','--config','limine_dwm.conf','--profile','minimal','--initrd-overlay',overlay,'--yes-i-know-this-erases-the-disk'],root)
    # Verify actual live archive full inventory before copying to ISO tree.
    spec=importlib.util.spec_from_file_location('paired_sealer',HERE/'runbook/seal-native-visual-image.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);archive=root/'build/initrd.img'; records=m.archive(archive)
    extra=rec['minimal_archive_extras']; need(set(records)==set(actual)|set(extra) and not(set(actual)&set(extra)),'actual archive not exact reduced Minimal composition')
    need(all(records[n]==s for n,s in extra.items()) and all(records[n]=={'sha256':h,'bytes':(overlay/n).stat().st_size} for n,h in actual.items()),'actual archive/overlay/native base exact identity mismatch')
    tree=root/'build/iso';(tree/'boot/limine').mkdir(parents=True);(tree/'EFI/BOOT').mkdir(parents=True)
    for n in ('kernel.elf','installer-esp.img','installer-bios.bin'):
        cp(root/'build'/n,tree/'boot'/n)
    cp(archive,tree/'boot/root-archive.bin')
    # Exact current Makefile's Minimal boot tree and boot config rewrite.
    cfg=(root/'limine_dwm.conf').read_text();cfg=re.sub(r'^([ \t]*module_path:.*)boot\(\):/boot/initrd\.img$',r'\1boot():/boot/root-archive.bin',cfg,flags=re.M);(tree/'boot/limine/limine.conf').write_text(cfg)
    for n in ('limine-bios.sys','limine-bios-cd.bin','limine-uefi-cd.bin'):cp(root/'limine'/n,tree/'boot/limine'/n)
    cp(root/'limine/BOOTX64.EFI',tree/'EFI/BOOT/BOOTX64.EFI')
    out.mkdir(parents=True);iso=out/'wing-native-visual-dev.iso'; run(['xorriso','-as','mkisofs','-b','boot/limine/limine-bios-cd.bin','-no-emul-boot','-boot-load-size','4','-boot-info-table','--efi-boot','boot/limine/limine-uefi-cd.bin','-efi-boot-part','--efi-boot-image','--protective-msdos-label',tree,'-o',iso],root)
    run([root/'limine/limine','bios-install',iso],root)
    write_json(out/'assembly.json',{'schema':'dunit-wing-paired-minimal-assembled-v1','status':'actual newly paired installer ISO assembled; independent seal/plan/guest acceptance still required','os_commit':r['os_commit'],'wing_commit':r['wing_commit'],'baseline_sha256':sha(HERE/'baseline.json'),'prepared_sha256':sha(prep),'staged_identity_sha256':sha(identity),'overlay_manifest_sha256':sha(manifest),'iso_sha256':sha(iso),'iso_bytes':iso.stat().st_size,'kernel_sha256':sha(root/'build/kernel.elf'),'root_archive_sha256':sha(archive),'root_archive_bytes':archive.stat().st_size,'root_archive_entries':len(records),'installer_esp_sha256':sha(esp),'installer_esp_bytes':esp.stat().st_size,'installer_bios_sha256':sha(root/'build/installer-bios.bin'),'minimal_archive_extras':extra})
    print('ASSEMBLED actual paired native developer ISO. Independent sealer and final prelaunch plan still required. No guest/public result.')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--os-root',type=Path,required=True);sub=ap.add_subparsers(dest='mode',required=True)
    p=sub.add_parser('prepare');p.add_argument('--receipt',type=Path,required=True)
    p=sub.add_parser('assemble');p.add_argument('--prepared',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();root=a.os_root.resolve();rec=baseline();source(root,rec)
    if a.mode=='prepare':prepare(root,rec,a.receipt.resolve())
    else:assemble(root,rec,a.prepared.resolve(),a.stage.resolve(),a.out.resolve())
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,subprocess.CalledProcessError) as e:print('FAIL CLOSED:',e,file=sys.stderr);raise SystemExit(1)
