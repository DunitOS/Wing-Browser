#!/usr/bin/env bash
# Rebuild actual font/thread dependencies in the exact coherent native DOM profile.
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 RESUME_DIR IDL_WORK_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); I=$(realpath "$2"); D=$(realpath -m "$3"); W="$R/webkit-native-work"; WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$R\/webcore-real-platform-work\/wtf-glib-build\/JavaScriptCore\/PrivateHeaders}")
test -f "$I/exact-generated/JSNode.h"
test -f "$I/builtins/WebCoreJSBuiltins.h"
mkdir -p "$D/headers/WebCore" "$D/objects"
for f in AccessibilityAtspi AccessibilityAtspiEnums AccessibilityObjectAtspi AccessibilityRootAtspi; do ln -sf "$WC/accessibility/atspi/$f.h" "$D/headers/WebCore/$f.h"; done
python3 - "$I" "$D" <<'PYLINK'
from pathlib import Path
import sys
p,d=map(Path,sys.argv[1:]);
for src in (p/'exact-generated',p/'builtins'):
    for f in src.glob('*.h'):
        l=d/'headers/WebCore'/f.name
        if l.is_symlink(): l.unlink()
        l.symlink_to(f)
PYLINK
# ThreadGlobalData.cpp is separately rebuilt with the names/cache module.
sources=(platform/graphics/Font.cpp platform/graphics/FontCascadeCache.cpp platform/graphics/FontCache.cpp platform/graphics/FontPlatformData.cpp platform/graphics/skia/FontPlatformDataSkia.cpp platform/graphics/skia/FontCacheSkia.cpp platform/ThreadTimers.cpp platform/MainThreadSharedTimer.cpp platform/Timer.cpp platform/graphics/FontCascadeDescription.cpp platform/graphics/FontCascadeFonts.cpp platform/graphics/FontDescription.cpp platform/graphics/FontRanges.cpp)
pids=(); names=(); failed=0
for src in "${sources[@]}"; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$D/headers" -I"$I/exact-generated" -I"$I/builtins" -I"$W/webkit-deps/system/include/libxml2" -I"$R/webkit-xslt-work/pb-stage1/system/include" "${flags[@]}" -I"$R/webcore-real-platform-work/wtf-glib-build/JavaScriptCore/Headers" -c "$WC/$src" -o "$D/objects/$n.o" >"$D/objects/$n.log" 2>&1 &
 pids+=("$!"); names+=("$n")
 if (( ${#pids[@]} >= 2 )); then for i in "${!pids[@]}"; do if wait "${pids[$i]}"; then echo "PASS ${names[$i]}"; else failed=1; echo "FAIL ${names[$i]}"; fi; done; pids=(); names=(); fi
done
for i in "${!pids[@]}"; do if wait "${pids[$i]}"; then echo "PASS ${names[$i]}"; else failed=1; echo "FAIL ${names[$i]}"; fi; done
exit "$failed"
