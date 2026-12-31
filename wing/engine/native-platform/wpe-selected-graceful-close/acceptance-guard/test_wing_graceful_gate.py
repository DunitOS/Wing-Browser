#!/usr/bin/env python3
"""Pure host parser/source receipt tests. Synthetic vectors are NOT guest proofs."""
import copy
import pathlib
import unittest
import wing_acceptance as old
import wing_graceful_gate as g


def vector():
    # Pure marker strings derived from actual published source, not a
    # generated or persisted guest transcript. No actual page/runtime claim.
    lines=[g.BOOT_PREFIX+'2; native NET_CONTROL handle verified',
           g.DWM_PREFIX+'3; no network grant; awaiting authenticated READY',
           '[WING-SDK] connected expected DWM pid=3',
           '[INIT] WING-COHORT: two actual auxiliary children started; scope=2 delivered only to NetworkProcess role',g.COHORT_READY,
           g.ADMIT,g.NET_RETURN,
           '[PROCESS-RUN] exited pid=7 code=0','[PROCESS-RUN] exited pid=8 code=0',
           '[WAIT] pid=7 kind=0 code=0',g.ROLE_REAP+'Web kind=0 code=0',
           '[WAIT] pid=8 kind=0 code=0',g.ROLE_REAP+'Network kind=0 code=0',g.TERMINAL,
           'WING-ACCEPT clean-close pid=6','[PROCESS-RUN] exited pid=6 code=0','[WAIT] pid=6 kind=0 code=0',
           '[GUI-EXIT] app=wing kind=0 code=0','[WING-DWM-LEASE] reaped pid=6 kind=0 code=0 report=1',
           '[INIT] WING-DWM-COHORT: authenticated actual DWM UI reap pid=6 kind=0 code=0; window and connection closed',g.DONE]
    return '\n'.join(x if x.startswith(('[WAIT]','[PROCESS-RUN]')) else '[STDOUT] '+x for x in lines)+'\n'

LIFECYCLE={'actual_ui_pid':6,'expected_dwm_pid':3,'clean_actual_ui_reap':True}

class GraceSerial(unittest.TestCase):
    def test_exact_native_phase_shape(self):
        r=g.verify_graceful_serial(vector(),LIFECYCLE)
        self.assertEqual(r['actual_auxiliary_wait_pids_unordered'],[7,8]);self.assertEqual(r['actual_ui_pid'],6)
        self.assertEqual(r['actual_web_wait'],{'kind':0,'code':0});self.assertTrue(r['source_bound_actual_ui_clean_close'])
        self.assertIn('not independently printed',r['limitation'])
        self.assertNotIn('actual_web_pid',r)

    def test_real_send_log_can_race_with_peer(self):
        v=vector().replace('[STDOUT] '+g.ADMIT+'\n','').replace('[PROCESS-RUN] exited pid=8 code=0\n','[PROCESS-RUN] exited pid=8 code=0\n[STDOUT] '+g.ADMIT+'\n')
        # READY send log after first real process exit is possible; actual
        # PID1 successful wait calls must still occur after its admission.
        self.assertEqual(g.verify_graceful_serial(v,LIFECYCLE)['actual_auxiliary_wait_pids_unordered'],[7,8])
        v=vector().replace('[STDOUT] '+g.TERMINAL+'\n','').replace('[WAIT] pid=6 kind=0 code=0\n','[WAIT] pid=6 kind=0 code=0\n[STDOUT] '+g.TERMINAL+'\n')
        self.assertEqual(g.verify_graceful_serial(v,LIFECYCLE)['actual_ui_pid'],6)

    def test_deny_missing_or_duplicate_protocol(self):
        for marker in (g.ADMIT,g.TERMINAL,g.COHORT_READY,g.NET_RETURN,g.DONE,'WING-ACCEPT clean-close pid=6'):
            with self.subTest(marker=marker),self.assertRaises(ValueError):
                g.verify_graceful_serial(vector().replace(marker,'not observed'),LIFECYCLE)
            with self.subTest(duplicate=marker),self.assertRaises(ValueError):
                g.verify_graceful_serial(vector()+'[STDOUT] '+marker+'\n',LIFECYCLE)

    def test_deny_any_forced_or_failed_grace_marker(self):
        for marker in g.FORBIDDEN:
            with self.subTest(marker=marker),self.assertRaises(ValueError):
                g.verify_graceful_serial(vector()+marker+'\n',LIFECYCLE)

    def test_deny_bad_role_status_or_nonzero_process_exit(self):
        changes=[(g.ROLE_REAP+'Web kind=0 code=0',g.ROLE_REAP+'Web kind=0 code=-9'),(g.ROLE_REAP+'Network kind=0 code=0',g.ROLE_REAP+'Network kind=0 code=1'),('[PROCESS-RUN] exited pid=7 code=0','[PROCESS-RUN] exited pid=7 code=1'),('[WAIT] pid=8 kind=0 code=0','[WAIT] pid=8 kind=6 code=-6'),('[WAIT] pid=6 kind=0 code=0','[WAIT] pid=6 kind=0 code=1')]
        for a,b in changes:
            with self.subTest(change=b),self.assertRaises(ValueError):g.verify_graceful_serial(vector().replace(a,b),LIFECYCLE)

    def test_deny_ambiguous_kernel_wait_or_role_identity(self):
        vectors=[vector().replace('[WAIT] pid=8 kind=0 code=0','[WAIT] pid=7 kind=0 code=0'),vector().replace('[WAIT] pid=8 kind=0 code=0','[WAIT] pid=6 kind=0 code=0'),vector().replace('[WAIT] pid=7 kind=0 code=0','[WAIT] pid=7 kind=0 code=0\n[WAIT] pid=9 kind=0 code=0'),vector()+'[WAIT] pid=7 kind=0 code=0\n',vector().replace('[PROCESS-RUN] exited pid=8 code=0','[PROCESS-RUN] exited pid=9 code=0'),vector().replace('expected DWM pid=3','expected DWM pid=2'),vector().replace('actual DWM UI reap pid=6','actual DWM UI reap pid=10')]
        for idx,v in enumerate(vectors):
            with self.subTest(case=idx),self.assertRaises(ValueError): g.verify_graceful_serial(v,LIFECYCLE)
        with self.assertRaises(ValueError):g.verify_graceful_serial(vector(),dict(LIFECYCLE,actual_ui_pid=11))
        with self.assertRaises(ValueError):g.verify_graceful_serial(vector()+'[STDOUT] '+g.ROLE_REAP+'Web kind=x code=0\n',LIFECYCLE)

    def test_deny_order_faults(self):
        v=vector().replace('[STDOUT] '+g.ADMIT+'\n','').replace('[STDOUT] '+g.TERMINAL+'\n','[STDOUT] '+g.ADMIT+'\n[STDOUT] '+g.TERMINAL+'\n')
        with self.assertRaises(ValueError):g.verify_graceful_serial(v,LIFECYCLE)
        v=vector().replace('[STDOUT] WING-ACCEPT clean-close pid=6\n','').replace('[STDOUT] [GUI-EXIT]','[STDOUT] WING-ACCEPT clean-close pid=6\n[STDOUT] [GUI-EXIT]')
        with self.assertRaises(ValueError):g.verify_graceful_serial(v,LIFECYCLE)

class GraceMarkers(unittest.TestCase):
    def test_every_original_marker_and_action_preserved(self):
        for mode,uri in [('local',old.LOCAL_URL),*old.PUBLIC.items()]:
            with self.subTest(mode=mode):
                m=old.manifest(mode,uri,0,pathlib.Path('/tmp/pure-host-no-guest'),(750,455)); snapshot=copy.deepcopy(m)
                n=g.extend_manifest(m);self.assertEqual(m,snapshot);self.assertEqual(m['run'],n['run']);self.assertEqual(n['required'][:len(m['required'])],m['required']);self.assertEqual(n['forbidden'][:len(m['forbidden'])],m['forbidden']);self.assertTrue(set(g.REQUIRED).issubset(n['required']));self.assertTrue(set(g.FORBIDDEN).issubset(n['forbidden']))

class GraceProducerBinding(unittest.TestCase):
    # Pure data-shape test only. These dictionaries are not written as
    # receipts, do not refer to an ELF path, and are never used for images.
    def fixture(self):
        roles={};image={'wing_commit':'0'*40,'roles':{}};prod=[]
        for key,label,n in (('ui','Wing',1),('web','Web',2),('network','Network',3)):
            sha=str(n)*64;mapsha=str(n+3)*64;roles[key]={'sha256':sha,'bytes':n,'link_receipt_sha256':mapsha,'link_map_bytes':n+10}
            image['roles'][key]={'sha256':sha,'bytes':n};prod.append({'role':label,'elf_sha256':sha,'elf_bytes':n,'map_sha256':mapsha,'map_bytes':n+10})
        build={'schema':'dunit-wing-static-selected-role-build-v1','profile':'selected-static-wing-wpe-native','os_commit':g.OS_COMMIT,'dwm_commit':g.DWM_COMMIT,'wing_commit':'0'*40,'roles':roles,'effective_source_patch_sha256':{str(i):p for i,p in enumerate(g.GRACE_SOURCE_PATCHES)},'actual_selected_rust_receipt_sha256':g.GRACE_RUST_RECEIPT_SHA}
        producer={'host_checker_os_commit':g.OS_COMMIT,'actual_link_exit':0,'stock_elf_checker_exit':0,'selected_1MiB_note_checker_exit':0,'actual_native_role_artifacts':prod,'actual_stage':{'manifest_sha256':g.GRACE_UI_STAGE_SHA,'effective_grace_patches':sorted(g.GRACE_SOURCE_PATCHES)}}
        return image,build,producer
    def test_exact_contract_shape(self):g.verify_producer_binding(*self.fixture())
    def test_deny_old_or_missing_effective_source_receipt(self):
        for field,value in [('os_commit','a'*40),('effective_source_patch_sha256',{}),('actual_selected_rust_receipt_sha256','a'*64)]:
            q,b,p=self.fixture();b[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):g.verify_producer_binding(q,b,p)
        for field,value in [('actual_stage',{}),('actual_link_exit',1),('stock_elf_checker_exit',1),('selected_1MiB_note_checker_exit',1),('host_checker_os_commit','a'*40)]:
            q,b,p=self.fixture();p[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):g.verify_producer_binding(q,b,p)
    def test_deny_artifact_and_map_mismatch(self):
        for field,value in [('elf_sha256','a'*64),('elf_bytes',999),('map_sha256','a'*64),('map_bytes',999),('role','Network')]:
            q,b,p=self.fixture();p['actual_native_role_artifacts'][0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):g.verify_producer_binding(q,b,p)

if __name__=='__main__':unittest.main()
