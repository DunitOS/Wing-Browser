"""Pure host schema/byte verifier tests. Synthetic bytes are not role/ISO receipts."""
import hashlib,importlib.util,io,json,pathlib,struct,sys,tempfile,unittest,runpy
ROOT=pathlib.Path(__file__).resolve().parents[1]
def mod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
s=mod('stage',ROOT/'tools/stage-media.py');p=mod('packed',ROOT/'tools/verify-packed.py')
class StageChecks(unittest.TestCase):
 def test_actual_small_assets_base_and_flags(self):
  b=s.base_inputs();self.assertEqual(b['base_files'],106);self.assertEqual(b['launcher_index'],0);self.assertEqual(b['owner']['app/init']['sha256'],s.PINS['app/init']);self.assertEqual(p.base_inputs()['kernel_sha256'],p.KERNEL_SHA)
  flags=s.cache_flags(s.PROFILE/'build/CMakeCache.txt');self.assertEqual(flags['ENABLE_VIDEO'],'ON');self.assertEqual(flags['DUNIT_GSTREAMER_STATIC_CPU'],'ON');self.assertEqual(flags['ENABLE_GPU_PROCESS'],'OFF')
 def test_never_stage_before_actual_final_receipt(self):
  with tempfile.TemporaryDirectory() as d:
   out=pathlib.Path(d)/'not-a-stage'
   with self.assertRaises(ValueError):s.stage(out,s.PROFILE/'actual-media-configure-receipt.json')
   self.assertFalse(out.exists())
 def test_paths_and_hashes_fail_closed(self):
  self.assertTrue(s.safe_rel('system/libexec/a'));self.assertFalse(any(s.safe_rel(x) for x in ('','/a','../a','a/../b','a//b','a/.','.',None)))
  with tempfile.TemporaryDirectory() as d:
   q=pathlib.Path(d)/'ordinary';q.write_bytes(b'host data');rec={'path':str(q),**s.info(q)}
   self.assertEqual(s.exact_artifact(rec,expected=q),q)
   with self.assertRaises(ValueError):s.exact_artifact(dict(rec,sha256='0'*64),expected=q)
   with self.assertRaises(ValueError):s.exact_artifact(dict(rec,bytes=999),expected=q)
   with self.assertRaises(ValueError):s.exact_artifact(rec,under=pathlib.Path(d)/'other')
   link=pathlib.Path(d)/'link';link.symlink_to(q)
   with self.assertRaises(ValueError):s.file_tree(pathlib.Path(d))
 def test_canonical_algorithm_matches_exact_old_source(self):
  with tempfile.TemporaryDirectory() as d:
   q=pathlib.Path(d);(q/'a').write_bytes(b'known host bytes');(q/'a').chmod(0o755);(q/'b').symlink_to('a')
   original=s.BASE/'work/Wing-Browser/wing/engine/native-platform/wpe-selected-graceful-close/verify-final-source.py'
   self.assertEqual(s.canonical_tree(q),runpy.run_path(str(original))['canonical'](q))
 def test_flag_negative(self):
  with tempfile.TemporaryDirectory() as d:
   q=pathlib.Path(d)/'cache';lines=[f'{k}:BOOL={v}' for k,v in {**{k:'ON' for k in s.FLAG_ON},**{k:'OFF' for k in s.FLAG_OFF}}.items()];lines += [f'CMAKE_HOME_DIRECTORY:INTERNAL={s.PROFILE}/source',f'CMAKE_TOOLCHAIN_FILE:FILEPATH={s.PROFILE}/target-media-shared.cmake'];text='\n'.join(lines)+'\n';q.write_text(text);self.assertEqual(s.cache_flags(q)['ENABLE_VIDEO'],'ON')
   for old,new in (('ENABLE_VIDEO:BOOL=ON','ENABLE_VIDEO:BOOL=OFF'),('ENABLE_GPU_PROCESS:BOOL=OFF','ENABLE_GPU_PROCESS:BOOL=ON'),('DUNIT_GSTREAMER_STATIC_CPU:BOOL=ON','DUNIT_GSTREAMER_STATIC_CPU:BOOL=OFF')):
    q.write_text(text.replace(old,new));self.assertRaises(ValueError,s.cache_flags,q)

def make_archive(files):
 b=bytearray(b'DUNITRD1'+struct.pack('<I',len(files)))
 for name,data in files:
  n=name.encode();b+=struct.pack('<II',len(n),len(data))+n+data
 return bytes(b)
def parse(data):return p.archive_entries(p.Region(io.BytesIO(data),0,len(data)))
class PackedChecks(unittest.TestCase):
 def test_streaming_archive_exact(self):
  files=[('/app/init',b'host small'),('/assets/foo',b'\0'*1200000)];raw=make_archive(files);entries,stamp=parse(raw)
  self.assertEqual(stamp,{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()});self.assertEqual(entries,{n:{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in files})
 def test_archive_invalid(self):
  raw=make_archive([('/app/file',b'x')]);cases=[raw[:-1],raw+b'x',make_archive([('/a',b'x'),('/a',b'y')]),make_archive([('/../a',b'x')]),make_archive([('relative',b'x')]),make_archive([('/a//b',b'x')])]
  for x in cases:
   with self.subTest(case=x[:30]),self.assertRaises(ValueError):parse(x)
 def test_actual_extent_shape_pure_vector(self):
  lines=[f"File data lba: 0 , {10+i*20} , 1 , 2048 , '{name}'" for i,name in enumerate(p.LIMITS)];report='\n'.join(lines);loc=p.extents(report,2048*120);self.assertEqual(set(loc),set(p.LIMITS))
  for bad in (report+'\n'+lines[0],report.replace('0 , 10','1 , 10'),report.replace('0 , 30','0 , 10'),report.replace('1 , 2048','2 , 2048'),report+"\nFile data lba: 0 , 110 , 1 , 1 , '/other/limine.conf'"):
   with self.subTest(case=bad[-80:]),self.assertRaises(ValueError):p.extents(bad,2048*120)
if __name__=='__main__':unittest.main()
