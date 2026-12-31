#!/usr/bin/env bash
# Genuine compiler-rt libatomic 23.1.5 PIC archive for native WPE shared-link profile.
# Usage: build-atomic-pic.sh RESUME_DIR NEW_WORKDIR
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR NEW_WORKDIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath -m "$2")
S="$R/sysroot-strict-sdk"; C="$R/llvm-source/llvm-project-23.1.5.src/compiler-rt"; A="$C/lib/builtins"
source "$R/env.sh"; L="$DUNIT_LLVM_BIN"; test ! -e "$D"; mkdir -p "$D"
printf '%s  %s\n' 4c018503f82c25b84898206260c2347ff4b5e54f61a284d550953e2e30b3a138 "$S/lib/libc.a" | sha256sum -c -
printf '%s  %s\n' 49460e687fa4d9c32321ade9d06f70740f9389183028922d97d06db97e9c581d "$A/atomic.c" 1bb51fc4748e44a6026c5546fa0526e71e5cf7c5111d46a8bbcd9dcb5c125cef "$A/assembly.h" | sha256sum -c -
"$L/clang" --version | grep -q '23.1.5'
resource=$("$L/clang" -print-resource-dir)
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH LIBRARY_PATH
cd "$D"
# Exact existing recipe compile options, except emit PIC for the downstream shared link.
"$L/clang" --target=x86_64-unknown-dunit --no-default-config --sysroot="$S" -nostdinc -D__DUNIT__=1 -D_GNU_SOURCE -fno-stack-protector -fPIC -isystem "$S/include" -isystem "$resource/include" -O2 -D_LIBATOMIC_USE_PTHREAD=1 -I"$A" -c "$A/atomic.c" -o atomic.o
"$L/llvm-ar" csrD libatomic.a atomic.o
install -d "$D/stage/system/lib" "$D/stage/system/share/licenses/libatomic"
install -m 644 libatomic.a "$D/stage/system/lib/"
install -m 644 "$C/LICENSE.TXT" "$D/stage/system/share/licenses/libatomic/"
