#!/usr/bin/env bash
# Compile-only; no full DOM/font runtime or WPE claim.
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK WITNESS_OUTPUT GPERF" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath "$2"); G=$(realpath "$3"); R=$(dirname "$W")
WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$D/webcore-probe-flags.sh"
defs=$(awk '/^#define (ENABLE_|USE_).* 1$/ {printf "%s ",$2}' "$D/coherent-profile/cmakeconfig.h")
(cd "$D/generated"; cp "$WC/css/CSSPseudoSelectors.json" .; python3 "$WC/css/scripts/process-css-pseudo-selectors.py" --defines "$defs" --gperf-executable "$G"; cp "$WC/css/CSSProperties.json" .; python3 "$WC/css/scripts/process-css-properties.py" --defines "$defs" --gperf-executable "$G")
for f in "$D/generated/"*.h; do ln -sf "$f" "$D/platform-headers/WebCore/$(basename "$f")"; done
mkdir -p "$D/font-compile-only"
pids=()
for src in platform/graphics/Font.cpp platform/graphics/FontCascadeCache.cpp platform/ThreadGlobalData.cpp platform/graphics/FontCache.cpp platform/graphics/FontPlatformData.cpp platform/graphics/skia/FontPlatformDataSkia.cpp platform/graphics/skia/FontCacheSkia.cpp platform/ThreadTimers.cpp platform/MainThreadSharedTimer.cpp platform/Timer.cpp; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" "${flags[@]}" -c "$WC/$src" -o "$D/font-compile-only/$n.o" &
 pids+=("$!")
 if (( ${#pids[@]} >= 4 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
