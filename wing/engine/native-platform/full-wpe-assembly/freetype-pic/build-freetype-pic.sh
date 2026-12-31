#!/bin/sh
# Build upstream static FreeType with the already-qualified external native zlib.
set -eu
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT}"
: "${DUNIT_NATIVE_CC:?set DUNIT_NATIVE_CC to DunitOS tools/dunit-native-cc}"
: "${DUNIT_ZLIB_PREFIX:?set DUNIT_ZLIB_PREFIX to the qualified zlib system prefix}"
: "${DESTDIR:?set DESTDIR}"
sha=93cd47eb719c325107f2d3cf087d06299e944c3b48a40b55537302304dea1dd5
url=https://download.savannah.gnu.org/releases/freetype/freetype-2.15.0.tar.xz
DUNIT_SYSROOT=$(CDPATH= cd -- "$DUNIT_SYSROOT" && pwd)
DUNIT_NATIVE_CC=$(realpath "$DUNIT_NATIVE_CC")
DUNIT_ZLIB_PREFIX=$(CDPATH= cd -- "$DUNIT_ZLIB_PREFIX" && pwd)
DUNIT_HOST_CC=${DUNIT_HOST_CC:-cc}
export DUNIT_SYSROOT DUNIT_NATIVE_CC DUNIT_ZLIB_PREFIX DUNIT_HOST_CC
[ -x "$DUNIT_SYSROOT/bin/dunit-cc" ] && [ -x "$DUNIT_NATIVE_CC" ]
(cd "$DUNIT_ZLIB_PREFIX"; sha256sum -c - <<'ZLIB'
16eb40b0363fbf80da187a3a8b937e664e88a0ec345ec73c38612c8689828209  lib/libz.a
2c404dcaa08709c2a129aea18f3dad4fb5acc5cb52ef12b6223bf8e78c195801  include/zlib.h
7e5944546a1bdd0b1a447e7fea51c9b808b6db8de9aaa22787de8c09f40e8f2d  include/zconf.h
ZLIB
)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
mkdir "$work/src" "$work/install" "$work/pkgconfig-empty"
if [ -n "${FREETYPE_SRC:-}" ]; then
    cp -- "$FREETYPE_SRC" "$work/upstream.tar.xz"
else
    curl --proto '=https' -fL "$url" -o "$work/upstream.tar.xz"
fi
printf '%s  %s\n' "$sha" "$work/upstream.tar.xz" | sha256sum -c -
tar -xJf "$work/upstream.tar.xz" --strip-components=1 -C "$work/src"
cat > "$work/target-cc" <<'WRAPPER'
#!/bin/sh
exec env CC="$DUNIT_NATIVE_CC" "$DUNIT_SYSROOT/bin/dunit-cc" "$@"
WRAPPER
chmod 755 "$work/target-cc"
# Cross mode; no target execution on host. Explicit target zlib header/archive
# prevents internal duplicate zlib or host fallback. Other optional libraries
# disabled. Upstream generic file stream avoids dependence on file mmap.
(cd "$work/src"; \
 CC="$work/target-cc" AR="$DUNIT_SYSROOT/bin/x86_64-dunit-ar" RANLIB=ranlib \
 CFLAGS='-O2 -ffunction-sections -fdata-sections -fPIC' \
 ZLIB_CFLAGS="-I$DUNIT_ZLIB_PREFIX/include" ZLIB_LIBS="$DUNIT_ZLIB_PREFIX/lib/libz.a" \
 PKG_CONFIG_LIBDIR="$work/pkgconfig-empty" PKG_CONFIG_PATH= \
 ./configure --build="$(./builds/unix/config.guess)" --host=x86_64-unknown-linux-musl --prefix=/system \
 --disable-shared --enable-static --disable-mmap --with-zlib=yes --with-bzip2=no --with-png=no --with-harfbuzz=no --with-brotli=no)
make -C "$work/src" -j"${JOBS:-2}"
make -C "$work/src" DESTDIR="$work/install" install
cfg="$work/install/system/include/freetype2/freetype/config/ftoption.h"
grep -Eq '^#define FT_CONFIG_OPTION_SYSTEM_ZLIB([[:space:]]|$)' "$cfg"
if grep -E '^#define FT_CONFIG_OPTION_USE_(BZIP2|PNG|HARFBUZZ|HARFBUZZ_DYNAMIC|BROTLI)([[:space:]]|$)' "$cfg"; then
    echo 'Unexpected optional host dependency' >&2; exit 1
fi
echo 'Generated FreeType config: external verified zlib, no optional shaping/PNG/Brotli/bzip2'
install -d "$DESTDIR/system/lib" "$DESTDIR/system/include/freetype2/freetype/config" "$DESTDIR/system/share/licenses/freetype" "$DESTDIR/system/lib/pkgconfig"
install -m 644 "$work/install/system/lib/libfreetype.a" "$DESTDIR/system/lib/"
install -m 644 "$work/install/system/include/freetype2/ft2build.h" "$DESTDIR/system/include/freetype2/"
install -m 644 "$work/install/system/include/freetype2/freetype/"*.h "$DESTDIR/system/include/freetype2/freetype/"
install -m 644 "$work/install/system/include/freetype2/freetype/config/"*.h "$DESTDIR/system/include/freetype2/freetype/config/"
# Retain the upstream generated pkg-config version and API flags. The
# build's explicit absolute zlib archive is only a staging input; installed
# consumers use the declared target zlib package at the common prefix.
sed "s|$DUNIT_ZLIB_PREFIX/lib/libz.a|-lz|g; s|-L$DUNIT_ZLIB_PREFIX/lib|-L\${libdir}|g; s|-I$DUNIT_ZLIB_PREFIX/include|-I\${includedir}|g" \
  "$work/install/system/lib/pkgconfig/freetype2.pc" > "$DESTDIR/system/lib/pkgconfig/freetype2.pc"
if grep -F "$DUNIT_ZLIB_PREFIX" "$DESTDIR/system/lib/pkgconfig/freetype2.pc"; then
    echo 'Staging path remains in freetype2.pc' >&2; exit 1
fi
licenses="$DESTDIR/system/share/licenses/freetype"
install -m 644 "$work/src/LICENSE.TXT" "$work/src/docs/FTL.TXT" "$work/src/docs/GPLv2.TXT" "$licenses/"
install -m 644 "$work/src/src/bdf/README" "$licenses/BDF-README"
install -m 644 "$work/src/src/pcf/README" "$licenses/PCF-README"
# Preserve the original license comments of the four HarfBuzz-derived sources
# listed in upstream LICENSE.TXT, even though external shaping is disabled.
for name in ft-hb-ft.c ft-hb-decls.h ft-hb-types.h hb-script-list.h; do
    printf '\n-- src/autofit/%s --\n' "$name"
    awk '{print} /^ \*\// {exit}' "$work/src/src/autofit/$name"
done > "$licenses/HARFBUZZ-NOTICES.TXT"
