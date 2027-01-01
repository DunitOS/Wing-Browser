"""Synthetic host vectors only. No native runtime receipts or guest output."""
import importlib.util, pathlib, sys, tempfile, unittest, copy
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('owner_gate', ROOT/'tools/media-owner-gate.py');gmod=importlib.util.module_from_spec(spec);spec.loader.exec_module(gmod)
a=gmod.guard();g=a.original.grace
sys.path.insert(0,str(gmod.GUARD))
from test_wing_graceful_gate import vector, LIFECYCLE
SPAWN='[INIT] WING-COHORT: two actual auxiliary children started; scope=2 delivered only to NetworkProcess role'
def stdout(s):return '[STDOUT] '+s+'\n'
def v():
    s=vector();s=s.replace(stdout(SPAWN),stdout(gmod.AUDIO_START)+stdout(SPAWN));s=s.replace(stdout(g.TERMINAL),'[PROCESS-RUN] exited pid=9 code=0\n[WAIT] pid=9 kind=0 code=0\n'+stdout(gmod.AUDIO_REAP)+stdout(g.TERMINAL));return s
class OwnerGrace(unittest.TestCase):
    def verify(self,s):return gmod.verify_media_grace(s,LIFECYCLE,g)
    def test_exact_three_waits(self):
        r=self.verify(v());self.assertEqual(r['actual_auxiliary_wait_pids_unordered'],[7,8,9]);self.assertEqual(r['actual_audio_wait'],{'kind':0,'code':0});self.assertTrue(r['actual_fixed_audio_startup_handoff']);self.assertNotIn('actual_audio_pid',r)
        with self.assertRaises(ValueError):g.verify_graceful_serial(v(),LIFECYCLE)
        with self.assertRaises(ValueError):self.verify(vector())
    def test_missing_duplicate_or_malformed_audio_markers(self):
        for marker in (gmod.AUDIO_START,gmod.AUDIO_REAP):
            for s in (v().replace(marker,'not observed'),v()+stdout(marker),v().replace(marker,marker+' invalid suffix')):
                with self.subTest(marker=marker),self.assertRaises(ValueError):self.verify(s)
    def test_audio_wait_exit_failure_duplicate_and_unknown(self):
        for old,new in (('[WAIT] pid=9 kind=0 code=0','[WAIT] pid=9 kind=0 code=1'),('[PROCESS-RUN] exited pid=9 code=0','[PROCESS-RUN] exited pid=9 code=-9'),('[WAIT] pid=9 kind=0 code=0','[WAIT] pid=8 kind=0 code=0'),('[WAIT] pid=9 kind=0 code=0','[WAIT] pid=6 kind=0 code=0'),('[WAIT] pid=9 kind=0 code=0','[WAIT] pid=10 kind=0 code=0'),('[WAIT] pid=9 kind=0 code=0','[WAIT] pid=9 kind=0 code=0\n[WAIT] pid=10 kind=0 code=0'),(gmod.AUDIO_REAP,gmod.AUDIO_PREFIX+'kind=6 code=-6')):
            with self.subTest(change=new),self.assertRaises(ValueError):self.verify(v().replace(old,new))
    def test_owner_order_and_old_return_boundary(self):
        s=v().replace(stdout(gmod.AUDIO_START),'').replace(stdout(SPAWN),stdout(SPAWN)+stdout(gmod.AUDIO_START))
        with self.assertRaises(ValueError):self.verify(s)
        s=v().replace(stdout(gmod.AUDIO_REAP),'').replace(stdout(g.ROLE_REAP+'Web kind=0 code=0'),stdout(gmod.AUDIO_REAP)+stdout(g.ROLE_REAP+'Web kind=0 code=0'))
        with self.assertRaises(ValueError):self.verify(s)
        s=v().replace('[WAIT] pid=9 kind=0 code=0\n','').replace(stdout(g.TERMINAL),stdout(g.TERMINAL)+'[WAIT] pid=9 kind=0 code=0\n')
        with self.assertRaises(ValueError):self.verify(s)
        s=v().replace(stdout(g.NET_RETURN),'').replace('[PROCESS-RUN] exited pid=9 code=0\n',stdout(g.NET_RETURN)+'[PROCESS-RUN] exited pid=9 code=0\n')
        with self.assertRaises(ValueError):self.verify(s)
    def test_forbidden_old_and_new(self):
        for bad in (*g.FORBIDDEN,*gmod.AUDIO_FORBIDDEN):
            with self.subTest(bad=bad),self.assertRaises(ValueError):self.verify(v()+stdout(bad))
    def test_original_actions_and_markers_exact_additive(self):
        out=pathlib.Path('/tmp/pure-host-only-no-guest');m=gmod.media.plan(a.original,out,0);clone=copy.deepcopy(m);n=gmod.media.plan(a,out,0)
        self.assertEqual(m,clone);self.assertEqual(n['run'],m['run']);self.assertEqual(n['required'][:len(m['required'])],m['required']);self.assertEqual(n['forbidden'][:len(m['forbidden'])],m['forbidden']);self.assertTrue(set(gmod.AUDIO_REQUIRED).issubset(n['required']));self.assertTrue(set(gmod.AUDIO_FORBIDDEN).issubset(n['forbidden']))
if __name__=='__main__':unittest.main()
