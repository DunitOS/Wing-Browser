import hashlib
from pathlib import Path
import tempfile
import unittest
from media_prefix_coverage import coverage

class CoverageTest(unittest.TestCase):
    def test_exact_or_conflict_never_substituted(self):
        with tempfile.TemporaryDirectory() as td:
            a,b=(Path(td)/x for x in ('a','b'));a.mkdir();b.mkdir()
            (a/'lib').write_bytes(b'correct'); (b/'lib').write_bytes(b'wrong!!')
            inv={name:{'bytes':7,'sha256':hashlib.sha256(b'correct').hexdigest()} for name in ('lib','missing')}
            r=coverage(inv,[('prior',b),('rebuilt',a)])
            self.assertEqual(r['counts'],dict(exact=1,mismatch=0,absent=1))
            self.assertEqual(r['paths']['lib']['match_sources'],['rebuilt'])
            self.assertEqual(r['paths']['lib']['nonmatching_sources'][0]['source'],'prior')
            r=coverage(inv,[('prior',b)])
            self.assertEqual(r['counts'],dict(exact=0,mismatch=1,absent=1))
    def test_symlinks_refused_even_for_matching_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);a=t/'a';real=t/'real';a.mkdir();real.mkdir()
            (real/'h').write_bytes(b'abc');(a/'s').symlink_to(real,target_is_directory=True)
            (a/'h').symlink_to(real/'h')
            inv={x:{'bytes':3,'sha256':hashlib.sha256(b'abc').hexdigest()} for x in ('s/h','h')}
            r=coverage(inv,[('input',a)])
            self.assertEqual(r['counts'],dict(exact=0,mismatch=2,absent=0))
if __name__=='__main__': unittest.main()
