#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT}" "${DUNIT_LLVM_BIN:?set DUNIT_LLVM_BIN}" "${DUNIT_BUILTINS:?set DUNIT_BUILTINS}" "${DUNIT_DEP_PREFIX:?set DUNIT_DEP_PREFIX to qualified libgpg-error system prefix}" "${DESTDIR:?set DESTDIR}"
for v in DUNIT_SYSROOT DUNIT_LLVM_BIN DUNIT_BUILTINS DUNIT_DEP_PREFIX; do printf -v "$v" '%s' "$(realpath "${!v}")"; export "$v"; done
DESTDIR=$(realpath -m "$DESTDIR")
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH LIBRARY_PATH PKG_CONFIG_PATH
(cd "$DUNIT_SYSROOT"; printf '%s\n' '4c018503f82c25b84898206260c2347ff4b5e54f61a284d550953e2e30b3a138  lib/libc.a' | sha256sum -c -)
printf '%s  %s\n' 510e2761d5daef95e1471638cc59062e848461755715c26cb8be0c2113fb8030 "$DUNIT_BUILTINS" | sha256sum -c -
printf '%s  %s\n' e2d3e146ca0dbdaf707b913796ed784c8b9bf12bde52452065c7549fdb4cf4c4 "$DUNIT_DEP_PREFIX/lib/libgpg-error.a" | sha256sum -c -
"$DUNIT_LLVM_BIN/clang" --version | grep -q '23.1.5'
work=$(mktemp -d); trap 'rm -rf -- "$work"' EXIT HUP INT TERM; cd "$work"
if [[ -n ${GCRYPT_SRC:-} ]]; then cp "$GCRYPT_SRC" source.tar.bz2; else curl --proto '=https' -fL 'https://gnupg.org/ftp/gcrypt/libgcrypt/libgcrypt-1.12.5.tar.bz2' -o source.tar.bz2; fi
printf '%s\n' 'e44f3071bd66b6b06b7982af42bef28001984f7ea240f9fa74b575202686cbdd  source.tar.bz2' | sha256sum -c -
tar xf source.tar.bz2
python3 - <<'PY'
from pathlib import Path
p=Path('libgcrypt-1.12.5/build-aux/config.sub');s=p.read_text();assert '| fiwix* )' in s;p.write_text(s.replace('| fiwix* )','| fiwix* | dunit* )'))
PY
install -m 755 "$here/source/target-cc" target-cc
mkdir gcrypt-target; cd gcrypt-target
export PKG_CONFIG_LIBDIR="$DUNIT_DEP_PREFIX/lib/pkgconfig" PKG_CONFIG_SYSROOT_DIR="$(dirname "$DUNIT_DEP_PREFIX")" GPGRT_CONFIG="$DUNIT_DEP_PREFIX/bin/gpgrt-config"
CC="$work/target-cc" AR="$DUNIT_LLVM_BIN/llvm-ar" RANLIB="$DUNIT_LLVM_BIN/llvm-ranlib" NM=nm CC_FOR_BUILD=/usr/bin/gcc CPPFLAGS="-I$DUNIT_DEP_PREFIX/include" LDFLAGS="-L$DUNIT_DEP_PREFIX/lib" ../libgcrypt-1.12.5/configure --host=x86_64-unknown-dunit --build=x86_64-pc-linux-gnu --prefix=/system --with-libgpg-error-prefix="$DUNIT_DEP_PREFIX" --disable-shared --enable-static --disable-doc --disable-asm --enable-random=getentropy --disable-dev-random --disable-jent-support --disable-drng-support --disable-aesni-support --disable-shaext-support --disable-pclmul-support --disable-avx-support --disable-avx2-support --disable-avx512-support --disable-sse41-support --disable-gfni-support --disable-padlock-support
# All genuine target components, but omit unused test binaries from build/install.
for subdir in compat mpi cipher random src; do make -C "$subdir" -j"${JOBS:-3}"; done
grep -q '^#define USE_RNDGETENTROPY 1' config.h
if grep -Eq '^#define (USE_RNDOLDLINUX|USE_RNDUNIX|USE_RNDEGD|ENABLE_JENT_SUPPORT|HAVE_DEV_RANDOM) 1' config.h; then exit 1; fi
install -d "$DESTDIR/system/lib/pkgconfig" "$DESTDIR/system/include" "$DESTDIR/system/share/licenses/libgcrypt"
install -m 644 src/.libs/libgcrypt.a "$DESTDIR/system/lib/libgcrypt.a"
strip -g -D "$DESTDIR/system/lib/libgcrypt.a"
install -m 644 src/gcrypt.h "$DESTDIR/system/include/"
install -m 644 src/libgcrypt.pc "$DESTDIR/system/lib/pkgconfig/"
install -m 644 ../libgcrypt-1.12.5/COPYING.LIB "$DESTDIR/system/share/licenses/libgcrypt/"
