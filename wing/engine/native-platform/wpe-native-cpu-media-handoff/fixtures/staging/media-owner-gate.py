#!/usr/bin/env python3
"""Separate additive media-only owner gate. Preserve the historical guard unmodified."""
from __future__ import annotations
import argparse, copy, json, re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT.parent
sys.path.insert(0,str(ROOT/'harness/tools'))
import wing_media_gate as media

GUARD=BASE/'work/Wing-Browser/wing/engine/native-platform/wpe-selected-graceful-close/acceptance-guard'
AUDIO_START='[INIT] WING-AUDIO: actual fixed service and Web children own distinct local peers; no audio grant to other roles'
AUDIO_PREFIX='[INIT] WING-COHORT: reaped role=Audio '
AUDIO_REAP=AUDIO_PREFIX+'kind=0 code=0'
AUDIO_REQUIRED=(AUDIO_START,AUDIO_REAP)
AUDIO_FORBIDDEN=('WING-AUDIO: actual service wait failed; retaining owner','WING-AUDIO: exact DWM owner required; no audio or private launch','WING-AUDIO: exact separate catalog and static service required; no private launch or grant','WING-AUDIO: existing fixed service conflicts; no private launch or grant','Wing PCM service: fixed private startup refused','pcm service: audio session failed','[HDA] stream stopped:',AUDIO_PREFIX+'kind=0 code=-')

def verify_media_grace(log,previous_lifecycle,g):
    """Historical exact grace checks, extended only for the approved third owner.

    Source-bound ordering: trusted PID1 logs fixed Audio + Web handoff before
    the two original auxiliary Network grant/ACK markers. The new owner calls
    Audio.graceful_observation only after both Web/Network actual zero waits,
    before authenticated RETIRED. Require the exact three real native waits
    in the bounded grace window. Do NOT discard an unknown waiter or map
    an unordered kernel PID to a role whose named diagnostic has no PID.
    Earlier/failed audio cleanup is not this process-owned endpoint profile.
    """
    need=g.need; exact=g.exact; checked_pid=g.checked_pid; PID=g.PID
    for bad in (*g.FORBIDDEN,*AUDIO_FORBIDDEN):need(bad not in log,'forbidden media grace marker: '+bad)
    for pre in (g.BOOT_PREFIX,g.DWM_PREFIX,g.COHORT_READY,g.ADMIT,g.TERMINAL,g.DONE,
                'WING-NET-INIT selected-entry returned code=','WING-ACCEPT clean-close pid=',
                g.ROLE_REAP+'Web ',g.ROLE_REAP+'Network ',AUDIO_START,AUDIO_PREFIX):
        need(log.count(pre)==1,'ambiguous actual grace diagnostic: '+pre)
    boot=exact(log,re.escape(g.BOOT_PREFIX)+PID+r'; native NET_CONTROL handle verified','boot supervisor')
    dwm=exact(log,re.escape(g.DWM_PREFIX)+PID+r'; no network grant; awaiting authenticated READY','actual DWM owner')
    sdk=exact(log,r'\[WING-SDK\] connected expected DWM pid='+PID,'actual SDK DWM peer')
    clean=exact(log,r'WING-ACCEPT clean-close pid='+PID,'selected UI actual clean-close')
    reap=exact(log,r'\[WING-DWM-LEASE\] reaped pid='+PID+r' kind=0 code=0 report=1','actual DWM UI reap')
    report=exact(log,r'\[INIT\] WING-DWM-COHORT: authenticated actual DWM UI reap pid='+PID+r' kind=0 code=0; window and connection closed','actual owner UI reap report')
    gui_exit=exact(log,r'\[GUI-EXIT\] app=wing kind=0 code=0','actual SDK GUI exit')
    bp,dp,ui=map(checked_pid,(boot[1],dwm[1],clean[1]))
    need(len({bp,dp,ui})==3 and dp==checked_pid(sdk[1])==previous_lifecycle['expected_dwm_pid'] and ui==checked_pid(reap[1])==checked_pid(report[1])==previous_lifecycle['actual_ui_pid'] and previous_lifecycle.get('clean_actual_ui_reap') is True,'actual boot/DWM/UI ownership mismatch')
    need(boot.start()<dwm.start() and sdk.start()<clean.start()<gui_exit.start()<reap.start(),'actual DWM/UI lifecycle order')
    audio_start=exact(log,re.escape(AUDIO_START),'actual trusted fixed Audio/Web endpoint handoff')
    spawn=exact(log,re.escape('[INIT] WING-COHORT: two actual auxiliary children started; scope=2 delivered only to NetworkProcess role'),'one actual auxiliary spawn/grant')
    co=exact(log,re.escape(g.COHORT_READY),'one native cohort admitted')
    admit=exact(log,re.escape(g.ADMIT),'authenticated PID1 graceful admission/READY send')
    final=exact(log,re.escape(g.TERMINAL),'actual PID1 zero reaps/RETIRED send')
    done=exact(log,re.escape(g.DONE),'actual complete cohort closure')
    net=exact(log,r'WING-NET-INIT selected-entry returned code=(-?\d+)','actual native Network selected main return')
    need(net[1]=='0','Network selected entry returned nonzero')
    reaps={}
    for role in ('Web','Network','Audio'):
        m=exact(log,re.escape(g.ROLE_REAP+role)+r' kind=(-?\d+) code=(-?\d+)','actual '+role+' role WaitStatus')
        need(m.group(1,2)==('0','0'),'nonzero actual '+role+' WaitStatus');reaps[role]=m
    need(dwm.start()<audio_start.start()<spawn.start()<co.start()<admit.start()<min(r.start() for r in reaps.values())<=max(r.start() for r in reaps.values())<final.start()<report.start()<done.start(),'PID1 actual handoff/admission/zero role waits/terminal/report order')
    legacy_named_end=max(reaps[r].start() for r in ('Web','Network'))
    need(legacy_named_end<reaps['Audio'].start(),'Audio actual clean wait must follow both original named waits in the owner grace branch')
    # Retain exact original send/receive race allowances. Exclude ONLY the
    # independently authenticated UI PID, never another actual waiter.
    waits=list(re.finditer(r'^\[WAIT\] pid='+PID+r' kind=(-?\d+) code=(-?\d+)\r?$',log,re.MULTILINE))
    core_waits=[w for w in waits if admit.start()<w.start()<final.start() and checked_pid(w[1])!=ui]
    need(len(core_waits)==3,'need exactly three actual auxiliary kernel waits in bounded media grace phase')
    # Same PID1 thread calls both original wait operations before Audio
    # graceful_observation. Preserve the old Network-return vs original
    # two native exit-set check without inventing per-role PID labels.
    legacy_waits=[w for w in core_waits if w.start()<legacy_named_end]
    extra_waits=[w for w in core_waits if legacy_named_end<w.start()<reaps['Audio'].start()]
    need(len(legacy_waits)==2 and len(extra_waits)==1,'native wait-set order disagrees with exact owner source')
    pids=[checked_pid(w[1]) for w in core_waits]
    need(len(set(pids))==3 and not ({bp,dp,ui}&set(pids)) and all(w.group(2,3)==('0','0') for w in core_waits),'actual auxiliary kernel wait identities/status not three distinct zero exits')
    exits={}
    for pid in (*pids,ui):
        need(log.count('[WAIT] pid='+str(pid)+' ')==1 and log.count('[PROCESS-RUN] exited pid='+str(pid)+' ')==1,'ambiguous actual native exit/wait pid='+str(pid))
        actual_wait=exact(log,r'\[WAIT\] pid='+str(pid)+r' kind=(-?\d+) code=(-?\d+)','native WaitStatus pid='+str(pid),kernel=True)
        actual_exit=exact(log,r'\[PROCESS-RUN\] exited pid='+str(pid)+r' code=(-?\d+)','native process exit pid='+str(pid),kernel=True)
        need(actual_wait.group(1,2)==('0','0') and actual_exit[1]=='0' and actual_exit.start()<actual_wait.start(),'missing actual one-shot zero native exit/wait pid='+str(pid))
        exits[pid]=(actual_exit,actual_wait)
    need(net.start()<max(exits[checked_pid(w[1])][0].start() for w in legacy_waits),'actual Network main return not before original two auxiliary native exits')
    need(clean.start()<exits[ui][0].start()<exits[ui][1].start()<gui_exit.start(),'actual UI clean-close did not precede native zero exit/wait')
    return {'graceful_actual_os_protocol':'authenticated READY sent and RETIRED sent after three actual zero reaps',
        'actual_boot_pid':bp,'actual_dwm_pid':dp,'actual_ui_pid':ui,'actual_auxiliary_wait_pids_unordered':sorted(pids),
        'actual_web_wait':{'kind':0,'code':0},'actual_network_wait':{'kind':0,'code':0},'actual_audio_wait':{'kind':0,'code':0},'actual_ui_wait':{'kind':0,'code':0},
        'actual_fixed_audio_startup_handoff':True,'source_bound_actual_ui_clean_close':True,'graceful_terminal_no_fallback':True,
        'limitation':'Exact selected owner source binds actual private Audio and Web endpoints and waits for Audio after Web/Network clean reaps. The named role waits do not print PIDs; three actual auxiliary kernel exit/wait PIDs are an unordered set, never a separately invented PID-to-role mapping. No individual UI Prepare/READY tuple trace is printed.'}

class AudioGrace:
    def __init__(self,g):self.g=g
    def extend_manifest(self,original):
        result=self.g.extend_manifest(original)
        for k,extra in (('required',AUDIO_REQUIRED),('forbidden',AUDIO_FORBIDDEN)):
            result[k].extend(x for x in extra if x not in result[k])
        return result
    def verify_graceful_serial(self,log,lifecycle):return verify_media_grace(log,lifecycle,self.g)
class GuardProxy:
    """Use exact original media/serial helper functions; only grace scope differs."""
    def __init__(self,a):self.original=a;self.grace=AudioGrace(a.grace)
    def __getattr__(self,n):return getattr(self.original,n)

def guard(path=GUARD):return GuardProxy(media.module(path))
def sha(p):return media.sha(p)
def need(ok,why):media.require(ok,why)
def bound_pack(path):
    path=path.absolute();r=json.loads(path.read_text())
    need(r.get('schema')=='wing-local-media-packed-v1' and r.get('actual_packed_identity_verified') is True,'need actual separately verified media image packing receipt')
    iso=Path(r['iso']['path']);need(iso.is_file() and not iso.is_symlink() and sha(iso)==r['iso']['sha256'],'exact packed media ISO changed')
    roles=r.get('packed_roles',{});need(set(roles)=={'ui','web','network','init','audio','dwm','netd'},'missing actual packed role identities')
    need(roles['init']['sha256']=='f710e606c7b78418c57bfab2887b9a91fe82dec80855135362c23fcf132b0772' and roles['audio']['sha256']=='17b7dc56464073df1a48f3165cff220b1439eed9ac28ebb07ad662e32444d3d9','wrong actual opt-in audio owner/service packed')
    need(r.get('packed_verifier_sha256')==sha(ROOT/'tools/verify-packed.py') and r.get('staging_tool_sha256')==sha(ROOT/'tools/stage-media.py'),'packed identity verifier source changed')
    sr=Path(r['stage_receipt']);need(sr.is_file() and sha(sr)==r['stage_receipt_sha256'],'exact stage receipt missing/changed')
    stage=json.loads(sr.read_text());need(stage.get('linked',{}).get('final_receipt_sha256')==r['final_role_receipt_sha256'],'final native media link identity not bound')
    producer=Path(stage['linked']['final_receipt']);need(producer.is_file() and sha(producer)==r['final_role_receipt_sha256'],'producer final link receipt changed')
    need(r['launcher_index']==stage['owner_inputs']['launcher_index'] and r['overlay_sha256_manifest']==stage['overlay_sha256_manifest'],'packed selection identity differs')
    paths={'ui':'/system/libexec/wing-native-ui','web':'/system/libexec/wing-native-web','network':'/system/libexec/wing-native-network','init':'/app/init','audio':'/system/libexec/wing-native-pcm-service','dwm':'/system/libexec/wing-native-dwm','netd':'/system/libexec/netd'}
    need(all(roles[k]['path']==v for k,v in paths.items()),'wrong packed role path')
    need(stage['files'].get('system/boot-services/native-wing-audio.conf',{}).get('sha256')=='4f7b7bc08b6daa1acbf324581dbd3be896f070f21d2ed30d43aac2387e1ea681','exact opt-in audio sidecar missing')
    for role,artifact in roles.items():
        need(stage['files'].get(artifact['path'][1:])=={k:artifact[k] for k in ('sha256','bytes')},'packed role does not match exact staged identity: '+role)
    return r,iso

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','verify'));p.add_argument('guard',type=Path);p.add_argument('output',type=Path);p.add_argument('--packed-receipt',type=Path);p.add_argument('--iso-sha256');p.add_argument('--launcher-index',type=int,default=0);a=p.parse_args();g=guard(a.guard);o=a.output.resolve()
    if a.action=='prepare':
        need(a.packed_receipt is not None and a.iso_sha256 is not None,'need actual packing receipt and independent ISO SHA256')
        packed,iso=bound_pack(a.packed_receipt);need(packed['iso']['sha256']==a.iso_sha256,'independent ISO pin differs')
        need(a.launcher_index==packed['launcher_index'],'launcher index not bound to exact packed desktop catalog')
        media.pinned_files(ROOT/'harness/tools/wing_media_fixture')
        need(not o.exists() or o.is_dir() and not any(o.iterdir()),'need a fresh result directory');o.mkdir(parents=True,exist_ok=True)
        (o/'markers.json').write_text(json.dumps(media.plan(g,o,a.launcher_index),indent=2)+'\n')
        stamp={'iso':str(iso.resolve()),'sha256':a.iso_sha256,'inputs':media.tool_inputs(),'markers_sha256':sha(o/'markers.json'),'audio_owner_gate_sha256':sha(Path(__file__)),'packed_receipt':str(a.packed_receipt.absolute()),'packed_receipt_sha256':sha(a.packed_receipt)}
        (o/'identity.json').write_text(json.dumps(stamp,indent=2)+'\n');print('Prepared separate additive actual media owner marker plan only; no runtime claim')
    else:
        stamp=json.loads((o/'identity.json').read_text());need(stamp.get('audio_owner_gate_sha256')==sha(Path(__file__)),'media owner gate changed')
        receipt=Path(stamp['packed_receipt']);need(sha(receipt)==stamp['packed_receipt_sha256'],'packed identity receipt changed');packed,iso=bound_pack(receipt)
        need(str(iso.resolve())==stamp['iso'] and packed['iso']['sha256']==stamp['sha256'],'packed ISO not exact run identity')
        result=media.verify(g,o);result['packed_identity_receipt_sha256']=stamp['packed_receipt_sha256'];result['packed_roles']=packed['packed_roles'];print(json.dumps(result,indent=2))
if __name__=='__main__':main()
