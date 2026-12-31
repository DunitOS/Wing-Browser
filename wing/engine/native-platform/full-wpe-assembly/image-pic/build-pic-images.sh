#!/bin/bash
set -euo pipefail
R=$(realpath "$1"); D=$(realpath "$2"); source "$R/env.sh"
export DUNIT_SYSROOT="$R/sysroot-strict-sdk" DUNIT_NATIVE_CC="$R/source/dunit-os/tools/dunit-native-cc" DUNIT_ZLIB_PREFIX="$R/gtk-lane-work/deps/system" DESTDIR="$D/stage" JOBS=2
export LIBWEBP_SRC="$R/webkit-webpdemux-work/libwebp-1.6.0.tar.gz" LIBJPEG_TURBO_SRC="$D/source/libjpeg-turbo-3.2.2.tar.gz" LIBPNG_SRC="$D/source/libpng-1.6.59.tar.gz"
for n in "$@"; do :; done
shift 2
for name in "$@"; do
  bash "$D/recipe/$name/build.sh" >"$D/logs/$name.log" 2>&1
  echo "PASS $name"
done
