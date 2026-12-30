#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
D=../../gtk-lane-work/deps/system/lib
../target-cxx -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-all -o raster-witness raster-witness.o -Wl,--start-group libSkiaCPU.a "$D/libfontconfig.a" "$D/libfreetype.a" "$D/libharfbuzz.a" "$D/libjpeg.a" "$D/libpng.a" "$D/libexpat.a" "$D/libz.a" -Wl,--end-group ../atomic/libatomic.a
file raster-witness
stat -c '%s bytes' raster-witness
sha256sum raster-witness
