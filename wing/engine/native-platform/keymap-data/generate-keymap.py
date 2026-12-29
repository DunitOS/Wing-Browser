#!/usr/bin/env python3
"""Generate evdev/pc105/us XKB v1 text from the pinned upstream Debian data.
Host libxkbcommon is a build-only generator; the target consumes plain text.
Pass the extracted data root, exact host generator .so and output path.
"""
import ctypes as C
import hashlib
import pathlib
import sys

if len(sys.argv) != 4:
    raise SystemExit('usage: generate-keymap.py XKB_DATA_ROOT HOST_GENERATOR_SO OUTPUT')
data, libp, output = map(pathlib.Path, sys.argv[1:])
assert hashlib.sha256(libp.read_bytes()).hexdigest() == '9f26c41577e0e036cbf42352e85b13db6bce953fb730555b4fc7de5362dc93bb'
l = C.CDLL(str(libp.resolve())); libc = C.CDLL(None); P = C.c_void_p
class Names(C.Structure):
    _fields_ = [(name,C.c_char_p) for name in ('rules','model','layout','variant','options')]
l.xkb_context_new.argtypes = [C.c_int]; l.xkb_context_new.restype = P
l.xkb_context_include_path_append.argtypes = [P,C.c_char_p]; l.xkb_context_include_path_append.restype = C.c_int
l.xkb_keymap_new_from_names.argtypes = [P,C.POINTER(Names),C.c_int]; l.xkb_keymap_new_from_names.restype = P
l.xkb_keymap_get_as_string.argtypes = [P,C.c_int]; l.xkb_keymap_get_as_string.restype = P
l.xkb_keymap_unref.argtypes = [P]; l.xkb_context_unref.argtypes = [P]; libc.free.argtypes = [P]
ctx = l.xkb_context_new(3)  # NO_DEFAULT_INCLUDES | NO_ENVIRONMENT_NAMES
assert ctx
try:
    assert l.xkb_context_include_path_append(ctx,str(data.resolve()).encode())
    names = Names(b'evdev',b'pc105',b'us',b'',b'')
    keymap = l.xkb_keymap_new_from_names(ctx,C.byref(names),0)
    assert keymap
    try:
        ptr = l.xkb_keymap_get_as_string(keymap,1)  # XKB_KEYMAP_FORMAT_TEXT_V1
        assert ptr
        try:
            raw = C.string_at(ptr)
        finally:
            libc.free(ptr)
    finally:
        l.xkb_keymap_unref(keymap)
finally:
    l.xkb_context_unref(ctx)
assert hashlib.sha256(raw).hexdigest() == 'aac34a6e47f67dc9908bdc118df5aa0c57f39279419113a0fa7fc790616fccde'
output.write_bytes(raw)
