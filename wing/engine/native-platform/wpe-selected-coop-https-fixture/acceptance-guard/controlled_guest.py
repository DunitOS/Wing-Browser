"""Owned offline developer-only WebKit regression; never public/native site qualification."""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
BASE=Path(__file__).resolve().parents[2]
OS=BASE/'dunit-os'
FIX=BASE/'.browser-work/scoped-replacement-fixture/wing/engine/native-platform/wpe-selected-coop-https-fixture'
H=OS/'tools/qemu_test.py'
W=BASE/'Wing-Browser/wing/engine/native-platform/wpe-selected-graceful-close/acceptance-guard'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(x,reason):
    if not x: raise ValueError(reason)
def save(p,d):
    with p.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p);mo=importlib.util.module_from_spec(spec);spec.loader.exec_module(mo);return mo
a=module('old_action_helpers',W/'wing_acceptance.py')
g=module('previous_grace_gate',W/'wing_graceful_gate.py')
PINS={H:'8cccc0fbf4e8f1a2340fc4e2c454159b689e1c33ec8e8e57c89a0ba2f54d9a07',W/'wing_acceptance.py':'c5fe2d0d6bf8032b86db86acff56fa0c7b63e757902fb1ed15fae694a1804d51',FIX/'run_peer.py':'323672f27d82cfec19d9fbde2be77104eeba982af61f6583831c3842515bb8a0',FIX/'coop_peer.py':'07ee8056c2aef8124c5db8bfb7f53367dbbcbe916f4da0315224142024936879',FIX/'fixture_pages.py':'b26a3302fdcdbf9e920ee113e4b2fffadee6a6c6ef845a282647d0cafafc257d',OS/'tools/net_https_transport.py':'83068812f707636b181b487603042da8f866bbbfb172ba063ffc5c3b051d5248'}
START='https://https.du.net.test/start';COOP='https://https.du.net.test/coop'
ROUTE='[NETD] IPv4 static bound 192.0.2.12'
NEW='[INIT] WING-DWM-COHORT: replacement actual old='
OLD='[INIT] WING-DWM-COHORT: replacement old actual wait kind=0 code=0 old='
DONE='[INIT] WING-COHORT: reaped actual roles=4; private endpoints closed (UI actual DWM reap report)'
XY=(220,357) # Known DWM viewport origin (92,126); both ordinary controls occupy the same vertical flow.
def phase(p,uri):return f'WING-ACCEPT load phase={p} uri={uri.encode().hex()} '
def title(t,uri):return f'WING-ACCEPT title value={t.encode().hex()} uri={uri.encode().hex()} '
def manifest(out):
    wait=lambda s,n=1,t=150: a.wait(s,n,t)
    key=a.key
    def snap(name):return [{'delay_ms':4000}]+a.capture(out/(name+'.ppm'))
    steps=[wait('gui_server: desktop ready'),wait(a.INIT_READY),wait(ROUTE)]+key('meta_l','spc')+key('ret')
    steps += [wait(s) for s in (a.DWM_SPAWN,a.DWM_BOOTSTRAP,a.INIT_SPAWN,a.INIT_BOOT,a.SDK_CONNECT,'[GUI-PRESENT] app=wing','WING-ACCEPT window-ready','WING-ACCEPT engine-mapped')]+snap('before')
    steps+=key('ctrl','l')+key('ctrl','a')+[{'type_text':START,'key_interval_ms':85,'submit':True}]
    steps += [wait(a.DEV_SPAWN),wait(a.COHORT_READY),wait(phase('committed',START)),wait(phase('finished',START)),wait(title('Start',START)),wait('WING-ACCEPT present serial=')]+snap('start')
    steps+=a.click(*XY)+[wait(phase('committed',COOP)),wait(phase('finished',COOP)),wait(title('COOP 1',COOP))]+snap('coop')
    steps+=a.click(*XY)+[wait(title('COOP 1 marked',COOP))]+snap('marked')
    steps+=key('f5')+[wait('WING-ACCEPT reload-request'),wait(phase('committed',COOP),2),wait(phase('finished',COOP),2),wait(title('COOP 2',COOP))]+snap('reload')
    steps+=key('meta_l','q')+[wait('WING-ACCEPT clean-close'),wait(a.INIT_REAP),wait(DONE)]+snap('closed')
    req=[ROUTE,a.INIT_READY,a.DWM_SPAWN,a.INIT_SPAWN,a.DWM_BOOTSTRAP,a.INIT_BOOT,a.SDK_CONNECT,a.DEV_SPAWN,a.COHORT_READY,NEW,OLD,g.ADMIT,g.TERMINAL,g.NET_RETURN,DONE,'[GUI-EXIT] app=wing kind=0 code=0','WING-ACCEPT sdk-draw-ok','WING-ACCEPT present serial=','WING-NET-INIT actual-session-trust attached']+[phase(p,u) for p in ('committed','finished') for u in (START,COOP)]+[title(t,COOP) for t in ('COOP 1','COOP 1 marked','COOP 2')]
    return {'description':'Owned developer TLS1.3 COOP navigation, one Web change, same Network, real screen and graceful close; not a public-site test','run':{'ready_marker':'gui_server: desktop ready','trusted_entropy':True,'actions':steps},'required':req,'forbidden':sorted(set(a.FAILURES+g.FORBIDDEN+['WING_REPLACEMENT_FIXTURE']))}
def resource_guard():
    mem=int(re.search(r'^MemAvailable:\s*(\d+) kB',Path('/proc/meminfo').read_text(),re.M)[1])*1024
    disk=shutil.disk_usage(BASE).free
    need(mem>=8*1024**3 and disk>=1536*1024**2,'insufficient actual memory/disk before 6GiB guest')
    return {'mem_available_bytes':mem,'disk_available_bytes':disk,'guest_bytes':6*1024**3,'free_guard_GiB':2}
def pin_all():
    for path,want in PINS.items():need(sha(path)==want,'incorrect pinned file '+str(path))
    original=subprocess.check_output(['git','-C',str(OS),'show','HEAD:tools/qemu_test.py'])
    need(hashlib.sha256(original).hexdigest()==sha(H),'modified harness')
def run(iso,expected,initrd,seal,out):
    need(re.fullmatch('[a-f0-9]{64}',expected) and re.fullmatch('[a-f0-9]{64}',initrd),'exact final hashes required')
    need(iso.is_file() and seal.is_file() and not iso.is_symlink() and sha(iso)==expected,'wrong final ISO')
    seal_obj=json.loads(seal.read_text())
    need(expected in seal.read_text() and initrd in seal.read_text(),'seal lacks actual boot identities')
    # Only the explicitly sealed scene; never launch a production-profile image.
    need('developer' in iso.name and 'isolated' in iso.name,'not isolated developer artifact')
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    pin_all();guard=resource_guard()
    save(out/'prelaunch.json',{'scope':'developer owned peer only','iso_sha256':expected,'initrd_sha256':initrd,'seal_sha256':sha(seal),'inputs':{str(p.relative_to(BASE)):v for p,v in PINS.items()},'resource_guard':guard,'runner_sha256':sha(Path(__file__))})
    shutil.copyfile(seal,out/'source-identity-sealed.json')
    marks=out/'markers.json';save(marks,manifest(out))
    peer_dir=out/'peer'
    env=dict(os.environ,PYTHONPATH=str(OS/'tools'),PYTHONDONTWRITEBYTECODE='1')
    peer_cmd=[sys.executable,str(FIX/'run_peer.py'),'--out',str(peer_dir),'--timeout','1200']
    peerlog=(out/'peer-process.log').open('x')
    peer=subprocess.Popen(peer_cmd,stdout=peerlog,stderr=subprocess.STDOUT,cwd=FIX,env=env)
    try:
        until=time.monotonic()+12
        while not (peer_dir/'qemu-network-args.json').exists() and time.monotonic()<until and peer.poll() is None:time.sleep(.05)
        nic=json.loads((peer_dir/'qemu-network-args.json').read_text())
        need(len(nic)==6 and nic[:3]==['-nic','none','-netdev'] and re.fullmatch(r'socket,id=dunit-test,connect=127\.0\.0\.1:[1-9][0-9]{0,4}',nic[3]) and nic[4:]==['-device','e1000,netdev=dunit-test,mac=52:54:00:12:34:56'],'unexpected NIC or nonlocal endpoint')
        firmware=BASE/'.cloud-tools/firmware';need((firmware/'bios-256k.bin').is_file(),'BIOS missing')
        cmd=[sys.executable,str(H),'--iso',str(iso),'--image-profile','minimal','--accel','tcg','--cpus','4','--mem','6G','--qmp-transport','stdio','--markers-file',str(marks),'--workdir',str(out/'harness'),'--boot-timeout','210','--timeout','1000','--post-boot-delay','0','--cmd-timeout','30','--json','--qemu-arg=-L','--qemu-arg='+str(firmware)]+['--qemu-arg='+arg for arg in nic]
        save(out/'command.json',{'qemu_harness':cmd,'peer':peer_cmd,'qemu_binary':shutil.which('qemu-system-x86_64')})
        with (out/'harness.stdout').open('x') as stdout,(out/'harness.stderr').open('x') as stderr:
            rc=subprocess.run(cmd,cwd=OS,stdout=stdout,stderr=stderr,env=env).returncode
        try: pc=peer.wait(timeout=10)
        except subprocess.TimeoutExpired:peer.send_signal(2);pc=peer.wait(timeout=8)
        save(out/'exits.json',{'stock_harness_exit':rc,'peer_exit':pc,'claim':'executions only; independently verify full serial/pixels/peer'})
    finally:
        if peer.poll() is None:peer.terminate();peer.wait(timeout=8)
        peerlog.close()
    return int(rc!=0 or pc!=0)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--manifest-only',action='store_true')
    parser.add_argument('--iso',type=Path);parser.add_argument('--sha');parser.add_argument('--initrd-sha');parser.add_argument('--seal',type=Path);parser.add_argument('--out',type=Path,required=True)
    arg=parser.parse_args();pin_all()
    if arg.manifest_only:print(json.dumps(manifest(arg.out.resolve()),indent=2));sys.exit(0)
    need(None not in (arg.iso,arg.sha,arg.initrd_sha,arg.seal),'actual sealed boot identities required');sys.exit(run(arg.iso.resolve(),arg.sha,arg.initrd_sha,arg.seal.resolve(),arg.out.resolve()))
