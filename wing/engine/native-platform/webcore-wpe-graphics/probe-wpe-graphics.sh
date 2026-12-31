#!/usr/bin/env bash
# Separate compile-only profile: genuine WPE port flags and native Epoxy headers.
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 RESUME_DIR IDL_WORK_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); I=$(realpath "$2"); D=$(realpath "$3"); W="$R/webkit-native-work"; WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$R\/webcore-real-platform-work\/wtf-glib-build\/JavaScriptCore\/PrivateHeaders}")
test -f "$I/exact-generated/JSNode.h"
test -f "$I/builtins/WebCoreJSBuiltins.h"
test -f "$R/gtk-lane-work/deps/system/include/epoxy/gl.h"
mkdir -p "$D" "$I/headers-glib/WebCore"
for f in AccessibilityAtspi AccessibilityAtspiEnums AccessibilityObjectAtspi AccessibilityRootAtspi; do ln -sf "$WC/accessibility/atspi/$f.h" "$I/headers-glib/WebCore/$f.h"; done
for f in "$I"/exact-generated/*.h "$I"/builtins/*.h; do ln -sf "$f" "$I/headers-glib/WebCore/$(basename "$f")"; done
sources=(platform/graphics/skia/GraphicsContextSkia.cpp platform/graphics/GraphicsContext.cpp platform/graphics/GraphicsContextState.cpp platform/graphics/skia/ImageBufferSkiaBackend.cpp platform/graphics/skia/ImageBufferSkiaUnacceleratedBackend.cpp platform/graphics/skia/ImageBufferSkiaSurfaceBackend.cpp platform/graphics/skia/NativeImageSkia.cpp platform/graphics/skia/SkiaUtilities.cpp)
pids=(); failed=0
for src in "${sources[@]}"; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" -DBUILDING_WPE__=1 -DUSE_LIBEPOXY=1 -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$R/gtk-lane-work/deps/system/include" -I"$I/headers-glib" -I"$I/exact-generated" -I"$I/builtins" "${flags[@]}" -c "$WC/$src" -o "$D/$n.o" > "$D/$n.log" 2>&1 &
 pids+=("$!")
 if (( ${#pids[@]} >= 2 )); then for pid in "${pids[@]}"; do wait "$pid" || failed=1; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
