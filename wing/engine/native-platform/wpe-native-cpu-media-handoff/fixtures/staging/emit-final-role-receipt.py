#!/usr/bin/env python3
"""After actual successful all-role Ninja, seal source/flags/links; never compile."""
from __future__ import annotations
import argparse,hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT.parent
spec=importlib.util.spec_from_file_location('stage_media',ROOT/'tools/stage-media.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
D=s.PROFILE; A=BASE/'gstreamer-native-agent'; B=D/'build'; need=s.need; sha=s.sha
ALL={**s.ROLES,**s.EXTRA_ROLE}
MAPS={'ui':'DunitStaticWingUI.map','web':'DunitStaticWebProcess.map','network':'DunitStaticNetworkProcess.map','headless':'DunitStaticWingHeadlessProbe.map'}

def take(p):return {'path':str(p),**s.info(p)}
def run():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--completed-batch',type=Path,required=True);p.add_argument('--expected-source-sha256',required=True);a=p.parse_args()
 out=D/s.FINAL_RECEIPT;need(not out.exists(),'need unused final link receipt');batch=a.completed_batch.absolute();need(batch.parent==D and batch.name.startswith('build-media-batch') and batch.name.endswith('.receipt.json') and s.regular(batch),'need actual completed media batch receipt')
 r=s.read_json(batch);targets=set(ALL.values());need(r.get('exit')==0 and r.get('stop_reason')=='completed' and set(r.get('targets',()))==targets,'Ninja did not complete all actual target roles')
 log=D/(batch.name.removesuffix('.receipt.json')+'.log');s.verify(log,r['log_sha256']);graph=sha(B/'build.ninja');need(r['ninja_graph_sha256_before']==graph==r['ninja_graph_sha256'],'actual Ninja graph changed from successful run')
 need(os.environ.get('DUNIT_WPE_PREFIX')==str(D/'selected-prefix') and os.environ.get('DUNIT_WPE_BUILD_ROOT')==str(B),'source exact configure-media-candidate.sh env before final audit')
 # Dry run only, refuse any residual CMake/compile/link action.
 dry=subprocess.check_output(['ninja','-C',str(B),'-n',*ALL.values()],text=True)
 need(s.complete_dryrun(dry),'actual final graph is not quiescent/complete')
 dry_path=D/'build-media-final-dryrun.log';need(not dry_path.exists(),'previous final dryrun exists');dry_path.write_text(dry)
 source=s.canonical_tree(D/'source');need(source['sha256']==a.expected_source_sha256,'actual source does not match independently recorded final source pin')
 inv=s.read_json(D/'selected-prefix.inventory.json');need(s.file_tree(D/'selected-prefix')==inv,'actual native prefix changed');flags=s.cache_flags(B/'CMakeCache.txt')
 subprocess.run([sys.executable,str(A/'media-role/check-role-graph.py'),str(B),'--media-prefix',str(D/'selected-prefix'),'--media-receipt',str(A/'integration/receipt.json'),'--audio-receipt',str(A/'audio-lease/receipt.json'),'--out',str(D/'actual-media-role-graph-check.json')],check=True)
 graph_receipt=s.read_json(D/'actual-media-role-graph-check.json');need(graph_receipt['ninja_graph_sha256']==graph and graph_receipt['same_complete_object_set'] is True and graph_receipt['media_graph_checked'] is True,'final actual role graph check failed')
 L=BASE/'wing-build-source-agent/llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin/llvm-readelf'
 sys.path.insert(0,str(s.OS/'tools/sdk'));import dunit_cxx
 roles={}
 for role,name in ALL.items():
  elf=B/'bin'/name;map_=B/MAPS[role];ep=take(elf);mp=take(map_);need(ep['bytes']>0 and mp['bytes']>0,'empty actual linked role')
  cmds=subprocess.check_output(['ninja','-C',str(B),'-t','commands',name],text=True).splitlines()
  links=[line for line in cmds if f'bin/{name}' in line and str(map_) in line and '-static' in line and 'DunitStaticRoleObjects-Release.rsp' in line]
  need(len(links)==1,'need exact one actual role link command: '+role)
  command=D/f'build-media-final-{role}.link-command.txt';need(not command.exists(),'prior actual link command exists');command.write_text(links[0]+'\n')
  elf_log=D/f'build-media-final-{role}.elf.log';need(not elf_log.exists(),'prior actual role ELF log exists')
  proc=subprocess.run([sys.executable,str(s.OS/'tools/check_userspace_elf.py'),str(elf)],check=True,text=True,capture_output=True)
  dunit_cxx.require_profile_image(elf,pie=False)
  desc=subprocess.check_output([str(L),'-h','-l','-d',str(elf)],text=True);need('Type:                              EXEC' in desc and ' INTERP ' not in desc and ' DYNAMIC ' not in desc,'not exact static native EXEC role')
  elf_log.write_text(proc.stdout+proc.stderr+'Native static PHDR PASS\n'+desc)
  roles[role]={'elf':ep,'map':mp,'linked_command':take(command),'linked_command_sha256':sha(command),'elf_audit':{'passed':True,'native_stock_gate_exit':0,'static_phdr_passed':True,'receipt':take(elf_log)}}
 need(len({x['elf']['sha256'] for x in roles.values()})==4,'actual role images not distinct')
 res={'media_profile':s.ROLE_PROFILE,'build_complete':True,'ninja_exit_code':0,'source_canonical':source,'completed_batch':take(batch),'actual_build_log':take(log),'actual_dryrun':take(dry_path),'cpu_flags':flags,**{key:sha(D/file) for key,file in s.EVIDENCE.items()},'roles':roles,'scope':'actual all four native CPU media roles linked and audited; only UI/Web/Network staged later; no guest/runtime claim'}
 # Publish only after all required byte/actual ELF/graph checks passed.
 s.save(out,res);print('ACTUAL_MEDIA_FINAL_LINK_RECEIPT',out,sha(out));print(json.dumps({k:{'bytes':v['elf']['bytes'],'sha256':v['elf']['sha256']} for k,v in roles.items()},indent=2))
if __name__=='__main__':run()
