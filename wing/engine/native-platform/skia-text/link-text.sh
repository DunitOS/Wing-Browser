#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
FONT=/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf
printf '54bf827eb99404e8f430c330ad30f063334f637eba0109b6a18d4f566a8e9dd8  %s\n' "$FONT" | sha256sum -c
read -r -a flags < flags.txt
../target-cxx "${flags[@]}" -c text-native/text-witness.cpp -o text-native/text-witness.o
../target-cc -c text-native/font.S -o text-native/font.o
D=../../gtk-lane-work/deps/system/lib
../target-cxx -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-all -o text-native/text-witness text-native/text-witness.o text-native/font.o -Wl,--start-group libSkiaCPU.a "$D/libfontconfig.a" "$D/libfreetype.a" "$D/libharfbuzz.a" "$D/libjpeg.a" "$D/libpng.a" "$D/libexpat.a" "$D/libz.a" -Wl,--end-group ../atomic/libatomic.a
file text-native/text-witness
stat -c '%s bytes' text-native/text-witness
sha256sum text-native/text-witness
