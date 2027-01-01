#!/usr/bin/env python3
"""Seal actual linked CPU media roles into a developer-only overlay. No build/VM."""
from __future__ import annotations
import argparse, ast, hashlib, json, os, re, shutil, stat, subprocess, sys, tempfile, tomllib
from pathlib import Path, PurePosixPath

BASE=Path(__file__).resolve().parents[2]
PROFILE=BASE/'wing-build-source-agent/selected-runtime/media-dev-profile'
OS=BASE/'work/dunit-os'; ASSET=BASE/'wing-os-dev/dev-browser-assets'
OWNER=BASE/'wing-audio-paced-owner-v1/out/owner-overlay'
BASE_COMMIT='4823dfa57f34622b99f161e6bfdd88cf4be26b46'
ROLE_PROFILE='dunit-native-static-cpu-media-candidate'
FINAL_RECEIPT='build-media-final-link.receipt.json'
ROLES={'ui':'Wing-dunit-static-media-candidate','web':'WPEWebProcess-dunit-static-media-candidate','network':'WPENetworkProcess-dunit-static-media-candidate'}
EXTRA_ROLE={'headless':'Wing-headless-pagecheck-dunit-static-media-candidate'}
PINS={'app/init':'f710e606c7b78418c57bfab2887b9a91fe82dec80855135362c23fcf132b0772','system/boot-services/native-wing-audio.conf':'4f7b7bc08b6daa1acbf324581dbd3be896f070f21d2ed30d43aac2387e1ea681','system/libexec/wing-native-pcm-service':'17b7dc56464073df1a48f3165cff220b1439eed9ac28ebb07ad662e32444d3d9'}
ASSET_MANIFEST_SHA='b3d6cb5ca3a376d3c32efb6d9ce3346e1a756462fa5f7ac80aa7e0a1dafbfc26'
BASE_ASSET_PINS={'app/init':'7bcb8f3653de6546a99b1466e661be2ee2c2cb39405810aeb1fa3ce1cb2a283a','system/libexec/wing-native-dwm':'7af254db844f0711271767f95b71dc724c48eac33f29482b0dd97576e82019da','system/libexec/netd':'87faf767c4ecb6b49b93cb81c7c954fff4fb6ac5814c92f609a494c7902d2cd3'}
FONT_PINS={'DejaVuSans.ttf':(OS/'assets/fonts/DejaVuSans.ttf','6038a160b491e121c1f12c7bccb4a9c8730296e3adc1086a059404ed84b7451c'),'DejaVuSansMono.ttf':(ASSET/'assets/fonts/DejaVuSansMono.ttf','b5babc084554ebdd142fe099d8b7c573ff161738bca913723d3e84f5c3df1c78'),'DejaVu-LICENSE.txt':(OS/'assets/fonts/DejaVu-LICENSE.txt','7a083b136e64d064794c3419751e5c7dd10d2f64c108fe5ba161eae5e5958a93')}
CA=BASE/'wing-os-dev/public-ca/ca.pem'; CA_SHA='e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12'
NET=OS/'tests/fixtures/net-http/system/boot-services/netd-ipv4.conf'; NET_SHA='1bb0bfc531078b0cb6f492bcea2e7213834db605c68013af0735ba4ef3fc3f38'
CAT_SOURCE=OS/'tools/fixtures/native_wing_cohort/dwm-ui/stage-fixtures.py'; CAT_SHA='1455a085c057463f931f9b8d563f27e94908a92a72fa8b59a6143d07e40748ef'
FLAG_ON=('DUNIT_GSTREAMER_STATIC_CPU','DUNIT_NATIVE_CPU_MEDIA_ROLE_CANDIDATE','DUNIT_STATIC_ROLE_AGGREGATE','ENABLE_DUNIT_CPU_FRAME_TRANSPORT','ENABLE_VIDEO','ENABLE_WEB_AUDIO','USE_GSTREAMER','ENABLE_MEDIA_SOURCE','ENABLE_C_LOOP')
FLAG_OFF=('ENABLE_WEBGL','ENABLE_GPU_PROCESS','ENABLE_WPE_PLATFORM_DRM','USE_LIBDRM','USE_GBM','ENABLE_JIT','ENABLE_DFG_JIT','ENABLE_FTL_JIT','ENABLE_WEBASSEMBLY','ENABLE_MEDIA_STREAM','ENABLE_WEB_RTC')
EVIDENCE={'selected_prefix_inventory_sha256':'selected-prefix.inventory.json','cmake_cache_sha256':'build/CMakeCache.txt','ninja_graph_sha256':'build/build.ninja','compile_commands_sha256':'build/compile_commands.json','role_graph_validator_sha256':'actual-media-role-graph-check.json'}


def need(ok,why):
    if not ok: raise ValueError(why)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest_ok(h):return isinstance(h,str) and re.fullmatch('[a-f0-9]{64}',h) is not None
def regular(p):return p.is_file() and not p.is_symlink() and p.resolve()==p.absolute()
def info(p):
    need(regular(p),f'not an ordinary exact file: {p}')
    return {'sha256':sha(p),'bytes':p.stat().st_size}
def verify(p,h,bytes_=None):
    need(digest_ok(h),f'bad SHA256 pin: {p}');got=info(p)
    need(got['sha256']==h and (bytes_ is None or got['bytes']==bytes_),f'byte identity mismatch: {p}')
    return got
def read_json(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def safe_rel(s):
    if not isinstance(s,str):return False
    p=PurePosixPath(s);return s==p.as_posix() and not p.is_absolute() and p.parts and all(x not in ('','.','..') for x in p.parts)
def file_tree(root):
    out={}
    for p in sorted(root.rglob('*')):
        need(not p.is_symlink(),f'redirected stage/prefix path: {p}')
        if p.is_file():out[p.relative_to(root).as_posix()]=info(p)
        else:need(p.is_dir(),f'unexpected stage path type: {p}')
    return out

def canonical_tree(root):
    # Exact canonical algorithm from immutable Wing verify-final-source.py.
    root=root.resolve(); h=hashlib.sha256();count=0
    for p in sorted(root.rglob('*'),key=lambda p:p.relative_to(root).as_posix()):
        name=p.relative_to(root).as_posix()
        if p.is_symlink(): record=['link',name,os.readlink(p)]
        elif p.is_file():record=['file',name,bool(p.stat().st_mode&0o111),p.stat().st_size,sha(p)]
        elif p.is_dir():continue
        else:raise ValueError('unexpected source type '+name)
        h.update(json.dumps(record,separators=(',',':'),ensure_ascii=True).encode()+b'\n');count+=1
    return {'algorithm':'sha256 over sorted relative path JSON arrays, file executable-bit/size/content-sha or symlink target; newline framing','files_and_symlinks':count,'sha256':h.hexdigest()}

def check_os():
    got=subprocess.check_output(['git','-C',str(OS),'rev-parse','HEAD'],text=True).strip()
    need(got==BASE_COMMIT,'packing OS must be exact historical base; latest OS requires requalification')
    need(not subprocess.check_output(['git','-C',str(OS),'status','--porcelain','--untracked-files=no'],text=True).strip(),'packing OS tracked source modified')

def base_inputs():
    check_os(); pinfile=BASE/'wing-os-dev/dev-browser-assets.sha256';verify(pinfile,ASSET_MANIFEST_SHA)
    manifest={}
    for line in pinfile.read_text().splitlines():
        h,n=line.split('  ',1);need(digest_ok(h) and safe_rel(n) and n not in manifest,'invalid base asset manifest');manifest[n]=h
    actual=file_tree(ASSET);need({n:v['sha256'] for n,v in actual.items()}==manifest,'base asset set/bytes changed')
    need(all(manifest.get(n)==h for n,h in BASE_ASSET_PINS.items()),'base DWM/netd pins differ')
    owner={n:verify(OWNER/n,h) for n,h in PINS.items()}
    need((OWNER/'system/boot-services/native-wing-audio.conf').read_bytes()==b'format=1\nservice="/system/libexec/wing-native-pcm-service"\n','audio sidecar not exact')
    owner_receipt=BASE/'wing-audio-paced-owner-v1/out/native-owner-build-receipt.json';o=read_json(owner_receipt)
    need(o.get('base_os_commit')==BASE_COMMIT and o.get('actual_native_build_exit')==0 and o.get('overlay')=={'/'+n:v for n,v in owner.items()},'native one-Web owner receipt mismatch')
    verify(CA,CA_SHA);verify(NET,NET_SHA);verify(CAT_SOURCE,CAT_SHA)
    for p,h in FONT_PINS.values():verify(p,h)
    mod=ast.parse(CAT_SOURCE.read_text());const={}
    for node in mod.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('CONF','CATA'):
            const[node.targets[0].id]=ast.literal_eval(node.value)
    conf=const['CONF'].replace('Wing Native DWM Fixture','Wing').replace('palette="/assets/dwm/palettes/default.toml"','palette="/assets/dwm/palettes/default.toml"\nsdk_theme="/assets/dwm/sdk/iris/dark.dss"')
    c=tomllib.loads(conf);cat=tomllib.loads(const['CATA'])
    need(c['launcher']['entries']==['wing'] and c['startup']['entries']==[] and c['application']['wing']['exec']=='/system/libexec/wing-native-ui','DWM launcher is not the fixed human-selected role')
    need(cat=={'format':1,'dwm':'/system/libexec/wing-native-dwm','ui':'/system/libexec/wing-native-ui','web':'/system/libexec/wing-native-web','network':'/system/libexec/wing-native-network'},'existing sealed cohort catalog changed')
    need(NET.read_bytes()==b'192.0.2.12/24\ndns=192.0.2.1\n\n','local bounded network config differs')
    return {'base_files':len(manifest),'base_asset_manifest_sha256':ASSET_MANIFEST_SHA,'owner_receipt_sha256':sha(owner_receipt),'owner':owner,'conf':conf,'catalog':const['CATA'],'launcher_index':0,'network_sha256':NET_SHA,'ca_sha256':CA_SHA,'font_sha256':{k:v[1] for k,v in FONT_PINS.items()}}

def cache_flags(cache):
    values={}
    for line in cache.read_text().splitlines():
        m=re.fullmatch(r'([^:#][^:]*):([^=]+)=(.*)',line)
        if m:values[m[1]]=m[3]
    for k in FLAG_ON:need(values.get(k)=='ON',f'media CPU flag must be ON: {k}')
    for k in FLAG_OFF:need(values.get(k)=='OFF',f'media CPU flag must be OFF: {k}')
    need(values.get('CMAKE_HOME_DIRECTORY')==str(PROFILE/'source') and values.get('CMAKE_TOOLCHAIN_FILE')==str(PROFILE/'target-media-shared.cmake'),'not the separate media source/toolchain')
    return {k:values[k] for k in (*FLAG_ON,*FLAG_OFF)}

def complete_dryrun(dry):
    # CMake's existing output-less forwarding-header custom target runs every time.
    # Permit ONLY its exact command line; any actual compile/link/regeneration fails.
    build=PROFILE/'build'; source=PROFILE/'source/Source/WebKit'
    expected=f"[1/1] cd {build/'Source/WebKit'} && /usr/bin/perl {source/'Scripts/generate-forwarding-headers.pl'} --include-path {source} --output {build/'DerivedSources/ForwardingHeaders'} --platform wpe --platform soup"
    lines=dry.splitlines()
    return lines==[f"ninja: Entering directory `{build}'",'ninja: no work to do.'] or lines==[f"ninja: Entering directory `{build}'",expected]

def exact_artifact(record,expected=None,under=None):
    need(isinstance(record,dict) and {'path','sha256','bytes'}<=record.keys(),'incomplete producer artifact receipt')
    p=Path(record['path']);need(p.is_absolute() and regular(p),'invalid producer artifact path')
    if expected is not None:need(p==expected,f'not the exact media role output: {p}')
    if under is not None:need(p.is_relative_to(under),f'producer artifact outside current media graph: {p}')
    need(type(record['bytes']) is int and record['bytes']>0,'empty producer artifact')
    verify(p,record['sha256'],record['bytes']);return p

def verify_final_roles(path,*,full=True):
    path=path.absolute();need(path==PROFILE/FINAL_RECEIPT and regular(path),'need the designated actual final media link receipt (no configure-only or old visual receipt)')
    r=read_json(path);need(r.get('media_profile')==ROLE_PROFILE and r.get('configure_only') is not True,'not final actual CPU media role profile')
    need(r.get('ninja_exit_code')==0 and r.get('build_complete') is True,'producer build not complete')
    for k,f in EVIDENCE.items():verify(PROFILE/f,r.get(k))
    # The final producer receipt must bind a real completed Ninja batch,
    # actual build log and a quiescent no-work dry run, not merely existing files.
    batch_path=exact_artifact(r['completed_batch'],under=PROFILE);batch=read_json(batch_path)
    need(batch.get('exit')==0 and batch.get('stop_reason')=='completed' and set(batch.get('targets',()))==set(ROLES.values())|set(EXTRA_ROLE.values()),'actual native Ninja batch not complete')
    log_path=exact_artifact(r['actual_build_log'],under=PROFILE);need(sha(log_path)==batch['log_sha256'] and batch['ninja_graph_sha256_before']==batch['ninja_graph_sha256']==r['ninja_graph_sha256'],'actual completed build log/graph not bound')
    dry=exact_artifact(r['actual_dryrun'],under=PROFILE).read_text();need(complete_dryrun(dry),'actual final dryrun not complete')
    cfg=cache_flags(PROFILE/'build/CMakeCache.txt');need(r.get('cpu_flags')==cfg,'final producer CPU flags differ');graph=read_json(PROFILE/'actual-media-role-graph-check.json')
    need(graph.get('media_graph_checked') is True and graph.get('same_complete_object_set') is True and graph.get('media_archive_count',0)>=35 and graph.get('ninja_graph_sha256')==r['ninja_graph_sha256'],'actual complete media graph receipt mismatch')
    src=r.get('source_canonical');need(isinstance(src,dict) and digest_ok(src.get('sha256')) and src.get('files_and_symlinks',0)>39000,'missing final canonical media source')
    if full:need(canonical_tree(PROFILE/'source')==src,'actual final media source tree differs')
    inv=read_json(PROFILE/'selected-prefix.inventory.json');need(isinstance(inv,dict) and len(inv)>=1412,'native selected prefix inventory incomplete')
    if full:need(file_tree(PROFILE/'selected-prefix')==inv,'actual native media selected-prefix differs')
    roles=r.get('roles');need(isinstance(roles,dict) and set(ROLES)<=roles.keys() and roles.keys()<=set(ROLES)|set(EXTRA_ROLE),'wrong final role set')
    out={}
    for role,name in {**ROLES,**EXTRA_ROLE}.items():
        if role not in roles:continue
        a=roles[role];need(a.get('elf_audit',{}).get('passed') is True,f'{role} actual native ELF audit not passed');exact_artifact(a['elf_audit']['receipt'],under=PROFILE)
        e=exact_artifact(a['elf'],PROFILE/'build/bin'/name)
        m=exact_artifact(a['map'],under=PROFILE/'build');need(m.suffix=='.map','missing actual role link map')
        p=exact_artifact(a['linked_command'],under=PROFILE);need(a['linked_command_sha256']==a['linked_command']['sha256'],'actual role link command hash mismatch')
        cmd=p.read_text();target={'ui':'DunitStaticWingUI','web':'DunitStaticWebProcess','network':'DunitStaticNetworkProcess','headless':'DunitStaticWingHeadlessProbe'}[role]
        # CMake's Ninja response holds the selected libraries, not the command string.
        # The independently validated exact graph binds all 35 archives to each role.
        commands=subprocess.check_output(['ninja','-C',str(PROFILE/'build'),'-t','commands',name],text=True).splitlines()
        need(len(cmd.splitlines())==1 and commands.count(cmd.rstrip('\n'))==1 and '-static' in cmd and name in cmd and str(m) in cmd and '@'+str(PROFILE/'build/Source/WebKit/DunitStaticRoleObjects-Release.rsp') in cmd and f'@CMakeFiles/{target}.rsp' in cmd,'actual role link command not the native media graph')
        if role=='web':
            needles=[b'libwing-pcm-sink.a',b'libgstmatroska.a',b'libgstvpx.a',b'libgstopus.a',b'DunitAudioEndpoint']
            found=set();overlap=b''
            with m.open('rb') as f:
                for block in iter(lambda:f.read(1024*1024),b''):
                    block=overlap+block;found.update(x for x in needles if x in block);overlap=block[-128:]
            need(set(needles)==found,'actual Web link map lacks PCM/GStreamer implementation evidence: '+str([x.decode() for x in needles if x not in found]))
        if role in ROLES:
            need(e.stat().st_mode&0o111,'role is not executable')
            subprocess.run([sys.executable,str(OS/'tools/check_userspace_elf.py'),str(e)],check=True)
            out[role]=a
    need(len({a['elf']['sha256'] for a in out.values()})==3 and len({a['map']['sha256'] for a in out.values()})==3,'actual role identities/map not distinct')
    return {'final_receipt':str(path),'final_receipt_sha256':sha(path),'media_profile':ROLE_PROFILE,'source_canonical':src,'evidence':{k:r[k] for k in EVIDENCE},'verified_prefix_files':len(inv),'cpu_flags':cfg,'roles':out}

def stage(out,receipt,copy_mode='hardlink'):
    out=out.absolute();need(not out.exists() and out.parent.is_dir(),'need unused stage directory')
    b=base_inputs(); linked=verify_final_roles(receipt)
    total=sum(x['elf']['bytes'] for x in linked['roles'].values())
    need(shutil.disk_usage(out.parent).free>=3*1024**3+16*1024**2+(total if copy_mode=='copy' else 0),'insufficient disk headroom for stage')
    tmp=Path(tempfile.mkdtemp(prefix=out.name+'.staging-',dir=out.parent));ov=tmp/'overlay'
    try:
        shutil.copytree(ASSET,ov)
        def write(n,v):p=ov/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v)
        def copy(p,n):dst=ov/n;dst.parent.mkdir(parents=True,exist_ok=True);need(not dst.exists(),f'duplicate overlay path {n}');shutil.copy2(p,dst)
        (ov/'app/init').unlink()
        for n in PINS:copy(OWNER/n,n)
        for n in ('assets/dwm/default.toml','system/share/dwm/default.toml'):write(n,b['conf'])
        write('system/boot-services/native-wing-dwm-cohort.conf',b['catalog'])
        for role,a in linked['roles'].items():
            p=Path(a['elf']['path']);target=ov/'system/libexec'/('wing-native-'+role)
            need(not target.exists(),'duplicate native role')
            if copy_mode=='hardlink':os.link(p,target)
            else:shutil.copy2(p,target)
        copy(CA,'system/boot-services/wing-trust/ca.pem');copy(NET,'system/boot-services/netd-ipv4.conf')
        for n,(p,_) in FONT_PINS.items():copy(p,'system/boot-services/wing-fonts/'+n)
        need(not (ov/'system/boot-services/native-wing-cohort.conf').exists() and not (ov/'system/services/gui-server.toml').exists(),'conflicting stock/direct launch path')
        files=file_tree(ov)
        need(all(files[n]['sha256']==h for n,h in PINS.items()),'owner stage bytes changed')
        for role,a in linked['roles'].items():need(files['system/libexec/wing-native-'+role]=={k:a['elf'][k] for k in ('sha256','bytes')},'staged role mismatch')
        (tmp/'overlay.sha256').write_text(''.join(f'{v["sha256"]}  {n}\n' for n,v in files.items()))
        save(tmp/'receipt.json',{'scope':'explicit local CPU media developer stage; no boot, playback or public-site claim','mode':'local','copy_mode':copy_mode,'owner_inputs':{k:v for k,v in b.items() if k not in ('conf','catalog')},'linked':linked,'files':files,'overlay_sha256_manifest':sha(tmp/'overlay.sha256'),'role_bytes':total,'hardlink_note':'Do not mutate/relink original role files until pack; stage revalidated before pack.'})
        tmp.rename(out)
    except BaseException:
        shutil.rmtree(tmp);raise
    return {'stage':str(out),'stage_receipt_sha256':sha(out/'receipt.json'),'roles':len(linked['roles']),'files':len(files),'role_bytes':total,'scope':'staged only, no guest'}

def verify_stage(out,*,full_roles=True):
    out=out.absolute();r=read_json(out/'receipt.json');need(r.get('mode')=='local' and r.get('linked',{}).get('media_profile')==ROLE_PROFILE,'not local media stage')
    verify(out/'overlay.sha256',r['overlay_sha256_manifest']);need(file_tree(out/'overlay')==r['files'],'staged overlay byte set changed')
    need(sha(Path(r['linked']['final_receipt']))==r['linked']['final_receipt_sha256'],'producer final link receipt changed')
    linked=verify_final_roles(Path(r['linked']['final_receipt']),full=full_roles);need(linked==r['linked'],'actual linked evidence changed')
    for n,h in PINS.items():verify(out/'overlay'/n,h)
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('check-inputs'); s=sub.add_parser('stage');s.add_argument('--out',type=Path,required=True);s.add_argument('--copy-mode',choices=('hardlink','copy'),default='hardlink');s.add_argument('--role-receipt',type=Path,default=PROFILE/FINAL_RECEIPT)
    q=sub.add_parser('verify-stage');q.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.action=='check-inputs':
        b=base_inputs();b.pop('conf');b.pop('catalog');b['scope']='actual small assets verified; no final role or guest claim';print(json.dumps(b,indent=2))
    elif a.action=='stage': print(json.dumps(stage(a.out,a.role_receipt,a.copy_mode),indent=2))
    else:
        r=verify_stage(a.out);print(json.dumps({'scope':'exact existing stage reverified; no guest','files':len(r['files']),'stage_receipt_sha256':sha(a.out/'receipt.json')},indent=2))
if __name__=='__main__':main()
