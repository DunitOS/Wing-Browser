#!/usr/bin/env bash
# Build PIC variants from exact maintained Dunit PB nghttp2 and libpsl recipes.
# Usage: build-pic-http.sh RESUME_DIR VERIFIED_ORIGINAL_RECIPE_DIR OUTPUT_DIR
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 RESUME_DIR VERIFIED_ORIGINAL_RECIPE_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); O=$(realpath "$2"); D=$(realpath -m "$3")
W="$R/webkit-native-work"; N="$R/webkit-network-work"
source "$R/env.sh"
test ! -e "$D"; mkdir -p "$D"
for f in nghttp2/build.sh nghttp2/patches/0001-dunit-target-name.patch libpsl/build.sh libpsl/proofs/config.h; do cmp "$O/$f" "$R/pb-validation/$f"; done
cp -a "$O" "$D/recipe-pic"
# Same recipes/feature options; edit only object emission flags, retaining all original target verification.
python3 - "$D/recipe-pic" <<'PY'
import sys
from pathlib import Path
D=Path(sys.argv[1]); p=D/'nghttp2/build.sh'; s=p.read_text(); old="CFLAGS='-O2 -ffunction-sections -fdata-sections'"; assert s.count(old)==1; p.write_text(s.replace(old,"CFLAGS='-O2 -ffunction-sections -fdata-sections -fPIC'"))
p=D/'libpsl/build.sh'; s=p.read_text(); old='-O2 -ffunction-sections -fdata-sections -fvisibility=hidden'; assert s.count(old)==1; p.write_text(s.replace(old,old+' -fPIC'))
PY
DUNIT_TARGET_CC="$W/target-cc" DUNIT_TARGET_AR="$DUNIT_LLVM_BIN/llvm-ar" DUNIT_ICU_DEPS="$W/staged" \
 LIBPSL_SRC="$N/libpsl-0.23.3.tar.gz" DESTDIR="$D/psl-stage" sh "$D/recipe-pic/libpsl/build.sh" > "$D/psl-build.log" 2>&1
DUNIT_SYSROOT="$R/sysroot-strict-sdk" DUNIT_NATIVE_CC="$R/self-memory-work/os/tools/dunit-native-cc" \
 NGHTTP2_SRC="$N/nghttp2-1.72.0.tar.xz" DESTDIR="$D/nghttp2-stage" JOBS=2 sh "$D/recipe-pic/nghttp2/build.sh" > "$D/nghttp2-build.log" 2>&1
