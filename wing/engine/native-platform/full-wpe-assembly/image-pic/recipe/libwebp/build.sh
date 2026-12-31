#!/bin/sh
# Build upstream generic static still-image WebP library and SharpYUV dependency.
set -eu
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT}"
: "${DUNIT_NATIVE_CC:?set DUNIT_NATIVE_CC to DunitOS tools/dunit-native-cc}"
: "${DESTDIR:?set DESTDIR}"
sha=e4ab7009bf0629fd11982d4c2aa83964cf244cffba7347ecd39019a9e38c4564
url=https://storage.googleapis.com/downloads.webmproject.org/releases/webp/libwebp-1.6.0.tar.gz
DUNIT_SYSROOT=$(CDPATH= cd -- "$DUNIT_SYSROOT" && pwd)
DUNIT_NATIVE_CC=$(realpath "$DUNIT_NATIVE_CC")
DUNIT_HOST_CC=${DUNIT_HOST_CC:-cc}
export DUNIT_SYSROOT DUNIT_NATIVE_CC DUNIT_HOST_CC
[ -x "$DUNIT_SYSROOT/bin/dunit-cc" ] && [ -x "$DUNIT_NATIVE_CC" ]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
mkdir "$work/src"
if [ -n "${LIBWEBP_SRC:-}" ]; then
    cp -- "$LIBWEBP_SRC" "$work/upstream.tar.gz"
else
    curl --proto '=https' -fL "$url" -o "$work/upstream.tar.gz"
fi
printf '%s  %s\n' "$sha" "$work/upstream.tar.gz" | sha256sum -c -
tar -xzf "$work/upstream.tar.gz" --strip-components=1 -C "$work/src"
cat > "$work/target-cc" <<'WRAPPER'
#!/bin/sh
exec env CC="$DUNIT_NATIVE_CC" "$DUNIT_SYSROOT/bin/dunit-cc" "$@"
WRAPPER
chmod 755 "$work/target-cc"
# Explicit cross mode prevents running target probes on host. Keep upstream
# generic code only. No optional format/image libraries or host dependencies.
(cd "$work/src"; \
 CC="$work/target-cc" AR="$DUNIT_SYSROOT/bin/x86_64-dunit-ar" RANLIB=ranlib \
 CFLAGS='-O2 -ffunction-sections -fdata-sections -fPIC' \
 ./configure --build="$(./config.guess)" --host=x86_64-unknown-linux-musl \
 --disable-shared --enable-static --disable-threading --disable-avx2 --disable-sse4.1 \
 --disable-sse2 --disable-neon --disable-neon-rtcd --disable-libwebpmux \
 --disable-libwebpdemux --disable-libwebpdecoder --disable-libwebpextras \
 --disable-png --disable-jpeg --disable-tiff --disable-gif --disable-gl --disable-sdl --disable-wic)
# Only library subtrees, not command line programs/examples.
make -C "$work/src/sharpyuv" -j"${JOBS:-2}" V=1
make -C "$work/src/src" -j"${JOBS:-2}" V=1
# Verify optional acceleration and threading are absent from actual generated
# configuration; fail if an upstream configure change enables these paths.
if grep -E '^#define (WEBP_HAVE_(SSE2|SSE41|AVX2|NEON|NEON_RTCD)|WEBP_USE_THREAD)( |$)' "$work/src/src/webp/config.h"; then
    echo 'Unexpected SIMD/threading enabled' >&2; exit 1
fi
echo 'Generated WebP configuration: optional SIMD and threading disabled'
install -d "$DESTDIR/system/lib" "$DESTDIR/system/include/webp/sharpyuv" "$DESTDIR/system/share/licenses/libwebp"
install -m 644 "$work/src/src/.libs/libwebp.a" "$work/src/sharpyuv/.libs/libsharpyuv.a" "$DESTDIR/system/lib/"
install -m 644 "$work/src/src/webp/decode.h" "$work/src/src/webp/encode.h" "$work/src/src/webp/types.h" "$DESTDIR/system/include/webp/"
install -m 644 "$work/src/sharpyuv/sharpyuv.h" "$work/src/sharpyuv/sharpyuv_csp.h" "$DESTDIR/system/include/webp/sharpyuv/"
install -m 644 "$work/src/COPYING" "$work/src/PATENTS" "$work/src/AUTHORS" "$DESTDIR/system/share/licenses/libwebp/"
