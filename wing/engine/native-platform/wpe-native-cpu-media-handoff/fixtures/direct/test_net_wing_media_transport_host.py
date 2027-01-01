"""Host regressions only, including an actual framed TCP exchange (no guest)."""
import socket,struct,tempfile,unittest
from pathlib import Path
from net_wing_media_transport import *
from net_wing_visual_transport import STATIC_PROBES,HTTP_ARP
from test_net_wing_visual_transport_host import host_tcp,request
from test_net_socket_transport import send,receive
from net_live_transport import ACK,SYN,PSH,FIN
from net_test_transport import checksum
from net_live_transport import pseudo
from net_http_transport import GUEST,HTTP_HOST
from net_static_transport import ethernet
from net_dhcp_transport import IPV4,ipv4

def raw(path,rng=None):
    req=request(path)
    return req if rng is None else req.replace(b"Connection:",b"Range: "+rng.encode()+b"\r\nConnection:")

def win_tcp(port,seq,ack,flags,data=b"",wnd=997):
    seg=struct.pack("!HHIIBBHHH",port,80,seq,ack,0x50,flags,wnd,0,0)+data
    ck=checksum(pseudo(GUEST,HTTP_HOST,6,len(seg))+seg)
    from net_test_transport import HOST_MAC,GUEST_MAC
    return ethernet(HOST_MAC,GUEST_MAC,IPV4,ipv4(6,GUEST,HTTP_HOST,seg[:16]+struct.pack("!H",ck)+seg[18:]))

class MediaTests(unittest.TestCase):
    def setUp(self):
        self.src=pinned_files(Path(__file__).parent/"wing_media_fixture")
    def test_fragment_range_and_fail_closed(self):
        b=bytearray(raw(VID,"bytes=10-20")); end=b[-2:];del b[-2:]
        self.assertIsNone(parse(b));b+=end;self.assertEqual(parse(b),Request(VID,(10,20)))
        for v in [raw('/etc/passwd'),raw('/%69ndex.html'),raw('http://other/index.html'),raw(JS,'bytes=0-'),
                  raw(VID,'bytes=-500'),raw(VID,'bytes=3-1'),raw(VID,'bytes=0-2,4-'),raw(INDEX)+b'x',
                  raw(INDEX).replace(b'192.0.2.2',b'other'),raw(INDEX).replace(b'Host:',b'Bad : nope\r\nHost:'),
                  raw(INDEX).replace(b'Connection:',b'Transfer-Encoding: chunked\r\nConnection:'),
                  raw(VID,'bytes=0-').replace(b'Connection:',b'Range: bytes=0-\r\nConnection:'),b'x'*16385]:
            with self.subTest(v=v[:60]),self.assertRaises(ValueError):parse(bytearray(v))
    def test_missing_bytes_and_budgets(self):
        o=MediaObservation(self.src)
        with self.assertRaises(ValueError):o.response(Request(VID))
        for r in [Request(INDEX),Request(JS),Request(VID,(0,7)),Request(VID,(9,None))]:o.response(r);o.acked(r)
        o.link=True;self.assertFalse(o.complete())
        with self.assertRaises(ValueError):o.verify()
        with self.assertRaises(ValueError):o.response(Request(VID,(999999,None)))
        r=Request(VID,(8,8));self.assertTrue(o.response(r).endswith(self.src[VID][8:9]));o.acked(r)
        self.assertFalse(o.complete())
        for r in [Request(INDEX),Request(JS)]:o.response(r);o.acked(r)
        self.assertTrue(o.complete())
        with self.assertRaises(ValueError):o.response(Request(INDEX))
        with self.assertRaises(ValueError):o.acked(Request(VID,(1,1)))
        r=Request(VID,(8,8))
        for _ in range(5):o.response(r)
        with self.assertRaises(ValueError):o.response(r)
    def test_changed_file_and_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            for k,v in self.src.items():(d/k[1:]).write_bytes(v)
            (d/'check.js').write_bytes(b"x")
            with self.assertRaises(ValueError):pinned_files(d)
            (d/'check.js').unlink();(d/'check.js').symlink_to('index.html')
            with self.assertRaises(OSError):pinned_files(d)
    def test_real_wire(self):
        with tempfile.TemporaryDirectory() as d:
            peer=NetWingMediaPeer(Path(d));peer.start();c=None
            try:
                host,port=peer.endpoint.rsplit(':',1)
                c=socket.create_connection((host,int(port)),timeout=3);c.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
                send(c,STATIC_PROBES[0]);send(c,HTTP_ARP);receive(c)
                def exchange(i,path,rng=None):
                    sport=49500+i;g=0xffffffec;send(c,win_tcp(sport,g,0,SYN))
                    h,g,f,_=host_tcp(receive(c));self.assertEqual(f,SYN|ACK);h+=1;send(c,win_tcp(sport,g,h,ACK))
                    b=raw(path,rng);send(c,win_tcp(sport,g,h,ACK|PSH,b,wnd=0));g=(g+len(b))&0xffffffff
                    self.assertEqual(host_tcp(receive(c)),(h,g,ACK,b""))
                    send(c,win_tcp(sport,g,h,ACK,wnd=997))
                    reply=bytearray()
                    while True:
                        s,a,f,payload=host_tcp(receive(c));self.assertEqual((s,a),(h,g));self.assertLessEqual(len(payload),997)
                        reply.extend(payload);h+=len(payload)+bool(f&FIN)
                        send(c,win_tcp(sport,g,h,ACK|(FIN if f&FIN else 0)))
                        if f&FIN:break
                    self.assertEqual(host_tcp(receive(c)),(h,(g+1)&0xffffffff,ACK,b""))
                    return bytes(reply).split(b"\r\n\r\n",1)
                self.assertEqual(exchange(0,INDEX)[1],self.src[INDEX]);self.assertEqual(exchange(1,JS)[1],self.src[JS])
                head,body=exchange(2,VID,'bytes=0-49999')
                self.assertIn(b'206 Partial Content',head);self.assertIn(b'Content-Range: bytes 0-49999/119287',head)
                self.assertEqual(body,self.src[VID][:50000]);self.assertFalse(peer.observation.complete())
                self.assertEqual(exchange(3,VID,'bytes=50000-')[1],self.src[VID][50000:])
                self.assertFalse(peer.observation.complete());exchange(4,INDEX);exchange(5,JS)
                self.assertTrue(peer.wait_complete(3));c.shutdown(socket.SHUT_WR);self.assertTrue(peer.wait_drained(3))
                result=peer.stop();self.assertTrue(result['ok'],result);self.assertEqual(result['acked_video_intervals_exclusive'],[(0,50000),(50000,119287)])
            finally:
                if c:c.close()
                peer.stop()

if __name__=="__main__":unittest.main()
