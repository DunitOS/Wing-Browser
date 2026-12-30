#!/bin/bash
# Build the one changed Dunit musl object against the genuine source tree.
# The strict SDK archive is copied locally; no shared toolchain files changed.
set -euo pipefail
W=$(cd "$(dirname "$0")" && pwd)
R=$(dirname "$W")
source "$R/env.sh"
mkdir -p "$W/build"
cd "$W/build"
if [ ! -f config.mak ]; then
    ../musl/configure --target=x86_64-dunit --syslibdir=/system/lib --prefix="$W/sysroot" CC=cc AR=ar RANLIB=ranlib
fi
make -j2 obj/src/process/posix_spawn.lo
cp "$R/sysroot-strict-sdk/lib/libc.a" "$W/libc-signal.a"
ar rcsD "$W/libc-signal.a" obj/src/process/posix_spawn.lo
test "$(ar t "$W/libc-signal.a" | grep -c '^posix_spawn.lo$')" = 1
cd "$R"
"$R/webkit-native-work/target-cc" -O2 -Wall -Wextra -Werror -Wl,--gc-sections -Wl,--strip-all "$W/spawn-signals-witness.c" "$W/build/obj/src/process/posix_spawn.lo" -o "$W/spawn-signals-witness"
sha256sum "$W/build/obj/src/process/posix_spawn.lo" "$W/libc-signal.a" "$W/spawn-signals-witness"
