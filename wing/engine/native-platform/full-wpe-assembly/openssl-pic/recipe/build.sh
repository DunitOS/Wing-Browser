#!/bin/sh
set -eu
: "${DUNIT_TARGET_CC:?set native Dunit Clang C wrapper}"
: "${DUNIT_TARGET_CXX:?set native Dunit Clang C++ wrapper}"
: "${DUNIT_TARGET_AR:?set native target archiver}"
: "${DUNIT_TARGET_RANLIB:?set native target ranlib}"
: "${DESTDIR:?set install root}"
recipe=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DUNIT_TARGET_CC=$(realpath -s "$DUNIT_TARGET_CC");DUNIT_TARGET_CXX=$(realpath -s "$DUNIT_TARGET_CXX");DUNIT_TARGET_AR=$(realpath -s "$DUNIT_TARGET_AR");DUNIT_TARGET_RANLIB=$(realpath -s "$DUNIT_TARGET_RANLIB");DESTDIR=$(realpath -m "$DESTDIR")
w=$(mktemp -d); trap 'rm -rf -- "$w"' EXIT HUP INT TERM
archive="$w/openssl-3.5.10.tar.gz"
if [ -n "${OPENSSL_SRC:-}" ]; then cp "$OPENSSL_SRC" "$archive"; else curl --proto '=https' -fL 'https://github.com/openssl/openssl/releases/download/openssl-3.5.10/openssl-3.5.10.tar.gz' -o "$archive"; fi
printf '809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03  %s\n' "$archive" | sha256sum -c -
tar xf "$archive" -C "$w"; src="$w/openssl-3.5.10"
cp "$recipe/patches/99-dunit.conf" "$src/Configurations/99-dunit.conf"
(cd "$src"; patch -p1 < "$recipe/patches/rand_unix.c.patch"; patch -p1 < "$recipe/patches/o_str.c.patch")
mkdir "$w/build"; cd "$w/build"
# Preserve the qualified build-info timestamp across package replays.
export SOURCE_DATE_EPOCH=1798565162
env CC="$DUNIT_TARGET_CC" CXX="$DUNIT_TARGET_CXX" AR="$DUNIT_TARGET_AR" RANLIB="$DUNIT_TARGET_RANLIB" perl ../openssl-3.5.10/Configure dunit-x86_64 no-shared no-module no-dso no-tests no-apps no-asm no-engine no-async no-pie -fPIC --prefix=/system --openssldir=/system/etc/ssl --with-rand-seed=getrandom
make -j"${JOBS:-3}" build_libs
# Native C header/library SDK only. Do not install any CA anchors or host keys.
make DESTDIR="$DESTDIR" install_dev
install -d "$DESTDIR/system/share/licenses/openssl"
install -m 644 "$src/LICENSE.txt" "$DESTDIR/system/share/licenses/openssl/"
