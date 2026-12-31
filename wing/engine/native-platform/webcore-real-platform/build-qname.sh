#!/usr/bin/env bash
# Real upstream qualified-name runtime witness on the coherent GLib profile.
set -euo pipefail
if [ "$#" != 4 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK GLIB_WTF_BUILD ACTUAL_DOM_DERIVED WITNESS_OUTPUT" >&2; exit 2; fi
W=$(realpath "$1"); B=$(realpath "$2"); DOM=$(realpath "$3"); D=$(realpath "$4")
R=$(dirname "$W"); WC="$W/wpewebkit-2.54.5/Source/WebCore"; S="$W/wpewebkit-2.54.5/Source"; F="$R/gtk-lane-work/deps/system/lib"; L="$W/webkit-deps/system/lib"
here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
source "$D/webcore-probe-flags.sh"
test -f "$D/font-compile-only/Font.o"
test -f "$D/font-compile-only/FontCascadeCache.o"
test -f "$D/generated/CSSPropertyNames.h"
test "$(sha256sum "$W/skia-native-cpu/libSkiaCPU.a" | cut -d' ' -f1)" = 52b00308d31421d4547b1d78912caf8eeb0a8fa233186d76a35a87f3c4a372a7
mkdir -p "$D/qname"
for n in PALThreadGlobalData PALTextCodecICU; do
 case "$n" in PALThreadGlobalData) src="$WC/PAL/pal/ThreadGlobalData.cpp";; *) src="$WC/PAL/pal/text/TextCodecICU.cpp";; esac
 "$W/target-cxx" -I"$WC/PAL" -I"$WC/PAL/pal" -I"$WC/PAL/pal/text" -DBUILDING_PAL=1 "${flags[@]}" -c "$src" -o "$D/qname/$n.o"
done
pids=()
sources=(platform/MIMETypeRegistry.cpp loader/cache/CachedResourceRequestInitiatorTypes.cpp dom/QualifiedName.cpp dom/QualifiedNameCache.cpp platform/CommonAtomStrings.cpp platform/graphics/skia/SkiaSystemFallbackFontCache.cpp platform/graphics/skia/SkiaHarfBuzzFont.cpp platform/graphics/FontCascadeFonts.cpp platform/graphics/skia/FontCustomPlatformDataSkia.cpp platform/graphics/FontRanges.cpp platform/graphics/displaylists/DisplayList.cpp platform/graphics/skia/SkiaHarfBuzzFontCache.cpp platform/graphics/SystemFontDatabase.cpp platform/graphics/FontFeatureValues.cpp platform/graphics/FontDescription.cpp platform/graphics/skia/FontDescriptionSkia.cpp platform/graphics/skia/FontRenderOptionsSkia.cpp platform/graphics/skia/FontVariationsSkia.cpp platform/text/TextFlags.cpp platform/graphics/FontSelectionAlgorithm.cpp platform/graphics/skia/FontSkia.cpp platform/graphics/Gradient.cpp platform/graphics/Pattern.cpp platform/graphics/SystemFallbackFontCache.cpp platform/graphics/opentype/OpenTypeMathData.cpp platform/graphics/FontCascadeDescription.cpp)
for src in "${sources[@]}"; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" "${flags[@]}" -c "$WC/$src" -o "$D/qname/$n.o" &
 pids+=("$!")
 if (( ${#pids[@]} >= 5 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
pids=()
# These sources include real vendored ANGLE GLES declarations through the
# texture mapper header graph. No GL driver/runtime is claimed or linked.
for src in platform/graphics/displaylists/DisplayListItems.cpp platform/graphics/skia/PathSkia.cpp platform/graphics/SourceImage.cpp; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" -I"$S/ThirdParty/ANGLE/include" "${flags[@]}" -c "$WC/$src" -o "$D/qname/$n.o" &
 pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
pids=()
for n in Namespace NodeName EventNames HTMLNames SVGNames MathMLNames XLinkNames XMLNames XMLNSNames TagName; do
 "$W/target-cxx" "${flags[@]}" -c "$DOM/$n.cpp" -o "$D/qname/$n.o" &
 pids+=("$!")
 if (( ${#pids[@]} >= 5 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$W/target-cxx" "${flags[@]}" -c "$here/qname-witness.cpp" -o "$D/qname/witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-debug -o "$D/coherent-qname-native" "$D/qname/"*.o "$D/font-compile-only/"*.o -Wl,--start-group "$W/skia-native-cpu/libSkiaCPU.a" "$F/libfontconfig.a" "$F/libfreetype.a" "$F/libharfbuzz.a" "$F/libjpeg.a" "$F/libpng.a" "$F/libexpat.a" "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$L/libgio-2.0.a" "$L/libgobject-2.0.a" "$L/libffi-call.a" "$L/libgmodule-2.0.a" "$L/libglib-2.0.a" "$L/libpcre2-8.a" "$L/libz.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" "$R/sysroot-strict-sdk/lib/libdl.a" -Wl,--end-group
