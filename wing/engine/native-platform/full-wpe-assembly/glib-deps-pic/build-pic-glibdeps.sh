#!/bin/bash
set -euo pipefail
R=$(realpath "$1"); D=$(realpath "$2"); source "$R/env.sh"
export DUNIT_SYSROOT="$R/sysroot-strict-sdk" DUNIT_NATIVE_CC="$R/source/dunit-os/tools/dunit-native-cc" DESTDIR="$D/stage" JOBS=2
export PCRE2_TARBALL="$D/source/pcre2-10.50.tar.gz" LIBFFI_SRC="$D/source/libffi-3.8.3.tar.gz"
shift 2
for name in "$@"; do
  bash "$D/recipe/$name/build.sh" >"$D/logs/$name.log" 2>&1
  echo "PASS $name"
done
