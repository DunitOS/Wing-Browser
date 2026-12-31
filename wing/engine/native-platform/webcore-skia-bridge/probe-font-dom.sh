#!/usr/bin/env bash
# Independent compile-only probe. No font cache, thread timers or DOM runtime claim.
set -euo pipefail
if [ "$#" != 4 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK BRIDGE_OUTPUT ACTUAL_DOM_DERIVED GPERF" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath "$2"); DOM=$(realpath "$3"); G=$(realpath "$4")
R=$(dirname "$W"); WC="$W/wpewebkit-2.54.5/Source/WebCore"; SK="$W/wpewebkit-2.54.5/Source/ThirdParty/skia"
B="$W/configure-jsc-native"; H="$R/gtk-lane-work/deps/system/include"
source "$R/env.sh"
test -f "$D/profile/cmakeconfig.h"
test -f "$H/harfbuzz/hb.h"
test -f "$DOM/EventNames.h"
test -f "$DOM/Settings.h"
test -f "$DOM/WebKitFontFamilyNames.h"
mkdir -p "$D/font-dom-generated" "$D/font-dom-headers/WebCore"
python3 - "$WC" "$D/font-dom-headers/WebCore" <<'PY'
import re,sys,pathlib
wc=pathlib.Path(sys.argv[1]); dest=pathlib.Path(sys.argv[2])
text=(wc/'platform/Skia.cmake').read_text()
listing=re.search(r'list\(APPEND WebCore_PRIVATE_FRAMEWORK_HEADERS\s+(.*?)\)',text,re.S).group(1).split()
for line in listing:
 p=wc/line
 assert p.is_file(),p
 (dest/p.name).symlink_to(p)
PY
# Generate the same real CSS keyword header from the base isolated feature set.
defs=$(awk '/^#define (ENABLE_|USE_).* 1$/ {printf "%s ",$2}' "$D/profile/cmakeconfig.h")
(cd "$D/font-dom-generated"; cat "$WC/css/CSSValueKeywords.in" "$WC/css/SVGCSSValueKeywords.in" > CSSValueKeywords.in; python3 "$WC/css/scripts/process-css-values.py" --defines "$defs" --gperf-executable "$G")
ln -s "$D/font-dom-generated/CSSValueKeywords.h" "$D/font-dom-headers/WebCore/CSSValueKeywords.h"
for file in "$DOM/"*.h; do
  name=$(basename "$file")
  if [ ! -e "$D/font-dom-headers/WebCore/$name" ]; then ln -s "$file" "$D/font-dom-headers/WebCore/$name"; fi
done
mapfile -t dirs < <(python3 - "$WC" <<'PY'
import pathlib,re,sys
wc=pathlib.Path(sys.argv[1]); text=(wc/'CMakeLists.txt').read_text(); block=re.search(r'^set\(WebCore_PRIVATE_INCLUDE_DIRECTORIES\s+(.*?)\)',text,re.M|re.S).group(1)
for tok in re.findall(r'"\$\{WEBCORE_DIR\}([^"]*)"',block):
    p=wc/tok.lstrip('/')
    if p.is_dir(): print(str(p))
PY
)
flags=(-DUSE_HARFBUZZ=1 -I"$D/font-dom-generated" -I"$D/font-dom-headers" -I"$WC/platform/graphics/harfbuzz" -I"$WC/platform/graphics/filters/skia" -I"$H/harfbuzz" -I"$H" -I"$H/freetype2" -I"$D/profile" -I"$D/headers/Skia" -I"$SK" -I"$WC/platform/graphics/skia" -DSK_BUILD_FOR_UNIX -DSK_RELEASE -DSK_R32_SHIFT=16 -DSK_DISABLE_TRACING -DSK_DISABLE_LEGACY_INIT_DECODERS -DSK_DISABLE_LEGACY_IMAGE_READBUFFER -DSK_DISABLE_LEGACY_PNG_WRITEBUFFER -DSK_DISABLE_LEGACY_GL_MAKE_NATIVE_INTERFACE -DSK_DISABLE_WEBGL_INTERFACE -DSK_ENABLE_OPTIMIZE_SIZE -DSKCMS_PORTABLE -std=c++23 -O2 -DNDEBUG -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBCORE=1 -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$D/headers" -I"$D/headers/WebCore" -I"$D/font-dom-headers/WebCore" -I"$DOM" -I"$WC/PAL" -I"$W/staged/system/include")
for dir in "${dirs[@]}"; do flags+=(-I"$dir"); done
pids=()
for source in platform/graphics/skia/FontPlatformDataSkia.cpp platform/ThreadGlobalData.cpp platform/text/TextSpacing.cpp; do
  n=$(basename "$source" .cpp)
  "$W/target-cxx" "${flags[@]}" -c "$WC/$source" -o "$D/$n.compile-only.o" &
  pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
