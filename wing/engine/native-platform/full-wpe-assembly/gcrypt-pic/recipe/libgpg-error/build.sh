#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT}" "${DUNIT_LLVM_BIN:?set DUNIT_LLVM_BIN}" "${DUNIT_BUILTINS:?set DUNIT_BUILTINS}" "${DESTDIR:?set DESTDIR}"
for v in DUNIT_SYSROOT DUNIT_LLVM_BIN DUNIT_BUILTINS; do printf -v "$v" '%s' "$(realpath "${!v}")"; export "$v"; done
DESTDIR=$(realpath -m "$DESTDIR")
unset DUNIT_DEP_PREFIX CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH LIBRARY_PATH PKG_CONFIG_PATH
(cd "$DUNIT_SYSROOT"; printf '%s\n' '4c018503f82c25b84898206260c2347ff4b5e54f61a284d550953e2e30b3a138  lib/libc.a' | sha256sum -c -)
printf '%s  %s\n' 510e2761d5daef95e1471638cc59062e848461755715c26cb8be0c2113fb8030 "$DUNIT_BUILTINS" | sha256sum -c -
"$DUNIT_LLVM_BIN/clang" --version | grep -q '23.1.5'
work=$(mktemp -d); trap 'rm -rf -- "$work"' EXIT HUP INT TERM; cd "$work"
if [[ -n ${GPG_ERROR_SRC:-} ]]; then cp "$GPG_ERROR_SRC" source.tar.bz2; else curl --proto '=https' -fL 'https://gnupg.org/ftp/gcrypt/libgpg-error/libgpg-error-1.62.tar.bz2' -o source.tar.bz2; fi
printf '%s\n' 'd83366a8b18ed79fcd8225bf5711bf7091edde40728b6a490b8ad0a7c012efd7  source.tar.bz2' | sha256sum -c -
tar xf source.tar.bz2
python3 - <<'PY'
from pathlib import Path
p=Path('libgpg-error-1.62/build-aux/config.sub');s=p.read_text();assert '| fiwix* )' in s;p.write_text(s.replace('| fiwix* )','| fiwix* | dunit* )'))
for n in ('configure','configure.ac'):
    p=Path('libgpg-error-1.62')/n;s=p.read_text();needle='*-*-gnu* | *-*-linux-gnu* | *-*-linux-musl* | wasm*-*-emscripten)';assert needle in s;p.write_text(s.replace(needle,'*-*-dunit | '+needle,1))
PY
install -m 755 "$here/source/target-cc" target-cc
mkdir gpg-error-target; cd gpg-error-target
CC="$work/target-cc" AR="$DUNIT_LLVM_BIN/llvm-ar" RANLIB="$DUNIT_LLVM_BIN/llvm-ranlib" NM=nm CC_FOR_BUILD=/usr/bin/gcc ../libgpg-error-1.62/configure --host=x86_64-unknown-dunit --build=x86_64-pc-linux-gnu --prefix=/system --disable-shared --enable-static --disable-doc --disable-tests --disable-nls
make -j"${JOBS:-3}"
# Generated from the actual target pthread object, never copied from another OS.
grep -q 'lock-obj-pub.x86_64-unknown-dunit.h' src/lock-obj-pub.native.h
grep -q '_priv\[40\]' src/lock-obj-pub.native.h
install -d "$DESTDIR/system/lib/pkgconfig" "$DESTDIR/system/include" "$DESTDIR/system/bin" "$DESTDIR/system/share/licenses/libgpg-error"
install -m 644 src/.libs/libgpg-error.a "$DESTDIR/system/lib/libgpg-error.a"
strip -g -D "$DESTDIR/system/lib/libgpg-error.a"
install -m 644 src/gpg-error.h src/gpgrt.h "$DESTDIR/system/include/"
install -m 644 src/gpg-error.pc "$DESTDIR/system/lib/pkgconfig/"
install -m 755 src/gpgrt-config "$DESTDIR/system/bin/gpgrt-config"
install -m 644 ../libgpg-error-1.62/COPYING.LIB "$DESTDIR/system/share/licenses/libgpg-error/"
