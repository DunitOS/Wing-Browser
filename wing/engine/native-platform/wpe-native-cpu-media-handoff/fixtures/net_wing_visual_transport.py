"""One isolated E1000 HTTP content peer for native Wing acceptance.

This is not a renderer, proxy, DNS authority or Internet path. It serves only
an exact bounded developer HTML file and one same-origin JS fetch resource.
Reuse the official peer's Ethernet/TCP frame encoding; strict HTTP and final
TCP acknowledgement counts, and drain to remote EOF on QEMU shutdown.
"""
from __future__ import annotations

import hashlib
import socket
import struct
from pathlib import Path
from threading import Event

from net_http_transport import HTTP_HOST, HTTP_PORT, GUEST, MSS, host_tcp_http
from net_dhcp_transport import ARP, BROADCAST_MAC, IPV4
from net_dns_transport import parse_tcp
from net_live_transport import ACK, FIN, PSH, SYN, advance
from net_static_transport import arp, ethernet
from net_test_transport import EthernetPeer, GUEST_MAC, HOST_MAC

RST = 0x04
DOCUMENT = "/wing-local.html"
RESOURCE = "/wing-resource.txt"
RESOURCE_BYTES = b"WING_NATIVE_RESOURCE_OK\n"
STATIC_PROBES = tuple(ethernet(BROADCAST_MAC, GUEST_MAC, ARP,
    arp(1, GUEST_MAC, src, bytes(6), GUEST)) for src in (bytes(4), GUEST))
HTTP_ARP = ethernet(BROADCAST_MAC, GUEST_MAC, ARP,
    arp(1, GUEST_MAC, GUEST, bytes(6), HTTP_HOST))


def need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def parse_request(buf: bytearray) -> str | None:
    need(len(buf) <= 16384, "oversize Wing HTTP request")
    end = buf.find(b"\r\n\r\n")
    if end < 0:
        return None
    need(end + 4 == len(buf), "unexpected request body or pipelined Wing HTTP request")
    lines=buf[:end].decode("ascii", errors="strict").split("\r\n")
    fields=lines[0].split(" ")
    need(len(fields)==3 and fields[0]=="GET" and fields[2] in {"HTTP/1.1","HTTP/1.0"},"non-GET/direct HTTP request")
    path=fields[1]
    need(path in {DOCUMENT,RESOURCE,"/favicon.ico"},"unauthorized Wing fixture target")
    headers={}
    for line in lines[1:]:
        name, sep, value=line.partition(":")
        need(bool(sep and name and not name[0].isspace()),"invalid HTTP header")
        name=name.lower(); value=value.strip()
        need(not any(ord(c)<32 or ord(c)==127 for c in value),"invalid HTTP field")
        need(name not in {"proxy-authorization","proxy-connection","transfer-encoding"},"proxy/transfer body forbidden")
        if name in {"host","content-length"}:
            need(name not in headers,"duplicate HTTP identity/body length")
            headers[name]=value
    need(headers.get("host") in {"192.0.2.2","192.0.2.2:80"} and headers.get("content-length","0")=="0","unexpected HTTP host/body")
    buf.clear()
    return path


class Observation:
    def __init__(self, html: bytes, html_sha: str, expected: int):
        need(expected in {1,2},"one headless or two interactive document requests only")
        need(0<len(html)<=32768 and hashlib.sha256(html).hexdigest()==html_sha,"changed or oversize Wing HTML")
        self.html=html; self.html_sha=html_sha; self.expected=expected
        self.link=False
        self.requests={DOCUMENT:0,RESOURCE:0,"/favicon.ico":0}
        self.replies={name:0 for name in self.requests}
    def response(self,path:str)->bytes:
        self.requests[path]+=1
        need(self.requests[path] <= (self.expected*2 if path=="/favicon.ico" else self.expected), "unexpected duplicate page/resource request")
        if path==DOCUMENT:
            status="200 OK"; ctype="text/html; charset=utf-8"; body=self.html
        elif path==RESOURCE:
            need(self.requests[DOCUMENT]>=self.requests[RESOURCE],"resource fetched before actual document request")
            status="200 OK"; ctype="text/plain; charset=utf-8"; body=RESOURCE_BYTES
        elif path=="/favicon.ico":
            status="204 No Content"; ctype="image/x-icon"; body=b""
        else: raise ValueError("unexpected fixture path")
        return (f"HTTP/1.1 {status}\r\nContent-Type: {ctype}\r\nContent-Length: {len(body)}\r\nCache-Control: no-store\r\nConnection: close\r\nX-Content-Type-Options: nosniff\r\n\r\n".encode("ascii")+body)
    def acked(self,path:str)->None:
        self.replies[path]+=1
        need(self.replies[path]<=self.requests[path],"duplicate completed response")
    def complete(self)->bool:
        return (self.link and self.requests[DOCUMENT]==self.replies[DOCUMENT]==self.expected
            and self.requests[RESOURCE]==self.replies[RESOURCE]==self.expected)
    def verify(self)->dict:
        need(self.complete() and self.requests==self.replies,"incomplete acknowledged page/resource responses")
        return {"native_guest_static_probe":self.link,"local_http_document_requests":self.requests[DOCUMENT],"local_http_document_acked_replies":self.replies[DOCUMENT],"same_origin_resource_requests":self.requests[RESOURCE],"same_origin_resource_acked_replies":self.replies[RESOURCE],"favicon_requests":self.requests["/favicon.ico"],"html_sha256":self.html_sha,"resource_sha256":hashlib.sha256(RESOURCE_BYTES).hexdigest()}


class NetWingVisualPeer(EthernetPeer):
    def __init__(self,workdir:Path,html:Path,html_sha:str,expected:int):
        super().__init__(workdir)
        need(html.is_file() and not html.is_symlink() and html.stat().st_size<=32768,"invalid controlled HTML input")
        self.observation=Observation(html.read_bytes(),html_sha,expected)
        self._done=Event(); self._drained=Event()
    max_frames=None
    parse_request=staticmethod(parse_request)
    def _on_ack(self,connection,sport,c,frame,ack):
        pass
    def _begin_reply(self,connection,sport,c,reply,frame,ack):
        for offset in range(0,len(reply),MSS):
            part=reply[offset:offset+MSS]; last=offset+len(part)==len(reply)
            self._send(connection,host_tcp_http(sport,c["send"],c["recv"],PSH|ACK|(FIN if last else 0),part))
            c["send"]=advance(c["send"],len(part)+int(last))
    def wait_complete(self,timeout:float)->bool:
        return self._done.wait(timeout) and self.observation.complete() and not self.errors
    def wait_drained(self,timeout:float)->bool:
        return self._drained.wait(timeout)
    def _exchange(self,connection:socket.socket)->None:
        conns={}; next_isn=0x70000001
        try:
            while not self._stop.is_set():
                head=self._read(connection,4)
                if head is None:
                    if not self._stop.is_set(): self._drained.set()
                    return
                length,=struct.unpack("!I",head)
                need(60<=length<=1514,"invalid Wing Ethernet frame length")
                frame=self._read(connection,length)
                need(frame is not None,"truncated Wing Ethernet frame")
                self._packets+=1; self._bytes+=length
                need(self.max_frames is None or self._packets<=self.max_frames,"fixture frame budget")
                eth=frame[12:14]
                if eth==ARP:
                    if frame in STATIC_PROBES:
                        self.observation.link=True; continue
                    need(frame==HTTP_ARP,"unexpected ARP destination on isolated Wing link")
                    self._send(connection,ethernet(GUEST_MAC,HOST_MAC,ARP,arp(2,HOST_MAC,HTTP_HOST,GUEST_MAC,GUEST)))
                    continue
                need(eth==IPV4 and frame[23]==6,"non-TCP traffic on isolated Wing content link (no DNS/public route)")
                dst,sport,dport,seq,ack,flags,data=parse_tcp(frame)
                need(dst==HTTP_HOST and dport==HTTP_PORT,"unauthorized TCP destination")
                if flags&SYN:
                    need(not data and not(flags&(ACK|FIN|RST)) and ack==0,"noncanonical SYN on fixture")
                    old=conns.get(sport)
                    if old is not None:
                        if old["client_isn"]==seq and not old.get("path"):
                            self._send(connection,host_tcp_http(sport,old["isn"],old["recv"],SYN|ACK)); continue
                        need(old["acknowledged"] and old["client_fin"] and old["client_isn"]!=seq,"unretired TCP flow cannot reuse port")
                        conns.pop(sport)
                    need(len(conns)<16 and next_isn<0x70110001,"too many fixture connections")
                    isn=next_isn; next_isn+=0x10000
                    c={"client_isn":seq,"isn":isn,"recv":advance(seq,1),"send":advance(isn,1),"buf":bytearray(),"path":None,"established":False,"acknowledged":False,"client_fin":False}
                    conns[sport]=c
                    self._send(connection,host_tcp_http(sport,isn,c["recv"],SYN|ACK)); continue
                c=conns.get(sport)
                need(c is not None,"unowned TCP flow on isolated fixture")
                if flags&RST:
                    need(c["path"] is None or c["acknowledged"],"RST before complete fixture reply ACK")
                    conns.pop(sport); continue
                need(flags&ACK and c["isn"]+1<=ack<=c["send"],"invalid TCP ACK for owned reply")
                if not c["established"]:
                    need(seq==c["recv"] and ack==c["send"],"missing actual exact TCP handshake acknowledgment")
                    c["established"]=True
                self._on_ack(connection,sport,c,frame,ack)
                if c["path"] is not None and c.get("finished",True) and ack==c["send"] and not c["acknowledged"]:
                    need(seq==c["recv"] or (c["client_fin"] and advance(seq,1)==c["recv"]),"final reply ACK has unexpected guest sequence")
                    c["acknowledged"]=True; self.observation.acked(c["path"])
                    if self.observation.complete(): self._done.set()
                if data:
                    # Guest ISN arithmetic wraps, unlike our small controlled
                    # host reply sequence range. Accept wholly old retransmit
                    # only; overlaps or new out-of-order bytes fail closed.
                    if ((c["recv"]-advance(seq,len(data)))&0xffffffff)<0x80000000:
                        self._send(connection,host_tcp_http(sport,c["send"],c["recv"],ACK))
                    else:
                        need(seq==c["recv"] and c["path"] is None,"unexpected out-of-order/additional HTTP data")
                        c["recv"]=advance(seq,len(data)); c["buf"].extend(data)
                        self._send(connection,host_tcp_http(sport,c["send"],c["recv"],ACK))
                        path=self.parse_request(c["buf"])
                        if path is not None:
                            c["path"]=path
                            reply=self.observation.response(path)
                            self._begin_reply(connection,sport,c,reply,frame,ack)
                if flags&FIN:
                    if not c["client_fin"]:
                        need(advance(seq,len(data))==c["recv"] and c["path"] is not None,"premature/out-of-order FIN")
                        c["recv"]=advance(c["recv"],1); c["client_fin"]=True
                    self._send(connection,host_tcp_http(sport,c["send"],c["recv"],ACK))
                    # Keep flow record until stream EOF so harmless duplicate
                    # FIN/ACK is recognized. Total fixture flows are bounded.
        finally:
            self._done.set()
    def _finish_exchange(self)->dict:
        drained=self._drained.is_set()
        if not drained: self.errors.append("isolated Wing content link did not drain to clean EOF")
        try: return {**self.observation.verify(),"stream_drained":drained}
        except ValueError as error:
            self.errors.append(str(error)); return {"stream_drained":drained,"requests":self.observation.requests,"replies":self.observation.replies}
