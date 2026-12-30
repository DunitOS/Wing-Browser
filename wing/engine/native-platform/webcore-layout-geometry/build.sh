#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK OUTPUT_DIR" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath -m "$2"); R=$(dirname "$W"); WC="$W/wpewebkit-2.54.5/Source/WebCore"; B="$W/configure-jsc-native"; here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
mkdir -p "$D"
python3 "$here/stage-headers.py" "$WC" "$D"
flags=(-std=c++23 -O2 -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBCORE=1 -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$WC/platform/graphics" -I"$WC/platform/graphics/transforms" -I"$D/headers" -I"$D/headers/WebCore" -I"$WC/PAL" -I"$W/staged/system/include")
files=(platform/LayoutUnit.cpp
platform/graphics/LayoutRect.cpp
platform/graphics/LayoutPoint.cpp
platform/graphics/LayoutSize.cpp
platform/graphics/FloatRect.cpp
platform/graphics/IntRect.cpp
platform/graphics/FloatPoint.cpp
platform/graphics/FloatQuad.cpp
platform/graphics/FloatSize.cpp
platform/graphics/IntPoint.cpp
platform/graphics/IntSize.cpp
platform/graphics/transforms/TransformationMatrix.cpp
platform/graphics/transforms/AffineTransform.cpp
platform/graphics/GeometryUtilities.cpp
platform/graphics/Region.cpp
platform/graphics/FloatPoint3D.cpp
platform/graphics/DoublePoint.cpp
platform/graphics/DoubleSize.cpp)
objs=()
pids=()
for f in "${files[@]}"; do
    obj="$D/$(basename "$f" .cpp).o"
    objs+=("$obj")
    "$W/target-cxx" "${flags[@]}" -c "$WC/$f" -o "$obj" &
    pids+=("$!")
    if (( ${#pids[@]} >= 3 )); then
        for pid in "${pids[@]}"; do wait "$pid"; done
        pids=()
    fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$W/target-cxx" "${flags[@]}" -c "$here/witness.cpp" -o "$D/witness.o"
objs+=("$D/witness.o")
# Sort the known objects so link order is deterministic regardless of jobs.
mapfile -t objs < <(printf '%s\n' "${objs[@]}" | LC_ALL=C sort)
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$D/geometry-native" "${objs[@]}" -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
