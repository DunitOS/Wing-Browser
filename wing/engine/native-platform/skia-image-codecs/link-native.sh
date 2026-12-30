#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
W="$R/webkit-native-work"
D="$R/gtk-lane-work/deps/system/lib"
source "$R/env.sh"
"$W/target-cxx" $(cat "$W/skia-native-cpu/flags.txt") -c codec-witness.cpp -o codec-witness.o
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o codec-witness codec-witness.o -Wl,--start-group "$W/skia-native-cpu/libSkiaCPU.a" "$D/libjpeg.a" "$D/libpng.a" "$D/libz.a" "$D/libfreetype.a" "$D/libfontconfig.a" "$D/libexpat.a" "$W/atomic/libatomic.a" -Wl,--end-group
