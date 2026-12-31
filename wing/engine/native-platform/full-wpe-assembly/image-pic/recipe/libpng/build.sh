#!/bin/sh
# Build upstream generic static libpng with the previously qualified Dunit zlib.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT}"
: "${DUNIT_NATIVE_CC:?set DUNIT_NATIVE_CC to DunitOS tools/dunit-native-cc}"
: "${DUNIT_ZLIB_PREFIX:?set DUNIT_ZLIB_PREFIX to the qualified zlib package system prefix}"
: "${DESTDIR:?set DESTDIR}"
sha=86a3e4b501f7f50e392c4e456ea158893e9a595b1c63eb88c7bb9f6cf8772dad
url=https://download.sourceforge.net/libpng/libpng-1.6.59.tar.gz
DUNIT_SYSROOT=$(CDPATH= cd -- "$DUNIT_SYSROOT" && pwd)
DUNIT_NATIVE_CC=$(realpath "$DUNIT_NATIVE_CC")
DUNIT_ZLIB_PREFIX=$(CDPATH= cd -- "$DUNIT_ZLIB_PREFIX" && pwd)
DUNIT_HOST_CC=${DUNIT_HOST_CC:-cc}
export DUNIT_SYSROOT DUNIT_NATIVE_CC DUNIT_HOST_CC
[ -x "$DUNIT_SYSROOT/bin/dunit-cc" ] && [ -x "$DUNIT_NATIVE_CC" ]
# Current qualified x86_64 zlib package receipt: don't fall back to host zlib
# or a different binary/development header with an unqualified identity.
(cd "$DUNIT_ZLIB_PREFIX"; sha256sum -c - <<'ZLIB'
16eb40b0363fbf80da187a3a8b937e664e88a0ec345ec73c38612c8689828209  lib/libz.a
2c404dcaa08709c2a129aea18f3dad4fb5acc5cb52ef12b6223bf8e78c195801  include/zlib.h
7e5944546a1bdd0b1a447e7fea51c9b808b6db8de9aaa22787de8c09f40e8f2d  include/zconf.h
ZLIB
)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
mkdir "$work/src"
if [ -n "${LIBPNG_SRC:-}" ]; then
    cp -- "$LIBPNG_SRC" "$work/upstream.tar.gz"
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
# Upstream generic static GCC makefile uses its own default prebuilt
# configuration and disables optional architecture-specific accelerators.
# Build only the library, then run target tests in the real guest separately.
make -C "$work/src" -f scripts/makefile.gcc -j"${JOBS:-2}" \
    CC="$work/target-cc" AR="$DUNIT_SYSROOT/bin/x86_64-dunit-ar" RANLIB=ranlib \
    ZLIBINC="$DUNIT_ZLIB_PREFIX/include" ZLIBLIB="$DUNIT_ZLIB_PREFIX/lib" \
    CFLAGS='-O2 -ffunction-sections -fdata-sections -fPIC' libpng.a
install -d "$DESTDIR/system/lib" "$DESTDIR/system/include" "$DESTDIR/system/share/licenses/libpng"
install -m 644 "$work/src/libpng.a" "$DESTDIR/system/lib/libpng.a"
install -m 644 "$work/src/png.h" "$work/src/pngconf.h" "$work/src/pnglibconf.h" "$DESTDIR/system/include/"
install -m 644 "$work/src/LICENSE" "$DESTDIR/system/share/licenses/libpng/LICENSE"

# Publish actual metadata for this exact native static codec.
install -d "$DESTDIR/system/lib/pkgconfig"
install -m 644 "$here/pkgconfig/libpng.pc" "$DESTDIR/system/lib/pkgconfig/"
