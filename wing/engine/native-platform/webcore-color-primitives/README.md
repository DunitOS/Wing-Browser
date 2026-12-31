# Native WebCore color primitives

This is an isolated x86-64 Dunit Release build of nine unchanged upstream
WPE WebKit 2.54.5 translation units: Color, ColorBlending, ColorConversion,
ColorInterpolation, ColorInterpolationMethod, ColorLuminance,
ColorSerialization, ColorSpace and ColorUtilities. It uses the previously
qualified JSC-only native WTF/bmalloc and actual ICU libraries; the Release
StringView ABI is explicitly checked. It does not configure a graphics
backend or link Skia, and does not change any WPE dependency requirement.

Run `bash build.sh WEBKIT_NATIVE_WORK OUTPUT_DIR` with that native workspace;
the header staging helper from the preceding DOM event metadata milestone
is reused. No missing headers are synthesized. This build requires the
existing cross-toolchain and native libraries, not host C++ libraries.

The local native guest witness exercises ordinary CSS/HTML color
serialization, sRGB and Display P3 conversion, linear-light and gamma-space
interpolation, luminance/contrast, alpha and source-over compositing,
and real ColorDataForIPC value round-trips (not IPC transport). Exact
8-bit samples span all 256 byte values; the loop verifies gamma-linear
and Display P3 round-trips plus alpha and source-over for those samples.
The synthetic fixture has no external content or network access.

The QEMU run uses 256 MiB and the previously validated kernel, with the
NIC disabled. The guest exits zero and VFS handles are clean. The serial
log records unsupported brk/gettid calls; no claim of those syscalls or
general thread support follows. This proves native color values and math,
not CSS color parsing from a document, DOM, layout, drawing, accessibility
compliance, GPU acceleration, browser startup or a real web page.

Both clean native runs passed all 1557 checks. The replay produced all
nine upstream objects, the witness object, and the final ELF byte-for-byte
identical to the first build. See proof.json for exact hashes and serial
results.
