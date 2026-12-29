"""One local, ephemeral WPE view for one trusted QEMU guest."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit
import struct
import time
import zlib
from wpe import View, load, loading, uri, title

def valid(url):
    return (len(url) <= 512 and url.startswith(('http://', 'https://'))
            and not any(ord(c)<33 for c in url) and urlsplit(url).hostname)

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(4)

    def log_message(self, fmt, *args):
        pass  # do not log addresses or keyboard events

    def do_POST(self):
        size = int(self.headers.get('Content-Length', '0'))
        if (self.path != '/view' or not 1 <= size <= 540
                or 'Origin' in self.headers or 'Sec-Fetch-Site' in self.headers
                or self.headers.get('Content-Type') != 'application/x-dusurf'):
            return self.send_error(403)
        try:
            op, _, arg = self.rfile.read(size).decode().partition(' ')
            previous = view.serial
            if op == 'open' and valid(arg):
                load(view.web,arg.encode())
                deadline = time.monotonic()+3
                view.wait(.04)
                while (loading(view.web) or previous==view.serial) and time.monotonic()<deadline:
                    view.wait(.01)
                view.wait(.08)
            elif op in ('click','scroll','key'):
                x,y = map(int,arg.split())
                if not (-4096 <= x <= 0x10ffff and 0 <= y <= 4096):
                    raise ValueError()
                view.input(op,x,y)
                view.wait(.1)
            elif op != 'poll':
                raise ValueError()
            address = uri(view.web) or b''
            if not view.frame or not valid(address.decode()):
                return self.send_error(503)
            if view.serial != view.packed_serial:
                view.packed = zlib.compress(view.frame,3)
                view.packed_serial = view.serial
            name=(title(view.web) or b'').decode()[:96].encode()
            data=struct.pack('<4sIHH',b'DSW1',view.serial,len(address),len(name))+address+name
            if op!='poll' or arg!=str(view.serial):
                data+=view.packed
            self.send_response(200)
            self.send_header('Content-Type','application/x-dusurf')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (ValueError,UnicodeError):
            self.send_error(400)

if __name__=='__main__':
    view=View(1024,512)
    view.packed_serial=-1
    with HTTPServer(('127.0.0.1',19761),Handler) as server:
        server.timeout=.01
        print('dusurf WPE ready on loopback',flush=True)
        while True:
            view.wait(.004)
            server.handle_request()
