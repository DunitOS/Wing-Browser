#!/bin/bash
set -euo pipefail
: "${TARGET_CXX:?strict Dunit target compiler}"
: "${SKIA_FLAGS:?path to qualified Skia profile flags.txt}"
: "${SKIA_ARCHIVE:?qualified libSkiaCPU.a}"
: "${SDK_ARCHIVE:?qualified sealed libwing-sdk-sealed.a from wing-native-mixed}"
: "${TARGET_LIB_DIR:?native raster dependency directory}"
: "${OUT_DIR:?build output}"
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT_DIR"
read -ra flags < "$SKIA_FLAGS"
"$TARGET_CXX" "${flags[@]}" -Wall -Werror -I"$here" -c "$here/skia-sdk-paint.cpp" -o "$OUT_DIR/paint.o"
"$TARGET_CXX" "${flags[@]}" -Wall -Werror -I"$here" -c "$here/skia-sdk-witness.cpp" -o "$OUT_DIR/witness.o"
"$TARGET_CXX" -Wl,--gc-sections -Wl,--icf=safe "$OUT_DIR/witness.o" "$OUT_DIR/paint.o" "$SDK_ARCHIVE" \
   -Wl,--start-group "$SKIA_ARCHIVE" "$TARGET_LIB_DIR"/lib{fontconfig,freetype,expat,png,jpeg,z}.a -Wl,--end-group \
   -o "$OUT_DIR/wing_skia_witness"
