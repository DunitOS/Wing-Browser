# Native WebCore to Skia CPU raster bridge

Six unchanged platform-specific WebCore translation units (ColorSkia,
ColorSpaceSkia, FloatRectSkia, IntRectSkia, FloatRoundedRectSkia and
TransformationMatrixSkia) and nineteen actual upstream color/geometry
units now compile and link together onto the genuine bundled Skia CPU
archive for WPE WebKit 2.54.5. The previously qualified 510-member archive
was reconstructed byte-for-byte; this is not a new or reduced copy of
Skia. No upstream source or global configuration was modified.

The isolated bridge profile copies the existing native Release
JSC-only CMake configuration and changes only USE_SKIA from 0 to 1,
because the actual native Skia CPU library and public headers are linked.
It is not a configuration of the complete WPE port, and does not
disable or satisfy any WPE dependency requirement. The compile-time ABI
guard checks Release WTF StringView and the actual Skia selection.
All WebCore units in the witness are built with the same profile.

Run `bash build.sh WEBKIT_NATIVE_WORK OUTPUT_DIR` with that native workspace,
the preceding native Skia CPU archive and the existing actual WTF,
ICU, musl and other native archives. The prior DOM header staging helper
is reused. No fabricated headers or host libraries are used.

Native QEMU tests (256 MiB, NIC disabled) check every 8-bit channel value
through actual WebCore Color-to-SkColor / SkColor4f round-trips, native
Skia color spaces, rectangular and rounded geometry, affine and 4x4
transform round-trips, then exact 64 CPU raster pixels with genuine
WebCore color/rect/matrix values clipping and drawing into Skia.
An additional rounded rectangle checks three selected pixels.
Both runs passed all 595 checks with exit zero and clean VFS; the
25 upstream objects, witness object and final ELF match byte-for-byte.
Unsupported brk/gettid calls are still present in the serial log.

## Compile-only next-stage probe

With the actual target HarfBuzz headers, the real generated CSS
value-keyword header (from upstream source with the isolated feature set),
and actual DOM-derived headers, FontPlatformDataSkia.cpp, TextSpacing.cpp
and WebCore/platform/ThreadGlobalData.cpp also compile. Reproduce with
`bash probe-font-dom.sh WEBKIT_NATIVE_WORK BRIDGE_OUTPUT ACTUAL_DOM_DERIVED GPERF`
after build.sh. The same three target objects and CSSValueKeywords.h
were reproduced byte-for-byte. These objects are separate and have not
been linked or executed: ThreadGlobalData still needs real FontCache,
ThreadTimers, PAL and other dependencies. PathSkia and GraphicsContextSkia
still require the real full graphics configuration, including the
WTF UnixFileDescriptor header; no replacement was introduced.

This is a native WebCore-to-Skia primitive CPU paint witness, not a
document renderer. Full HTML DOM/layout, GraphicsContextSkia, SDK
presentation of a WebPage, WPE runtime, GPU acceleration and a real
website remain unverified. Network and process authorities are unchanged.
