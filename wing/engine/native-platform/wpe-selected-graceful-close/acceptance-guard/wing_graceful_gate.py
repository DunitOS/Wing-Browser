#!/usr/bin/env python3
"""Additive selected grace-only native acceptance. No guest or renderer here.

The published OS prints actual admission/terminal-send and role WaitStatus.
The reviewed UI clean-close is source-bound to the two genuine Prepare
replies, authenticated original tuple READY, direct Shutdown, genuine EOF
cleanup and authenticated RETIRED. UI does not print individual Prepare or
READY fields, so do not claim independent serial observation of those.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess

OS_COMMIT = '4823dfa57f34622b99f161e6bfdd88cf4be26b46'
OS_TREE = '5f02c3e1bdff7b35e70f8ced73d9da204f7444ea'
INIT = {'path':'/app/init','bytes':140928,'sha256':'063c0acd4a519be1aed675dc28eb0b67735e7b6058d2da0600f56f57a5a60a3b'}
DWM_COMMIT = 'a1891a155810a71b8cb94b620b862724be0184ec'
DWM_SHA = 'fa570b00f4ad75af2b59b22d4d6b0ef3099a43552e5360036c2ab2a23749f197'
KERNEL_SHA = '77d4868ee278825228198bf43b0bd8a1735fb07f1a959fcb6c2a580bd9ebd3af'
OS_PROOF_PATH = 'tools/fixtures/native_wing_dwm_cohort/proof-graceful-x86_64.json'
OS_PROOF_SHA = 'e218b56de33b5abc60f7135ef96c156a23c7cac7cea4466290eedc942f9e702e'
# These are the actual reviewed source patches, not a fictional trace. The
# final effective stage receipt must explicitly bind these exact digests.
GRACE_SOURCE_PATCHES = frozenset((
    '801b8d77369ab6688a84d991e77f7dad009dd735b5b1d187294e81e4608c8f51', # actual role candidate v2
    '25860e4952af3f763ab63035cd6b5d36c239ab619e78408e47d948f0916dda38', # actual UI lifecycle
    'af0de65a7b4f152e47ffe4eb7dd43e7a3c12f958f15f4fde88dafd311d79352f', # actual selected SDK/input close
    '99ec46a8106371d974eb209cdcb0ba68c7a0b55ddd99de610144884245215bcd', # actual combined frontend source review
    'a7aa266a0a101d85c6147e5f79a7cf45e0b142c2053ed111a969f8df9b7f1f7a', # actual aggregate selected input pins
))
# Actual final source input stage and fresh selected Rust receipt were
# established before the primary relink. Exact producer must attest them.
GRACE_UI_STAGE_SHA = 'f3e5216ae3330c0911ac4794dbb512a3f19a4bfa9e7a28240adef9e493b631ae'
GRACE_RUST_RECEIPT_SHA = '3ad8788aa221a6ccc36d8d58c7ed67e3a29dede1296faae1f7791f0669170fe2'
ORIGINAL_WRAPPER_SHA = 'c5fe2d0d6bf8032b86db86acff56fa0c7b63e757902fb1ed15fae694a1804d51'
BOOT_PREFIX = '[INIT] WING-DWM-COHORT: actual boot supervisor pid='
DWM_PREFIX = '[INIT] WING-DWM-COHORT: actual sealed DWM child started pid='
COHORT_READY = '[INIT] WING-COHORT: authentic Network role ACK; selected children ready'
ADMIT = '[INIT] WING-DWM-COHORT: authenticated graceful retirement admitted; actual children live; bounded READY sent'
TERMINAL = '[INIT] WING-DWM-COHORT: graceful actual Web and Network reaps kind=0 code=0; authenticated RETIRED sent'
NET_RETURN = 'WING-NET-INIT selected-entry returned code=0'
ROLE_REAP = '[INIT] WING-COHORT: reaped role='
DONE = '[INIT] WING-COHORT: reaped actual roles=3; private endpoints closed (UI actual DWM reap report)'
REQUIRED = [BOOT_PREFIX, DWM_PREFIX, ADMIT, TERMINAL, NET_RETURN,
            ROLE_REAP+'Web kind=0 code=0',ROLE_REAP+'Network kind=0 code=0']
FORBIDDEN = [
    'premature or duplicate graceful retirement refused',
    'graceful retirement admission refused; canceling actual roles',
    'graceful READY delivery failed; canceling actual roles',
    'graceful retirement failed; canceling remaining actual roles',
    'clean RETIRED delivery failed; closing actual owners without success receipt',
    'owner no longer live/admitted at grant gate',
    'control cancellation or malformed packet queued at grant gate',
    'phase deadline expired; selection permanently closed',
    'late DWM READY during retirement; selection denied',
    'late during retirement; selection denied',
    'wing: selected native SDK failed',
    'WING_GRACE_FIXTURE',
    'WING_GRACE_FIXTURE_NEGATIVE_PASS',
    '[PROCESS-RUN] VFS handles leaked',
    ROLE_REAP+'Web kind=0 code=-', ROLE_REAP+'Network kind=0 code=-',
]
HEX64 = re.compile(r'[0-9a-f]{64}\Z')
PID = r'([1-9][0-9]{0,9})'


def need(ok: bool, label: str) -> None:
    if not ok:
        raise ValueError(label)


def digest(path: Path) -> str:
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def strict_sha(value, why: str) -> str:
    need(isinstance(value,str) and HEX64.fullmatch(value) is not None, why)
    return value


def source_input_guard(root: Path, identity: dict, receipt_path: Path, producer_path: Path) -> dict:
    """Use actual original cloud receipt (not path-mutated local receipt).

    This is in addition to original ISO/sealer/harness preflight and the
    independent paired architecture final verifier. No image is launched.
    """
    def git(*args):
        return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
    need(identity.get('os_commit')==OS_COMMIT and git('rev-parse','HEAD')==OS_COMMIT
         and git('rev-parse','HEAD^{tree}')==OS_TREE, 'not exact published grace-only OS')
    need(identity.get('dwm_commit')==DWM_COMMIT and identity.get('kernel_sha256')==KERNEL_SHA,
         'wrong actual unchanged DWM/kernel')
    dwm=identity['roles']['dwm']
    need(identity['roles']['init']==INIT and dwm['sha256']==DWM_SHA and dwm['path']=='/system/libexec/wing-native-dwm',
         'wrong actual grace PID1/DWM role')
    p=root/OS_PROOF_PATH
    need(p.is_file() and not p.is_symlink() and digest(p)==OS_PROOF_SHA, 'wrong actual published grace proof')
    src=json.loads(p.read_text()); cases=src['guest']['cases']
    need(set(cases)=={'positive','nonzero-network','legacy-retire'} and all(c['official_harness_exit']==0 and c['independent_verifier_exit']==0 and c['missing_markers']==0 and c['forbidden_hits']==0 and c['kernel_sha256']==KERNEL_SHA and c['role_and_service_input_sha256']['/app/init']=={'bytes':INIT['bytes'],'sha256':INIT['sha256']} for c in cases.values()),
         'wrong or unqualified actual grace OS-only fixture')
    need(receipt_path.is_file() and not receipt_path.is_symlink() and producer_path.is_file() and not producer_path.is_symlink(), 'actual producer and original build receipts required')
    need(digest(receipt_path)==strict_sha(identity.get('final_role_build_receipt_sha256'),'missing sealed producer pin'), 'wrong original cloud producer build receipt')
    build=json.loads(receipt_path.read_text())
    need(digest(producer_path)==strict_sha(build.get('actual_producer_provenance_sha256'),'missing actual producer provenance pin'), 'wrong actual linked role producer provenance')
    producer=json.loads(producer_path.read_text())
    verify_producer_binding(identity,build,producer)
    return {'os_commit':OS_COMMIT,'os_tree':OS_TREE,'init_sha256':INIT['sha256'],
        'published_actual_os_only_proof_sha256':OS_PROOF_SHA,
        'original_build_receipt_sha256':digest(receipt_path),'actual_producer_provenance_sha256':digest(producer_path),
        'source_bound_grace_patches':sorted(GRACE_SOURCE_PATCHES),'selected_ui_stage_sha256':GRACE_UI_STAGE_SHA,
        'selected_rust_receipt_sha256':GRACE_RUST_RECEIPT_SHA,
        'scope':'grace-only actual source contract bound, no individual UI Prepare/READYPID/EOF wire trace exists'}


def verify_producer_binding(identity:dict, build:dict, producer:dict)->None:
    need(build.get('schema')=='dunit-wing-static-selected-role-build-v1' and build.get('profile')=='selected-static-wing-wpe-native'
         and build.get('os_commit')==OS_COMMIT and build.get('dwm_commit')==DWM_COMMIT and build.get('wing_commit')==identity['wing_commit'], 'wrong exact linked role build profile/source')
    pins=build.get('effective_source_patch_sha256'); need(isinstance(pins,dict) and GRACE_SOURCE_PATCHES.issubset(set(pins.values())), 'reviewed actual grace source pins absent from final bound build receipt')
    need(build.get('actual_selected_rust_receipt_sha256')==GRACE_RUST_RECEIPT_SHA, 'wrong actual selected grace Rust receipt')
    # The final primary producer may organize its provenance by source lane.
    # Require exact reviewed manifest digest somewhere in its nested actual
    # evidence, never substitute a guessed current manifest or a role fixture.
    def values(x):
        if isinstance(x,dict):
            for v in x.values():yield from values(v)
        elif isinstance(x,list):
            for v in x:yield from values(v)
        elif isinstance(x,str):yield x
    recorded=set(values(producer))
    need(GRACE_UI_STAGE_SHA in recorded and GRACE_SOURCE_PATCHES.issubset(recorded), 'actual selected grace UI manifest/source provenance missing')
    need(producer.get('host_checker_os_commit')==OS_COMMIT and producer.get('actual_link_exit')==0 and producer.get('stock_elf_checker_exit')==0 and producer.get('selected_1MiB_note_checker_exit')==0,'actual new native role link/strict host verification not qualified')
    roles=build.get('roles');need(isinstance(roles,dict) and set(roles)=={'ui','web','network'},'all actual final role pins missing')
    prod=producer.get('actual_native_role_artifacts');need(isinstance(prod,list) and len(prod)==3,'all actual linked role artifacts absent')
    mapping={'Wing':'ui','Web':'web','Network':'network'}; seen=set()
    for r in prod:
        role=mapping.get(r.get('role'));need(role is not None and role not in seen,'unexpected/duplicate actual role');seen.add(role)
        image=identity['roles'][role];b=roles[role]
        need(strict_sha(r.get('elf_sha256'),'invalid actual linked role hash')==b['sha256']==image['sha256'] and r['elf_bytes']==b['bytes']==image['bytes'], 'actual linked role does not match exact sealed image')
        need(strict_sha(r.get('map_sha256'),'invalid actual linked role map')==b['link_receipt_sha256'] and r['map_bytes']==b['link_map_bytes'],'actual linked role map does not match bound build receipt')
    need(seen==set(roles) and len({identity['roles'][k]['sha256'] for k in seen})==3,'actual role identities are not distinct')


def extend_manifest(original: dict) -> dict:
    """Identical QMP actions/network/pixel gates; add explicit grace strings."""
    result=copy.deepcopy(original)
    for k, extra in (('required',REQUIRED),('forbidden',FORBIDDEN)):
        result[k].extend(x for x in extra if x not in result[k])
    return result


def exact(log:str, expression:str, label:str, *, kernel=False):
    prefix='' if kernel else r'(?:\[STDOUT\] )?'
    pat=re.compile(r'^'+prefix+expression+r'\r?$',re.MULTILINE)
    matches=list(pat.finditer(log));need(len(matches)==1,f'need exactly one actual {label}, got {len(matches)}')
    return matches[0]


def checked_pid(value:str)->int:
    p=int(value);need(1<p<2**32-1,'invalid actual PID');return p


def verify_graceful_serial(log:str, previous_lifecycle: dict) -> dict:
    """Independent additive serial gate after unmodified old serial checks.

    Actual PID1 role reap markers have no PID fields. Require exactly two
    distinct actual kernel WaitStatus/exit PIDs in its bounded grace window;
    preserve their identity as an unordered set, never label one Web or Net.
    Both actual role reaps must be kind/code 0. No claim independent UI wire
    observation (source-bound clean-close rather than invented trace).
    """
    for bad in FORBIDDEN:need(bad not in log,'forbidden grace marker: '+bad)
    # Reject duplicate prefix/malformed variants, not just duplicate lines
    # that happen to match our complete exact syntax.
    for pre in (BOOT_PREFIX,DWM_PREFIX,COHORT_READY,ADMIT,TERMINAL,DONE,
                'WING-NET-INIT selected-entry returned code=', 'WING-ACCEPT clean-close pid=',
                ROLE_REAP+'Web ', ROLE_REAP+'Network '):
        need(log.count(pre)==1,'ambiguous actual grace diagnostic: '+pre)
    boot=exact(log,re.escape(BOOT_PREFIX)+PID+r'; native NET_CONTROL handle verified','boot supervisor')
    dwm=exact(log,re.escape(DWM_PREFIX)+PID+r'; no network grant; awaiting authenticated READY','actual DWM owner')
    sdk=exact(log,r'\[WING-SDK\] connected expected DWM pid='+PID,'actual SDK DWM peer')
    clean=exact(log,r'WING-ACCEPT clean-close pid='+PID,'selected UI actual clean-close')
    reap=exact(log,r'\[WING-DWM-LEASE\] reaped pid='+PID+r' kind=0 code=0 report=1','actual DWM UI reap')
    report=exact(log,r'\[INIT\] WING-DWM-COHORT: authenticated actual DWM UI reap pid='+PID+r' kind=0 code=0; window and connection closed','actual owner UI reap report')
    gui_exit=exact(log,r'\[GUI-EXIT\] app=wing kind=0 code=0','actual SDK GUI exit')
    bp,dp,ui=map(checked_pid,(boot[1],dwm[1],clean[1]))
    need(len({bp,dp,ui})==3 and dp==checked_pid(sdk[1])==previous_lifecycle['expected_dwm_pid'] and ui==checked_pid(reap[1])==checked_pid(report[1])==previous_lifecycle['actual_ui_pid'] and previous_lifecycle.get('clean_actual_ui_reap') is True,'actual boot/DWM/UI ownership mismatch')
    need(boot.start()<dwm.start() and sdk.start()<clean.start()<gui_exit.start()<reap.start(),'actual DWM/UI lifecycle order')
    spawn=exact(log,re.escape('[INIT] WING-COHORT: two actual auxiliary children started; scope=2 delivered only to NetworkProcess role'),'one actual auxiliary spawn/grant')
    co=exact(log,re.escape(COHORT_READY),'one native cohort admitted')
    admit=exact(log,re.escape(ADMIT),'authenticated PID1 graceful admission/READY send')
    final=exact(log,re.escape(TERMINAL),'actual PID1 zero reaps/RETIRED send')
    done=exact(log,re.escape(DONE),'actual complete cohort closure')
    net=exact(log,r'WING-NET-INIT selected-entry returned code=(-?\d+)','actual native Network selected main return')
    need(net[1]=='0','Network selected entry returned nonzero')
    reaps={}
    for role in ('Web','Network'):
        m=exact(log,re.escape(ROLE_REAP+role)+r' kind=(-?\d+) code=(-?\d+)','actual '+role+' role WaitStatus')
        need(m.group(1,2)==('0','0'),'nonzero actual '+role+' WaitStatus');reaps[role]=m
    need(spawn.start()<co.start()<admit.start()<min(r.start() for r in reaps.values())<=max(r.start() for r in reaps.values())<final.start()<report.start()<done.start(), 'PID1 actual admission/zero role waits/terminal/report order')
    # Admission and terminal send are logged by PID1 *after* enqueue. The
    # actual UI can receive and print before the sender logs. Do not invent
    # cross-process ordering of send/receive log messages.
    waits=list(re.finditer(r'^\[WAIT\] pid='+PID+r' kind=(-?\d+) code=(-?\d+)\r?$',log,re.MULTILINE))
    # DWM can independently wait the UI immediately after terminal enqueue,
    # before PID1 prints its terminal-send marker. Exclude only the exact
    # separately authenticated UI PID; never discard an unknown waiter.
    core_waits=[w for w in waits if admit.start()<w.start()<final.start() and checked_pid(w[1])!=ui]
    need(len(core_waits)==2,'ambiguous actual auxiliary waits in bounded grace phase')
    pids=[checked_pid(w[1]) for w in core_waits]
    need(len(set(pids))==2 and not ({bp,dp,ui}&set(pids)) and all(w.group(2,3)==('0','0') for w in core_waits), 'actual auxiliary kernel wait identities/status not two distinct zero exits')
    exits={}
    for pid in (*pids,ui):
        need(log.count('[WAIT] pid='+str(pid)+' ')==1 and log.count('[PROCESS-RUN] exited pid='+str(pid)+' ')==1,'ambiguous actual native exit/wait pid='+str(pid))
        actual_wait=exact(log,r'\[WAIT\] pid='+str(pid)+r' kind=(-?\d+) code=(-?\d+)','native WaitStatus pid='+str(pid),kernel=True)
        actual_exit=exact(log,r'\[PROCESS-RUN\] exited pid='+str(pid)+r' code=(-?\d+)','native process exit pid='+str(pid),kernel=True)
        need(actual_wait.group(1,2)==('0','0') and actual_exit[1]=='0' and actual_exit.start()<actual_wait.start(), 'missing actual one-shot zero native exit/wait pid='+str(pid))
        exits[pid]=(actual_exit,actual_wait)
    need(net.start()<max(exits[pid][0].start() for pid in pids), 'actual Network main return not before auxiliary native exit set')
    need(clean.start()<exits[ui][0].start()<exits[ui][1].start()<gui_exit.start(), 'actual UI clean-close did not precede native zero exit/wait')
    # This proves two native waits and two named PID1 waits, not a PID→role
    # mapping that was never printed. The genuine pinned UI state machine
    # compares original STARTED PIDs internally before direct Shutdown.
    return {'graceful_actual_os_protocol':'authenticated READY sent and RETIRED sent after actual two zero reaps',
        'actual_boot_pid':bp,'actual_dwm_pid':dp,'actual_ui_pid':ui,'actual_auxiliary_wait_pids_unordered':sorted(pids),
        'actual_web_wait':{'kind':0,'code':0},'actual_network_wait':{'kind':0,'code':0},'actual_ui_wait':{'kind':0,'code':0},
        'source_bound_actual_ui_clean_close':True,'graceful_terminal_no_fallback':True,
        'limitation':'UI clean-close in exact final selected build requires both genuine Prepare, authenticated original READY tuple, actual peer EOF cleanup and zero RETIRED. Individual UI replies/tuple and PID-to-role mapping are not independently printed; no claim separately observed.'}
