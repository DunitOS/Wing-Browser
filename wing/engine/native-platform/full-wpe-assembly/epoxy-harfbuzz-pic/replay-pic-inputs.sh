#!/usr/bin/env bash
# Replay exact original Epoxy and HarfBuzz-ICU PB source recipes with
# compile PIC delta only. HarfBuzz official release input already pinned.
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath "$2"); W="$R/webkit-native-work"
test -f "$D/harfbuzz-15.2.0.tar.xz"
printf '%s  %s\n' e2ec49090744383cdbe7df808c1cedaafba06a97be8dc4211fe546ba585f12cb "$D/harfbuzz-15.2.0.tar.xz" | sha256sum -c -
mkdir -p "$D/epoxy-recipe" "$D/epoxy-stage" "$D/harfbuzz-icu-recipe" "$D/harfbuzz-icu-stage"
cp -a "$R/pb-validation/libepoxy/." "$D/epoxy-recipe/"
cp -a "$R/pb-validation/harfbuzz-icu/." "$D/harfbuzz-icu-recipe/"
python3 - "$D" <<'PY'
from pathlib import Path
import sys
D=Path(sys.argv[1])
for file,old,new in [('epoxy-recipe/build.sh','"$CC" -O2 -std=gnu11','"$CC" -O2 -fPIC -std=gnu11'),('harfbuzz-icu-recipe/build.sh','-fno-pic','-fPIC')]:
 p=D/file;s=p.read_text();assert s.count(old)==1;p.write_text(s.replace(old,new))
PY
(
 export DUNIT_SYSROOT="$R/sysroot-strict-sdk" DUNIT_NATIVE_CC="$R/sysroot-strict-sdk/bin/dunit-cc"
 export DESTDIR="$D/epoxy-stage" EPOXY_SRC="$R/gtk-epoxy/source.tgz"
 export EGLPLATFORM_HEADER="$R/gtk-epoxy/build/inc/EGL/eglplatform.h" KHRPLATFORM_HEADER="$R/gtk-epoxy/build/inc/KHR/khrplatform.h"
 sh -x "$D/epoxy-recipe/build.sh"
) > "$D/epoxy-build.log" 2>&1
(
 export DUNIT_SYSROOT="$R/sysroot-strict-sdk" DUNIT_LLVM_BIN="$R/llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin"
 export DUNIT_CXX_PREFIX="$R/clang-localized-runtime/libcxx"
 export DUNIT_HARFBUZZ_PREFIX="$R/gtk-lane-work/deps/system" DUNIT_FREETYPE_PREFIX="$R/gtk-lane-work/deps/system"
 export DUNIT_ICU_PREFIX="$W/staged/system" DESTDIR="$D/harfbuzz-icu-stage" HARFBUZZ_SRC="$D/harfbuzz-15.2.0.tar.xz"
 bash -x "$D/harfbuzz-icu-recipe/build.sh"
) > "$D/harfbuzz-icu-build.log" 2>&1
mkdir -p "$D/harfbuzz-source" "$D/harfbuzz-build" "$D/harfbuzz-stage"
tar xf "$D/harfbuzz-15.2.0.tar.xz" --strip-components=1 -C "$D/harfbuzz-source"
