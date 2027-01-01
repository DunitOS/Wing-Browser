"""Host-only protocol checks; these are not guest/WebKit/HTTP runtime proof."""
import hashlib
from pathlib import Path
import socket
import struct
import tempfile
import unittest

from net_dhcp_transport import IPV4, ipv4
from net_live_transport import ACK, FIN, PSH, SYN, advance, pseudo
from net_static_transport import ethernet
from net_test_transport import GUEST_MAC, HOST_MAC, checksum
from net_wing_visual_transport import (NetWingVisualPeer, Observation,
    parse_request, DOCUMENT, RESOURCE, RESOURCE_BYTES, GUEST, HTTP_HOST, HTTP_PORT, STATIC_PROBES, HTTP_ARP)
from test_net_socket_transport import send,receive


def guest_tcp(sport,seq,ack,flags,data=b""):
    hdr=struct.pack("!HHIIBBHHH",sport,HTTP_PORT,seq,ack,0x50,flags,16384,0,0)+data
    ck=checksum(pseudo(GUEST,HTTP_HOST,6,len(hdr))+hdr)
    return ethernet(HOST_MAC,GUEST_MAC,IPV4,ipv4(6,GUEST,HTTP_HOST,hdr[:16]+struct.pack("!H",ck)+hdr[18:]))


def host_tcp(frame):
    assert frame[:14]==GUEST_MAC+HOST_MAC+IPV4 and frame[26:34]==HTTP_HOST+GUEST
    total=int.from_bytes(frame[16:18],"big")
    segment=frame[34:14+total]
    assert checksum(pseudo(HTTP_HOST,GUEST,6,len(segment))+segment)==0
    _,_,seq,ack,off,flags,_,_,_=struct.unpack("!HHIIBBHHH",segment[:20])
    return seq,ack,flags,segment[(off>>4)*4:]


def request(path):
    return f"GET {path} HTTP/1.1\r\nHost: 192.0.2.2\r\nConnection: close\r\n\r\n".encode()

class PureChecks(unittest.TestCase):
    def test_fragment_and_exact_path(self):
        data=bytearray(request(DOCUMENT)[:12]);self.assertIsNone(parse_request(data))
        data.extend(request(DOCUMENT)[12:]);self.assertEqual(parse_request(data),DOCUMENT);self.assertEqual(data,b"")
    def test_path_proxy_body_header_negatives(self):
        for raw in (request("https://www.youtube.com/"),request("/other"),request(DOCUMENT)+b"x",
                    request(DOCUMENT).replace(b"192.0.2.2",b"google.com"),
                    request(DOCUMENT).replace(b"Host:",b"Proxy-Authorization:"),
                    request(DOCUMENT).replace(b"Connection: close",b"Content-Length: 1"),
                    request(DOCUMENT).replace(b"Connection: close",b"Host: 192.0.2.2")):
            with self.subTest(raw=raw),self.assertRaises(ValueError):parse_request(bytearray(raw))
    def test_content_pin_and_exact_count(self):
        html=b"<html>host-only input</html>";h=hashlib.sha256(html).hexdigest()
        with self.assertRaises(ValueError):Observation(html,"0"*64,1)
        o=Observation(html,h,1)
        with self.assertRaises(ValueError):o.response(RESOURCE)
        o=Observation(html,h,1);o.link=True
        self.assertTrue(o.response(DOCUMENT).endswith(html))
        self.assertTrue(o.response(RESOURCE).endswith(RESOURCE_BYTES))
        self.assertFalse(o.complete());o.acked(DOCUMENT);o.acked(RESOURCE);self.assertTrue(o.complete())
        with self.assertRaises(ValueError):o.response(DOCUMENT)

class RealHostLink(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.html=b"<html>"+b"x"*1900+b"</html>"
        self.path=self.root/"page.html";self.path.write_bytes(self.html)
        self.p=NetWingVisualPeer(self.root,self.path,hashlib.sha256(self.html).hexdigest(),1)
        self.p.start()
        self.c=socket.create_connection(tuple([self.p.endpoint.split(":")[0],int(self.p.endpoint.split(":")[1])]),timeout=3)
    def tearDown(self):
        self.c.close();self.p.stop();self.temp.cleanup()
    def flow(self,sport,path,seq):
        send(self.c,guest_tcp(sport,seq,0,SYN));s,g,flags,_=host_tcp(receive(self.c))
        self.assertEqual(flags,SYN|ACK);self.assertEqual(g,advance(seq,1));h=advance(s,1)
        send(self.c,guest_tcp(sport,g,h,ACK))
        raw=request(path);parts=[raw[:9],raw[9:]]
        for part in parts:
            send(self.c,guest_tcp(sport,g,h,ACK|PSH,part));g=advance(g,len(part))
            self.assertEqual(host_tcp(receive(self.c)),(h,g,ACK,b""))
        body=b""
        while True:
            s,a,flags,data=host_tcp(receive(self.c));self.assertEqual((s,a),(h,g));body+=data
            h=advance(h,len(data)+bool(flags&FIN))
            if flags&FIN:break
        send(self.c,guest_tcp(sport,g,h,ACK|FIN));g=advance(g,1)
        self.assertEqual(host_tcp(receive(self.c)),(h,g,ACK,b""))
        return body
    def test_real_host_framed_content_and_final_ack_wrap(self):
        send(self.c,STATIC_PROBES[0]);send(self.c,STATIC_PROBES[1]);send(self.c,HTTP_ARP);receive(self.c)
        self.assertTrue(self.flow(49152,DOCUMENT,0xfffffff0).endswith(self.html))
        self.assertTrue(self.flow(49153,RESOURCE,0xabcdef00).endswith(RESOURCE_BYTES))
        self.assertTrue(self.p.wait_complete(3))
        self.c.shutdown(socket.SHUT_WR);self.assertTrue(self.p.wait_drained(3))
        result=self.p.stop();self.assertTrue(result["ok"],result["errors"])
        self.assertEqual(result["local_http_document_acked_replies"],1)
        self.assertEqual(result["same_origin_resource_acked_replies"],1)
    def test_wrong_ack_fails_closed(self):
        send(self.c,STATIC_PROBES[0]);send(self.c,guest_tcp(49152,100,0,SYN))
        s,g,_,_=host_tcp(receive(self.c));send(self.c,guest_tcp(49152,g,s+2,ACK))
        self.assertFalse(self.p.wait_complete(3))
        self.c.close();self.assertFalse(self.p.stop()["ok"])

if __name__=="__main__":unittest.main()
