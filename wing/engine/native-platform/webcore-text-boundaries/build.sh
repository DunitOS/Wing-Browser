#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK OUTPUT_DIR" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath -m "$2"); R=$(dirname "$W"); WC="$W/wpewebkit-2.54.5/Source/WebCore"; B="$W/configure-jsc-native"; here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
mkdir -p "$D"
bash "$here/make-profile.sh" "$W" "$D"
python3 "$here/stage-headers.py" "$WC" "$D"
# ABI-sensitive StringView has an extra pointer when assertions are enabled.
# Match the existing Release WTF archive, not a debug/release mixture.
flags=(-std=c++23 -O2 -DNDEBUG -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBCORE=1 -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$WC/platform/text" -I"$WC/platform/graphics" -I"$WC/PAL" -I"$D/headers" -I"$D/headers/WebCore" -I"$W/staged/system/include")
pids=()
for name in TextBoundaries UnicodeHelpers LocaleToScriptMapping BidiContext UnicodeBidi; do
    "$W/target-cxx" "${flags[@]}" -c "$WC/platform/text/$name.cpp" -o "$D/$name.o" &
    pids+=("$!")
    if (( ${#pids[@]} >= 3 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$W/target-cxx" "${flags[@]}" -c "$here/witness.cpp" -o "$D/witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$D/text-boundaries-native" "$D"/{TextBoundaries,UnicodeHelpers,LocaleToScriptMapping,BidiContext,UnicodeBidi,witness}.o "$D/profile/icu-data.o" -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
