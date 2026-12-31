#!/usr/bin/env bash
# Genuine native PIC builds; no guest execution or individual component tests.
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath -m "$2"); W="$R/webkit-native-work"
here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
export DUNIT_SYSROOT="$R/sysroot-strict-sdk" DUNIT_BUILTINS="$R/runtime/packages/builtins/libclang_rt.builtins-x86_64.a"
mkdir -p "$D"
if [[ "$D" != "$here" ]]; then cp -a "$here/recipe" "$D/recipe"; fi
GPG_ERROR_SRC="$W/libgpg-error-1.62.tar.bz2" DESTDIR="$D/gpg-stage" JOBS=2 bash "$here/recipe/libgpg-error/build.sh" > "$D/gpg-build.log" 2>&1
GCRYPT_SRC="$W/libgcrypt-1.12.5.tar.bz2" DUNIT_DEP_PREFIX="$D/gpg-stage/system" DESTDIR="$D/gcrypt-stage" JOBS=2 bash "$here/recipe/libgcrypt/build.sh" > "$D/gcrypt-build.log" 2>&1
python3 "$here/record-proof.py" "$R" "$D" > "$D/proof.json"
