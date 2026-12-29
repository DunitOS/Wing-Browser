"""Small WPE 2.0 / FDO SHM backend. All entry points run on the GLib main thread."""
import ctypes as C
import time
from ctypes import c_void_p as P, c_uint32 as U, c_int as I, c_char_p as Str

def lib(name):
    return C.CDLL(name, mode=C.RTLD_GLOBAL)

def bind(lib, name, result, *args):
    f = getattr(lib, name)
    f.argtypes, f.restype = args, result
    return f

g = lib('libglib-2.0.so.0')
w = lib('libwpe-1.0.so.1')
wl = lib('libwayland-server.so.0')
f = lib('libWPEBackend-fdo-1.0.so.1')
k = lib('libWPEWebKit-2.0.so.1')
iterate = bind(g, 'g_main_context_iteration', I, P, I)
load = bind(k, 'webkit_web_view_load_uri', None, P, Str)
uri = bind(k, 'webkit_web_view_get_uri', Str, P)
title = bind(k, 'webkit_web_view_get_title', Str, P)
loading = bind(k, 'webkit_web_view_is_loading', I, P)
shm = bind(f, 'wpe_fdo_shm_exported_buffer_get_shm_buffer', P, P)
finish = bind(f, 'wpe_view_backend_exportable_fdo_dispatch_frame_complete', None, P)
release = bind(f, 'wpe_view_backend_exportable_fdo_dispatch_release_shm_exported_buffer', None, P, P)
begin = bind(wl, 'wl_shm_buffer_begin_access', None, P)
end = bind(wl, 'wl_shm_buffer_end_access', None, P)
pixels = bind(wl, 'wl_shm_buffer_get_data', P, P)
width,height,stride = [bind(wl,'wl_shm_buffer_get_'+s,I,P) for s in ('width','height','stride')]
export = C.CFUNCTYPE(None, P, P)
pointer,axis,keyboard = [bind(w,'wpe_view_backend_dispatch_'+s+'_event',None,P,P) for s in ('pointer','axis','keyboard')]

class View:
    def __init__(self, x=1024, y=540):
        self.size = x, y
        self.frame, self.serial = None, 0
        if not bind(f,'wpe_fdo_initialize_shm',I)():
            raise RuntimeError('WPE FDO failed to initialize SHM')
        self.callback = export(self.present)
        self.client = (P*5)(None,None,C.cast(self.callback,P),None,None)
        self.surface = bind(f,'wpe_view_backend_exportable_fdo_create',P,P,P,U,U)(self.client,None,x,y)
        self.backend = bind(f,'wpe_view_backend_exportable_fdo_get_view_backend',P,P)(self.surface)
        backend = bind(k,'webkit_web_view_backend_new',P,P,P,P)(self.backend,None,None)
        self.web = bind(k,'webkit_web_view_new',P,P)(backend)
        bind(w,'wpe_view_backend_add_activity_state',None,P,U)(self.backend,7)

    def present(self, _, buffer):
        mem = shm(buffer)
        try:
            if (width(mem),height(mem)) == self.size and stride(mem)==width(mem)*4:
                begin(mem)
                try:
                    self.frame = C.string_at(pixels(mem),stride(mem)*height(mem))
                    self.serial += 1
                finally:
                    end(mem)
        finally:
            finish(self.surface)
            release(self.surface,buffer)

    def input(self, kind, a, b):
        now = int(time.monotonic()*1000)
        if kind == 'click':
            for t,button,down in [(1,0,0),(2,1,1),(2,1,0)]:
                pointer(self.backend,(U*7)(t,now,a,b,button,down,0))
        elif kind == 'scroll':
            axis(self.backend,(U*7)(1,now,400,252,0,a,0))
        elif kind == 'key':
            for down in (1,0):
                keyboard(self.backend,(U*5)(now,a,b,down,0))

    def wait(self, seconds):
        deadline = time.monotonic()+seconds
        while time.monotonic()<deadline:
            for _ in range(32):
                if not iterate(None,0):
                    break
            time.sleep(.002)

if __name__ == '__main__':
    view=View()
    load(view.web,b'data:text/html,<title>Test</title><p>Hello WPE</p><script>document.title=String(6*7)</script>')
    view.wait(3)
    print(view.serial,title(view.web))
    assert view.frame and title(view.web)==b'42'
