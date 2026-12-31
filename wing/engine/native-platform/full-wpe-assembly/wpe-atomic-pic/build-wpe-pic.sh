#!/usr/bin/env bash
# Genuine libwpe 1.16.3 PIC static archive for the full native WPE shared-link profile.
# Usage: build-wpe-pic.sh RESUME_DIR NEW_WORKDIR
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR NEW_WORKDIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath -m "$2")
W="$R/wpe-native-work"; SDK="$R/self-memory-work/os/tools/sdk"
S="$R/sysroot-strict-sdk"; P="$R/runtime-strict/packages"; B="$R/runtime/packages/builtins"
C="$R/host/QtRestore/host-python/cmake/data/share/cmake-3.31/Modules"
source "$R/env.sh"
L="$DUNIT_LLVM_BIN"; test ! -e "$D"; mkdir -p "$D/source" "$D/build/headers/EGL" "$D/build/headers/KHR"
printf '%s  %s\n' c880fa8d607b2aa6eadde7d6d6302b1396ebc38368fe2332fa20e193c7ee1420 "$W/libwpe-1.16.3.tar.xz" | sha256sum -c -
tar xf "$W/libwpe-1.16.3.tar.xz" --strip-components=1 -C "$D/source"
# The SDK's officially supported CMake static-native compile profile explicitly accepts -fPIC.
# This preserves the qualified static runtime input fingerprints and C/C++ ABI.
python3 "$SDK/dunit_cxx_runtime_project.py" --mode static --cmake-static-native --cmake-abi-modules "$C" \
 --sysroot "$S" --source-root "$D/source" --llvm-bin "$L" \
 --libcxx-package "$P/libcxx" --libcxxabi-package "$P/libcxxabi" --libunwind-package "$P/libunwind" \
 --builtins-package "$B" --output "$D/profile"
python3 - "$R/pb-validation/libwpe/runtime-inputs.json" "$D/profile/runtime.json" <<'PY'
import json,sys
e=json.load(open(sys.argv[1])); p=json.load(open(sys.argv[2])); assert p['profile']=='dunit-cxx20-runtime-cmake-static-native'
for k in ('inputs','llvm_version','mode','source_sha256','target'): assert p[k]==e[k], k
print('Exact native libwpe runtime fingerprints match static recipe')
PY
cp "$W/headers/EGL/eglplatform.h" "$D/build/headers/EGL/"
cp "$W/headers/KHR/khrplatform.h" "$D/build/headers/KHR/"
cd "$D/build"
sha256sum -c <<'HASH'
25b5391655effcf363a38fa00c3154f356a3eab3d35dc067847875513cf1e441  headers/EGL/eglplatform.h
7b1e01aaa7ad8f6fc34b5c7bdf79ebf5189bb09e2c4d2e79fc5d350623d11e83  headers/KHR/khrplatform.h
HASH
# Same genuine upstream source set and platform flags as qualified libwpe static recipe.
# Only position-independent object emission differs. No guest or test link in this build.
for name in alloc input-xkb key-unicode pasteboard process renderer-backend-egl renderer-host version view-backend gamepad loader-static; do
 "$D/profile/dunit-runtime-cc" -I../source/include -I../source/src -Iheaders -DEGL_NO_PLATFORM_SPECIFIC_TYPES -DWPE_COMPILATION -std=c17 -O2 -Wall -fPIC -c "../source/src/$name.c" -o "$name.o"
done
for name in pasteboard-generic pasteboard-noop; do
 "$D/profile/dunit-runtime-cxx" -I../source/include -I../source/src -Iheaders -DEGL_NO_PLATFORM_SPECIFIC_TYPES -DWPE_COMPILATION -std=c++20 -O2 -Wall -fPIC -c "../source/src/$name.cpp" -o "$name.o"
done
LC_ALL=C; export LC_ALL
"$L/llvm-ar" rcsD libwpe-1.0.a ./*.o
install -d "$D/stage/system/lib" "$D/stage/system/include/wpe-1.0/wpe" "$D/stage/system/lib/pkgconfig" "$D/stage/system/share/licenses/libwpe"
install -m 644 libwpe-1.0.a "$D/stage/system/lib/"
install -m 644 ../source/include/wpe/*.h "$D/stage/system/include/wpe-1.0/wpe/"
install -m 644 ../source/COPYING ../source/src/key-unicode.c "$D/stage/system/share/licenses/libwpe/"
install -m 644 "$W/recipe-stage/system/lib/pkgconfig/wpe-1.0.pc" "$D/stage/system/lib/pkgconfig/"
