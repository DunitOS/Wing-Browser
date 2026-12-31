#!/bin/sh
# Build the original upstream library separately; preserve libwebp still-image package.
set -eu
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT}"
: "${DUNIT_NATIVE_CC:?set DUNIT_NATIVE_CC to DunitOS tools/dunit-native-cc}"
: "${DESTDIR:?set DESTDIR}"
DUNIT_SYSROOT=$(realpath "$DUNIT_SYSROOT")
DUNIT_NATIVE_CC=$(realpath "$DUNIT_NATIVE_CC")
DESTDIR=$(realpath -m "$DESTDIR")
DUNIT_HOST_CC=${DUNIT_HOST_CC:-cc}
export DUNIT_SYSROOT DUNIT_NATIVE_CC DUNIT_HOST_CC
[ -x "$DUNIT_SYSROOT/bin/dunit-cc" ] && [ -x "$DUNIT_NATIVE_CC" ]
w=$(mktemp -d); trap 'rm -rf -- "$w"' EXIT HUP INT TERM
mkdir "$w/source" "$w/build"
if [ -n "${LIBWEBP_SRC:-}" ]; then cp "$LIBWEBP_SRC" "$w/source.tar.gz"; else curl --proto '=https' -fL 'https://storage.googleapis.com/downloads.webmproject.org/releases/webp/libwebp-1.6.0.tar.gz' -o "$w/source.tar.gz"; fi
printf 'e4ab7009bf0629fd11982d4c2aa83964cf244cffba7347ecd39019a9e38c4564  %s\n' "$w/source.tar.gz" | sha256sum -c -
tar xf "$w/source.tar.gz" --strip-components=1 -C "$w/source"
# Exact original Makefile.am libwebpdemux sources, architecture-generic.
# Neither file invokes optional SIMD nor threading; the installed base package
# supplies the decoder, utility routines and SharpYUV dependency.
for f in anim_decode demux; do
    (cd "$w/source"; env CC="$DUNIT_NATIVE_CC" "$DUNIT_SYSROOT/bin/dunit-cc" -c -O2 -ffunction-sections -fdata-sections -fPIC -I . "src/demux/$f.c" -o "$w/build/$f.o")
done
install -d "$DESTDIR/system/lib/pkgconfig" "$DESTDIR/system/include/webp" "$DESTDIR/system/share/licenses/libwebpdemux"
"$DUNIT_SYSROOT/bin/x86_64-dunit-ar" crsD "$DESTDIR/system/lib/libwebpdemux.a" "$w/build/anim_decode.o" "$w/build/demux.o"
install -m 644 "$w/source/src/webp/demux.h" "$w/source/src/webp/mux_types.h" "$DESTDIR/system/include/webp/"
install -m 644 "$w/source/COPYING" "$w/source/PATENTS" "$w/source/AUTHORS" "$DESTDIR/system/share/licenses/libwebpdemux/"
# The still-image recipe predates pkg-config installation. Generate the same
# official templates for the matching dependency libraries and this demux.
for name in libwebp libwebpdemux libsharpyuv; do
    case "$name" in libwebp) t=src/libwebp.pc.in;; libwebpdemux) t=src/demux/libwebpdemux.pc.in;; libsharpyuv) t=sharpyuv/libsharpyuv.pc.in;; esac
    sed -e 's|@prefix@|/system|g' -e 's|@exec_prefix@|${prefix}|g' \
        -e 's|@libdir@|${exec_prefix}/lib|g' -e 's|@includedir@|${prefix}/include|g' \
        -e 's|@PACKAGE_VERSION@|1.6.0|g' -e 's|@webp_libname_prefix@||g' \
        -e 's|@PTHREAD_CFLAGS@||g' -e 's|@PTHREAD_LIBS@||g' \
        "$w/source/$t" > "$DESTDIR/system/lib/pkgconfig/$name.pc"
    if grep -q '@[A-Za-z_][A-Za-z_]*@' "$DESTDIR/system/lib/pkgconfig/$name.pc"; then exit 1; fi
done
