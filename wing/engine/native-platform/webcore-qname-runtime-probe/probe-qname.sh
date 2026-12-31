#!/usr/bin/env bash
# Real upstream qualified-name integration compile/link probe. A nonzero link
# result must remain a failure, not a claimed native runtime or stubbed success.
set -euo pipefail
if [ "$#" != 4 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK BRIDGE_OUTPUT ACTUAL_DOM_DERIVED OUTPUT_DIR" >&2; exit 2; fi
W=$(realpath "$1"); P=$(realpath "$2"); DOM=$(realpath "$3"); D=$(realpath -m "$4")
R=$(dirname "$W"); WC="$W/wpewebkit-2.54.5/Source/WebCore"; SK="$W/wpewebkit-2.54.5/Source/ThirdParty/skia"
B="$W/configure-jsc-native"; H="$R/gtk-lane-work/deps/system/include"; L="$R/gtk-lane-work/deps/system/lib"
here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
mkdir -p "$D"
test -f "$P/ThreadGlobalData.compile-only.o"
test -f "$P/FontPlatformDataSkia.compile-only.o"
test -f "$P/font-dom-generated/CSSValueKeywords.h"
mapfile -t dirs < <(python3 - "$WC" <<'PY'
import pathlib,re,sys
wc=pathlib.Path(sys.argv[1]); text=(wc/'CMakeLists.txt').read_text(); block=re.search(r'^set\(WebCore_PRIVATE_INCLUDE_DIRECTORIES\s+(.*?)\)',text,re.M|re.S).group(1)
for tok in re.findall(r'"\$\{WEBCORE_DIR\}([^"]*)"',block):
    p=wc/tok.lstrip('/')
    if p.is_dir(): print(str(p))
PY
)
flags=(-DUSE_HARFBUZZ=1 -I"$P/font-dom-generated" -I"$P/font-dom-headers" -I"$WC/platform/graphics/harfbuzz" -I"$WC/platform/graphics/filters/skia" -I"$H/harfbuzz" -I"$H" -I"$H/freetype2" -I"$P/profile" -I"$P/headers/Skia" -I"$SK" -I"$WC/platform/graphics/skia" -DSK_BUILD_FOR_UNIX -DSK_RELEASE -DSK_R32_SHIFT=16 -DSK_DISABLE_TRACING -DSK_DISABLE_LEGACY_INIT_DECODERS -DSK_DISABLE_LEGACY_IMAGE_READBUFFER -DSK_DISABLE_LEGACY_PNG_WRITEBUFFER -DSK_DISABLE_LEGACY_GL_MAKE_NATIVE_INTERFACE -DSK_DISABLE_WEBGL_INTERFACE -DSK_ENABLE_OPTIMIZE_SIZE -DSKCMS_PORTABLE -std=c++23 -O2 -DNDEBUG -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBCORE=1 -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$P/headers" -I"$P/headers/WebCore" -I"$P/font-dom-headers/WebCore" -I"$DOM" -I"$WC/PAL" -I"$W/staged/system/include")
for dir in "${dirs[@]}"; do flags+=(-I"$dir"); done
# Compile PAL with its own header and config priority; it is not WebCore's
# similarly named ThreadGlobalData header.
"$W/target-cxx" -I"$WC/PAL" -I"$WC/PAL/pal" -I"$WC/PAL/pal/text" -DBUILDING_PAL=1 "${flags[@]}" -c "$WC/PAL/pal/ThreadGlobalData.cpp" -o "$D/PALThreadGlobalData.o"
"$W/target-cxx" -I"$WC/PAL" -I"$WC/PAL/pal" -I"$WC/PAL/pal/text" -DBUILDING_PAL=1 "${flags[@]}" -c "$WC/PAL/pal/text/TextCodecICU.cpp" -o "$D/PALTextCodecICU.o"
sources=(platform/ThreadTimers.cpp platform/MainThreadSharedTimer.cpp platform/Timer.cpp platform/graphics/FontCache.cpp platform/MIMETypeRegistry.cpp loader/cache/CachedResourceRequestInitiatorTypes.cpp dom/QualifiedName.cpp dom/QualifiedNameCache.cpp platform/CommonAtomStrings.cpp platform/graphics/skia/SkiaSystemFallbackFontCache.cpp platform/graphics/skia/SkiaHarfBuzzFont.cpp platform/graphics/FontCascadeFonts.cpp platform/graphics/skia/FontCustomPlatformDataSkia.cpp)
pids=(); objects=("$D/PALThreadGlobalData.o" "$D/PALTextCodecICU.o")
for s in "${sources[@]}"; do
  n=$(basename "$s" .cpp)
  objects+=("$D/$n.o")
  "$W/target-cxx" "${flags[@]}" -c "$WC/$s" -o "$D/$n.o" &
  pids+=("$!")
  if (( ${#pids[@]} >= 4 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
pids=()
for n in Namespace NodeName EventNames HTMLNames SVGNames MathMLNames XLinkNames XMLNames XMLNSNames TagName; do
  objects+=("$D/$n.o")
  "$W/target-cxx" "${flags[@]}" -c "$DOM/$n.cpp" -o "$D/$n.o" &
  pids+=("$!")
  if (( ${#pids[@]} >= 4 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$W/target-cxx" "${flags[@]}" -c "$here/qname-witness.cpp" -o "$D/qname-witness.o"
objects+=("$D/qname-witness.o")
# Independently capture the actual dependency preventing Font.cpp from compiling.
if "$W/target-cxx" "${flags[@]}" -c "$WC/platform/graphics/Font.cpp" -o "$D/Font.o" >"$D/font-compile.log" 2>&1; then
  objects+=("$D/Font.o")
fi
# Do not hide a linker failure. No symbols or missing platform headers are replaced.
bridge=()
for f in "$P/"*.o; do case "$f" in */witness.o|*.compile-only.o) continue;; esac; bridge+=("$f"); done
"$W/target-cxx" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-debug -o "$D/qname-native" "${objects[@]}" "$P/ThreadGlobalData.compile-only.o" "$P/FontPlatformDataSkia.compile-only.o" "${bridge[@]}" -Wl,--start-group "$W/skia-native-cpu/libSkiaCPU.a" "$L/libfontconfig.a" "$L/libfreetype.a" "$L/libharfbuzz.a" "$L/libjpeg.a" "$L/libpng.a" "$L/libexpat.a" "$L/libz.a" "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a" >"$D/link.log" 2>&1
