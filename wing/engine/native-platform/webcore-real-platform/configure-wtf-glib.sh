#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK OUTPUT_DIR" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath -m "$2"); R=$(dirname "$W")
source "$R/env.sh"
cmake -S "$W/wpewebkit-2.54.5" -B "$D" -G Ninja \
 -DPORT=JSCOnly -DEVENT_LOOP_TYPE=GLib -DCMAKE_BUILD_TYPE=Release \
 -DCMAKE_TOOLCHAIN_FILE="$W/target-strict-link.cmake" \
 -DENABLE_C_LOOP=ON -DENABLE_JIT=OFF -DENABLE_WEBASSEMBLY=OFF \
 -DENABLE_API_TESTS=OFF -DENABLE_REMOTE_INSPECTOR=OFF -DENABLE_STATIC_JSC=ON \
 -DENABLE_SAMPLING_PROFILER=OFF -DUSE_HEADER_MAPS=OFF \
 -DUSE_LIBBACKTRACE=OFF -DUSE_SYSTEM_MALLOC=ON -DICU_ROOT="$W/staged/system" \
 -DCMAKE_EXE_LINKER_FLAGS="-L$W/atomic" -DCMAKE_SHARED_LINKER_FLAGS="-L$W/atomic" \
 -DRUBY_EXECUTABLE="$W/ruby-wrapper"
ninja -C "$D" -j5 WTF
