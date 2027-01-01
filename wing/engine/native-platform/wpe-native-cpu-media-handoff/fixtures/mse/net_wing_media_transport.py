"""One fixed E1000-origin media fixture. No sockets beyond the official local peer.
HTTP/TCP results describe acknowledged content only, never playback or EOS.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import stat
from threading import Event

from net_test_transport import EthernetPeer
from net_wing_visual_transport import NetWingVisualPeer, need
from net_http_transport import MSS, host_tcp_http
from net_live_transport import ACK, FIN, PSH

INDEX, JS, VID, ICON = "/index.html", "/check.js", "/fixture.webm", "/favicon.ico"
FILES = {
    INDEX: ("text/html; charset=utf-8", 4096,"71248a1c6e30f07b576df7f5069fee36f3435350b1f1775d3f2117236962d421"),
    JS: ("text/javascript; charset=utf-8", 16384,"64bd5afdc0752e194e3f9fff231c61155586a20770aa6aae0607fd0b52ff694e"),
    VID: ("video/webm", 131072,"b4d58e81e96ca0466f96d9549d815e1a599edec507675c004cffc80fd63e3080"),
}
FRAGMENTS=((0,591),(592,31712),(31713,64041),(64042,119286))
LIMITS = {INDEX:2,JS:2,VID:4,ICON:4}

def pinned_files(directory):
    # Only the three fixed operator-controlled regular files, never a request path.
    src={}
    root=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for path,(_,cap,digest) in FILES.items():
            fd=os.open(path[1:],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=root)
            with os.fdopen(fd,"rb") as file:
                st=os.fstat(file.fileno())
                need(stat.S_ISREG(st.st_mode) and 0<st.st_size<=cap,"invalid media fixture file")
                data=file.read(cap+1)
            need(0<len(data)<=cap and hashlib.sha256(data).hexdigest()==digest,"media fixture pin mismatch")
            src[path]=data
    finally:
        os.close(root)
    return src

@dataclass(frozen=True)
class Request:
    path: str
    span: tuple[int,int|None]|None = None

def parse(buf):
    need(len(buf)<=16384,"oversize media request")
    end=buf.find(b"\r\n\r\n")
    if end<0: return None
    need(end+4==len(buf),"body or pipelined media request")
    try: lines=bytes(buf[:end]).decode("ascii").split("\r\n")
    except UnicodeError as exc: raise ValueError("non-ASCII HTTP") from exc
    m=re.fullmatch(r"GET (/[^ ]+) HTTP/1\.[01]",lines[0])
    need(m and m[1] in LIMITS,"not an exact local media GET")
    path=m[1]; headers={}
    for line in lines[1:]:
        k,sep,v=line.partition(":")
        need(sep and re.fullmatch(r"[a-zA-Z0-9!#$%&'*+.^_`|~-]+",k),"invalid header field name")
        need(all(32<=ord(c)<=126 or c=="\t" for c in v),"invalid header field value")
        k=k.lower(); v=v.strip(" \t")
        need(k not in {"proxy-connection","proxy-authorization","transfer-encoding","expect"},"proxy/transfer unsupported")
        if k in {"host","content-length","range"}:
            need(k not in headers,"duplicate identity, length or range")
            headers[k]=v
    need(headers.get("host") in {"192.0.2.2","192.0.2.2:80"} and headers.get("content-length","0")=="0","wrong origin or body")
    span=None
    if "range" in headers:
        m=re.fullmatch(r"bytes=([0-9]{1,6})-([0-9]{1,6})?",headers["range"])
        need(path==VID and m,"unsupported byte range")
        span=(int(m[1]),int(m[2]) if m[2] else None)
        need(span[1] is None or span[0]<=span[1],"reversed range")
    buf.clear()
    return Request(path,span)

class MediaObservation:
    def __init__(self,src):
        self.src=src; self.link=False
        self.requests=dict.fromkeys(LIMITS,0); self.replies=self.requests.copy()
        self.pending={}; self.covered=[]; self.total=0
    def response(self,r):
        path=r.path
        need(path in LIMITS and self.requests[path]<LIMITS[path],"media HTTP request budget")
        need(path in {INDEX,ICON} or self.requests[INDEX]>=1,"media asset before index")
        need(path!=JS or self.requests[JS]<self.requests[INDEX],"script without a fresh page")
        if path==VID:
            need(self.requests[INDEX]==self.requests[JS]==1
                 and r.span==FRAGMENTS[self.requests[VID]],"unexpected MSE fragment/order")
        body=self.src.get(path,b""); n=len(body); lo=0; hi=n-1
        status="204 No Content" if path==ICON else "200 OK"; extra=""
        if path==VID:
            extra="Accept-Ranges: bytes\r\n"
            if r.span:
                lo,last=r.span; hi=n-1 if last is None else min(last,n-1)
                need(lo<=hi,"unsatisfiable fixture range")
                status="206 Partial Content";extra+=f"Content-Range: bytes {lo}-{hi}/{n}\r\n"
        self.total+=max(0,hi+1-lo)
        need(self.total<=4*len(self.src[VID])+32768,"media aggregate byte budget")
        self.requests[path]+=1; self.pending[r]=self.pending.get(r,0)+1
        ctype=FILES[path][0] if path!=ICON else "image/x-icon"
        payload=body[lo:hi+1]
        return (f"HTTP/1.1 {status}\r\nContent-Type: {ctype}\r\nContent-Length: {len(payload)}\r\n{extra}Cache-Control: no-store\r\nConnection: close\r\nX-Content-Type-Options: nosniff\r\n\r\n".encode()+payload)
    def acked(self,r):
        need(self.pending.get(r,0)>0,"unmatched ACKed media response")
        self.pending[r]-=1; self.replies[r.path]+=1
        if r.path==VID:
            n=len(self.src[VID]); lo,last=r.span or (0,None)
            end=n if last is None else min(last+1,n)
            self.covered.append((lo,end))
    def complete(self):
        cursor=0
        for lo,end in sorted(self.covered):
            if lo>cursor: break
            cursor=max(cursor,end)
        return bool(self.link and self.replies[INDEX]==self.replies[JS]==2
                    and self.requests==self.replies and self.replies[VID]==4 and self.covered==[(a,b+1) for a,b in FRAGMENTS] and cursor==len(self.src[VID]))
    def verify(self):
        need(self.complete(),"incomplete ACKed media byte coverage")
        return {"native_guest_static_probe":self.link,"requests":self.requests,"replies":self.replies,
            "acked_video_intervals_exclusive":self.covered,"fixture_sha256":{k:x[2] for k,x in FILES.items()},
            "offered_payload_bytes":self.total}

class NetWingMediaPeer(NetWingVisualPeer):
    max_frames=16000
    parse_request=staticmethod(parse)
    def __init__(self,workdir:Path):
        EthernetPeer.__init__(self,workdir)
        self.observation=MediaObservation(pinned_files(Path(__file__).parent/"wing_media_fixture"))
        self._done=Event(); self._drained=Event()
    def _begin_reply(self,connection,sport,c,reply,frame,ack):
        c.update(payload=reply,offset=0,finished=False)
        self._on_ack(connection,sport,c,frame,ack)
    def _on_ack(self,connection,sport,c,frame,ack):
        if not c.get("payload") or c.get("finished") or ack!=c["send"]: return
        # The peer did not negotiate window scaling. Keep at most one segment
        # outstanding and wait for an ACK/window update before sending more.
        tcp=14+(frame[14]&15)*4
        wnd=int.from_bytes(frame[tcp+14:tcp+16],"big")
        pos=c["offset"]; total=len(c["payload"]); send=min(wnd,MSS,total-pos)
        fin=(pos+send==total and wnd>send)
        if send==0 and not fin: return
        part=c["payload"][pos:pos+send]
        self._send(connection,host_tcp_http(sport,c["send"],c["recv"],ACK|(PSH if part else 0)|(FIN if fin else 0),part))
        c["send"]+=send+int(fin); c["offset"]+=send; c["finished"]=fin
        if fin: c["payload"]=None
