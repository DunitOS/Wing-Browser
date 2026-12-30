#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
FONT=/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf
printf '54bf827eb99404e8f430c330ad30f063334f637eba0109b6a18d4f566a8e9dd8  %s\n' "$FONT" | sha256sum -c
read -r -a flags < flags.txt
W=../webkit-native-work
D=../gtk-lane-work/deps/system
"$W/target-cxx" "${flags[@]}" -isystem "$D/include/harfbuzz" -isystem "$W/staged/system/include" -c witness/shape-witness.cpp -o witness/shape-witness.o
"$W/target-cc" -c witness/font.S -o witness/font.o
"$W/target-cxx" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-all -o witness/shape-witness witness/shape-witness.o witness/font.o -Wl,--start-group libSkiaCPU.a "$D/lib/libfontconfig.a" "$D/lib/libfreetype.a" "$D/lib/libharfbuzz.a" "$W/staged/system/lib/libharfbuzz-icu.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$D/lib/libjpeg.a" "$D/lib/libpng.a" "$D/lib/libexpat.a" "$D/lib/libz.a" -Wl,--end-group "$W/atomic/libatomic.a"
file witness/shape-witness
stat -c '%s bytes' witness/shape-witness
sha256sum witness/shape-witness
