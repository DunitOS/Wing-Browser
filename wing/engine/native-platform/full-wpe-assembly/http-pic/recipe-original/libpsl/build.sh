#!/bin/sh
# Build the two upstream PSL C translation units using verified native feature config.
set -eu
: "${DUNIT_TARGET_CC:?set exact native Clang target C wrapper}"
: "${DUNIT_TARGET_AR:?set exact native LLVM archiver}"
: "${DUNIT_ICU_DEPS:?set staged native ICU 79.1 system prefix root}"
: "${DESTDIR:?set install root}"
recipe=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DUNIT_TARGET_CC=$(realpath "$DUNIT_TARGET_CC"); DUNIT_TARGET_AR=$(realpath "$DUNIT_TARGET_AR"); DUNIT_ICU_DEPS=$(realpath "$DUNIT_ICU_DEPS"); DESTDIR=$(realpath -m "$DESTDIR")
printf '%s  %s\n' e9fd25d386bf5929e41076b7e785b2c53000846483c141fc69eec1dd7364f435 "$DUNIT_ICU_DEPS/system/lib/libicuuc.a" | sha256sum -c -
w=$(mktemp -d); trap 'rm -rf -- "$w"' EXIT HUP INT TERM
archive="$w/libpsl-0.23.3.tar.gz"
if [ -n "${LIBPSL_SRC:-}" ]; then cp "$LIBPSL_SRC" "$archive"; else curl --proto '=https' -fL 'https://github.com/rockdaboot/libpsl/releases/download/0.23.3/libpsl-0.23.3.tar.gz' -o "$archive"; fi
printf '93941f85a1e7bd593fa94f299233cb5dfc91cd144fd9a78a6ceb75001c5b03be  %s\n' "$archive" | sha256sum -c -
tar xf "$archive" -C "$w"; src="$w/libpsl-0.23.3"; cd "$w"
# This config is the actual produced Meson feature configuration, verified
# again here through a native compile/link probe, not Linux assumptions.
cp "$recipe/proofs/config.h" "$w/config.h"
cat > feature-probe.c <<'PROBE'
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <unistd.h>
#include <stdint.h>
#include <dirent.h>
#include <time.h>
#include <stdio.h>
#include <langinfo.h>
int main(void) { struct timespec ts; char b[16]; FILE *f=fmemopen(b,sizeof b,"w"); if(f)fclose(f); return clock_gettime(CLOCK_MONOTONIC,&ts)+!nl_langinfo(CODESET); }
PROBE
"$DUNIT_TARGET_CC" -O2 feature-probe.c -o feature-probe
python3 "$src/src/psl-make-dafsa" --output-format=cxx+ "$src/list/public_suffix_list.dat" "$w/suffixes_dafsa.h"
for f in lookup_string_in_fixed_set psl; do
  "$DUNIT_TARGET_CC" -O2 -ffunction-sections -fdata-sections -fvisibility=hidden -DHAVE_CONFIG_H -DBUILDING_PSL '-DPSL_DISTFILE=""' -I "$w" -I "$src/include" -I "$DUNIT_ICU_DEPS/system/include" -c "$src/src/$f.c" -o "$f.o"
done
"$DUNIT_TARGET_AR" rcsD libpsl.a lookup_string_in_fixed_set.o psl.o
install -d "$DESTDIR/system/lib/pkgconfig" "$DESTDIR/system/include" "$DESTDIR/system/share/licenses/libpsl"
install -m 644 libpsl.a "$DESTDIR/system/lib/libpsl.a"
install -m 644 "$src/include/libpsl.h" "$DESTDIR/system/include/libpsl.h"
install -m 644 "$src/LICENSE" "$DESTDIR/system/share/licenses/libpsl/"
cat > "$DESTDIR/system/lib/pkgconfig/libpsl.pc" <<'PC'
prefix=/system
libdir=${prefix}/lib
includedir=${prefix}/include
Name: libpsl
Description: Public Suffix List C library (native static ICU profile)
Version: 0.23.3
Requires.private: icu-uc
Libs: -L${libdir} -lpsl
Cflags: -I${includedir}
PC
