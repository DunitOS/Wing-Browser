#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK OUTPUT_DIR" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath -m "$2"); R=$(dirname "$W")
WC="$W/wpewebkit-2.54.5/Source/WebCore"; B="$W/configure-jsc-native"; S="$WC/PAL/pal/text"
here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
mkdir -p "$D/profile"
full="$W/icu/source/data/in/icudt79l.dat"; base="$W/witness-i18n/icudt79l.dat"
test "$(sha256sum "$full" | cut -d' ' -f1)" = 208a8392975e81a351fd9e3759f7a2c7a5659c97ef258c7a7435e2d9c31a61ce
test "$(sha256sum "$base" | cut -d' ' -f1)" = c2788bf8e8d07fb1869367bb92e79b11e22143f5499f935e7b90ff661e35b5c3
"$W/icupkg-host-wrapper" -l "$full" | sort >"$D/profile/full.txt"
"$W/icupkg-host-wrapper" -l "$base" >"$D/profile/base.txt"
( cat "$D/profile/base.txt"; grep '\.cnv$' "$D/profile/full.txt" ) | sort -u >"$D/profile/keep.txt"
comm -23 "$D/profile/full.txt" "$D/profile/keep.txt" >"$D/profile/remove.txt"
"$W/icupkg-host-wrapper" -r "$D/profile/remove.txt" "$full" "$D/profile/icudt79l.dat"
test "$(sha256sum "$D/profile/icudt79l.dat" | cut -d' ' -f1)" = 37fe8f3f1e937b28dca80f15d1b011793878fb78f68493c5833dd984680e8dce
(cd "$D/profile"; "$W/target-cc" -c "$here/icu-data.S" -o icu-data.o; "$DUNIT_LLVM_BIN/llvm-ar" rcsD libicudata.a icu-data.o)
flags=(-std=c++23 -O2 -DNDEBUG -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_PAL=1 -I"$WC/PAL" -I"$WC/PAL/pal" -I"$S" -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$W/staged/system/include")
names=(EncodingTables TextCodec TextCodecCJK TextCodecLatin1 TextCodecReplacement TextCodecSingleByte TextCodecUTF16 TextCodecUTF8 TextCodecUserDefined)
objects=(); pids=()
for n in "${names[@]}"; do
  objects+=("$D/$n.o")
  "$W/target-cxx" "${flags[@]}" -c "$S/$n.cpp" -o "$D/$n.o" &
  pids+=("$!")
  if (( ${#pids[@]} >= 4 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$W/target-cxx" "${flags[@]}" -c "$here/witness.cpp" -o "$D/witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$D/codec-native" "${objects[@]}" "$D/witness.o" -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$D/profile/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
