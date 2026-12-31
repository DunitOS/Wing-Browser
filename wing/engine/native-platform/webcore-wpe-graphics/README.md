# WPE graphics compilation with genuine native Epoxy headers

The earlier isolated JSCOnly platform profile reached an unsupported
EGL native-platform header when compiling GraphicsContextSkia.cpp.
The actual WPE CMake port selects `BUILDING_WPE__` and `USE_LIBEPOXY`;
WebCore's upstream GLContext.h then uses its WPE native window type, and
TextureMapperGLHeaders.h selects the actual staged native Epoxy headers.
The separate compile-only probe uses those upstream selections together
with the genuine generated IDL/builtin headers and coherent GLib JSC
private declarations. No EGL native types, GL functions, or GPU driver
were fabricated or substituted.

Replay after generating the real coherent profile, CSS tables, IDL/builtins,
and JSC private headers, and staging actual native libepoxy headers:

```sh
bash probe-wpe-graphics.sh "$RESUME_DIR" "$IDL_WORK_DIR" "$GRAPHICS_OUTPUT"
```

All eight complete upstream translation units compiled successfully:
GraphicsContextSkia, GraphicsContext, GraphicsContextState, native Skia
image/backend/surface/unaccelerated buffer, and SkiaUtilities. All ELF
headers are x86-64 ET_REL; empty compiler logs; exit zero. The first
GraphicsContextSkia object and the replay are byte-identical.

This is a distinct compile-only WPE-selected profile, not a fully
configured or linked WPE build. In particular it is not evidence that EGL,
GPU rendering, WebCore page rendering or the SDK integration runs. Do not
mix these objects with previously compiled different platform profiles.
