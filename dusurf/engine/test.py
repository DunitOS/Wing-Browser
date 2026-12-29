"""Integration check for a local WPE process. No Internet connection required."""
import http.client
import struct
import zlib
import time
import unittest

def request(command):
    conn = http.client.HTTPConnection('127.0.0.1',19761,timeout=10)
    try:
        conn.request('POST','/view',command,{'Content-Type':'application/x-dusurf'})
        r=conn.getresponse()
        data=r.read()
        if r.status!=200:
            return r.status,None,None
        magic,_,a,b=struct.unpack('<4sIHH',data[:12])
        assert magic==b'DSW1'
        pixels=zlib.decompress(data[12+a+b:])
        assert len(pixels)==1024*512*4
        return r.status,data[12+a:12+a+b].decode(),pixels
    finally:
        conn.close()

class TestWPE(unittest.TestCase):
    def test_interaction(self):
        self.assertEqual(request('open file:///')[0],400)
        request('open http://127.0.0.1:19762/')
        time.sleep(.8)
        _,day,first=request('poll 0')
        self.assertEqual(day,'Orbit • Color study')
        request('click 114 372')
        time.sleep(1)
        _,night,second=request('poll 0')
        self.assertEqual(night,'Orbit • Night')
        self.assertNotEqual(first,second)
        request('scroll -140 0')
        time.sleep(.5)
        self.assertNotEqual(second,request('poll 0')[2])

if __name__=='__main__':
    unittest.main()
