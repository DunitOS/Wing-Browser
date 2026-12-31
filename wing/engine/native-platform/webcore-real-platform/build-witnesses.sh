#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 5 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK GLIB_WTF_BUILD ACTUAL_DOM_DERIVED GPERF OUTPUT_DIR" >&2; exit 2; fi
W=$(realpath "$1"); B=$(realpath "$2"); DOM=$(realpath "$3"); G=$(realpath "$4"); D=$(realpath -m "$5")
R=$(dirname "$W"); WC="$W/wpewebkit-2.54.5/Source/WebCore"; S="$W/wpewebkit-2.54.5/Source"; SK="$S/ThirdParty/skia"; H="$W/webkit-deps/system"; L="$H/lib"; here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
mkdir -p "$D/platform-headers/WebCore" "$D/platform-headers/Skia" "$D/coherent-profile" "$D/generated" "$D/tokenizer"
test -f "$B/lib/libWTF.a"
test -f "$DOM/EventNames.h"
test -f "$DOM/Settings.h"
test -f "$DOM/HTMLEntityTable.cpp"
test -f "$DOM/TagName.cpp"
# No changes to the genuine CMake-generated GLib event loop configuration.
# The separate WebCore probe selects real, locally built Soup/Skia/HarfBuzz
# headers. It is not a full WPE CMake configuration.
python3 - "$B/cmakeconfig.h" "$D/coherent-profile/cmakeconfig.h" <<'PY'
from pathlib import Path
import sys
a,b=map(Path,sys.argv[1:]);s=a.read_text()
assert '#define USE_GLIB 1' in s and '#define USE_GLIB_EVENT_LOOP 1' in s and s.count('#define USE_SKIA 0\n')==1
b.write_text(s.replace('#define USE_SKIA 0\n','#define USE_SKIA 1\n'))
PY
python3 "$here/../webcore-dom-event-metadata/stage-headers.py" "$WC" "$D"
python3 - "$WC" "$D/platform-headers/WebCore" <<'PY'
import re,sys,pathlib
wc=pathlib.Path(sys.argv[1]); dest=pathlib.Path(sys.argv[2])
for file in ['platform/Soup.cmake','platform/Skia.cmake','platform/TextureMapper.cmake']:
 text=(wc/file).read_text()
 listing=re.search(r'list\(APPEND WebCore_PRIVATE_FRAMEWORK_HEADERS\s+(.*?)\)',text,re.S).group(1).split()
 for line in listing:
  p=wc/line
  assert p.is_file(),p
  if not (dest/p.name).exists(): (dest/p.name).symlink_to(p)
PY
ln -sfn "$SK/include" "$D/platform-headers/Skia/skia"
defs=$(awk '/^#define (ENABLE_|USE_).* 1$/ {printf "%s ",$2}' "$D/coherent-profile/cmakeconfig.h")
(cd "$D/generated"; python3 "$WC/platform/network/create-http-header-name-table" "$WC/platform/network/HTTPHeaderNames.in" "$G"; cat "$WC/css/CSSValueKeywords.in" "$WC/css/SVGCSSValueKeywords.in" > CSSValueKeywords.in; python3 "$WC/css/scripts/process-css-values.py" --defines "$defs" --gperf-executable "$G")
for f in "$D/generated/"*.h "$DOM/"*.h; do
  n=$(basename "$f")
  if [ ! -e "$D/platform-headers/WebCore/$n" ]; then ln -s "$f" "$D/platform-headers/WebCore/$n"; fi
done
mapfile -t dirs < <(python3 - "$WC" <<'PY'
import pathlib,re,sys
wc=pathlib.Path(sys.argv[1]); text=(wc/'CMakeLists.txt').read_text(); block=re.search(r'^set\(WebCore_PRIVATE_INCLUDE_DIRECTORIES\s+(.*?)\)',text,re.M|re.S).group(1)
for tok in re.findall(r'"\$\{WEBCORE_DIR\}([^"]*)"',block):
    p=wc/tok.lstrip('/')
    if p.is_dir(): print(str(p))
PY
)
common=(-std=c++23 -O2 -DNDEBUG -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1)
glibIncludes=(-I"$H/include/glib-2.0" -I"$H/lib/glib-2.0/include" -I"$H/include/gio-unix-2.0" -I"$H/include/libsoup-3.0")
wtfIncludes=(-I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$S/WTF")
"$W/target-cxx" "${common[@]}" "${wtfIncludes[@]}" "${glibIncludes[@]}" -I"$W/staged/system/include" -I"$S/WTF/wtf" -c "$here/glib-runloop-witness.cpp" -o "$D/glib-runloop-witness.o"
LFLAGS=(-Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$L/libgio-2.0.a" "$L/libgobject-2.0.a" "$L/libffi-call.a" "$L/libgmodule-2.0.a" "$L/libglib-2.0.a" "$L/libpcre2-8.a" "$L/libz.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" "$R/sysroot-strict-sdk/lib/libdl.a" -Wl,--end-group)
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$D/glib-runloop-native" "$D/glib-runloop-witness.o" "${LFLAGS[@]}"
# The JSC private headers are the genuine generated headers from the earlier
# interpreter build. No JSC archive from the generic event loop is linked.
flags=(-I"$D/coherent-profile" -DUSE_SOUP=1 -DUSE_HARFBUZZ=1 -DBUILDING_WEBCORE=1 "${common[@]}" "${glibIncludes[@]}" -I"$D/platform-headers" -I"$D/platform-headers/Skia" -I"$D/platform-headers/WebCore" -I"$D/generated" -I"$DOM" -I"$WC/platform/network/soup" -I"$WC/platform/network/glib" -I"$WC/platform/glib" -I"$WC/platform/graphics/texmap" -I"$WC/platform/graphics/egl" -I"$WC/platform/graphics/harfbuzz" -I"$WC/platform/graphics/filters/skia" -I"$WC/platform/graphics/skia" -I"$H/include" -I"$H/include/harfbuzz" -I"$H/include/freetype2" -I"$SK" -DSK_BUILD_FOR_UNIX -DSK_RELEASE -DSK_R32_SHIFT=16 -DSK_DISABLE_TRACING -DSK_DISABLE_LEGACY_INIT_DECODERS -DSK_DISABLE_LEGACY_IMAGE_READBUFFER -DSK_DISABLE_LEGACY_PNG_WRITEBUFFER -DSK_DISABLE_LEGACY_GL_MAKE_NATIVE_INTERFACE -DSK_DISABLE_WEBGL_INTERFACE -DSK_ENABLE_OPTIMIZE_SIZE -DSKCMS_PORTABLE -I"$WC" -I"$WC/platform" "${wtfIncludes[@]}" -I"$W/configure-jsc-native/JavaScriptCore/PrivateHeaders" -I"$D/headers" -I"$D/headers/WebCore" -I"$WC/PAL" -I"$W/staged/system/include")
for dir in "${dirs[@]}"; do flags+=(-I"$dir"); done
# Reuse this exact local compiler profile for subsequent compile-only probes.
declare -p flags >"$D/webcore-probe-flags.sh"
pids=(); objects=()
for src in "$WC/html/parser/HTMLTokenizer.cpp" "$WC/html/parser/HTMLParserOptions.cpp" "$WC/html/parser/HTMLEntityParser.cpp" "$WC/html/parser/HTMLEntitySearch.cpp" "$WC/platform/text/SegmentedString.cpp" "$DOM/HTMLEntityTable.cpp" "$DOM/TagName.cpp"; do
 n=$(basename "$src" .cpp); objects+=("$D/tokenizer/$n.o")
 "$W/target-cxx" "${flags[@]}" -c "$src" -o "$D/tokenizer/$n.o" &
 pids+=("$!")
 if (( ${#pids[@]} >= 3 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
for n in TextCodec TextCodecUTF8; do
 "$W/target-cxx" -I"$WC/PAL" -I"$WC/PAL/pal" -I"$WC/PAL/pal/text" -DBUILDING_PAL=1 "${flags[@]}" -c "$WC/PAL/pal/text/$n.cpp" -o "$D/tokenizer/$n.o"
 objects+=("$D/tokenizer/$n.o")
done
"$W/target-cxx" "${flags[@]}" -I"$WC/PAL/pal/text" -c "$here/tokenizer-witness.cpp" -o "$D/tokenizer/witness.o"
# Sort object order to match the verified initial link.
mapfile -t allObjects < <(printf '%s\n' "${objects[@]}" "$D/tokenizer/witness.o" | sort)
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$D/html-real-native" "${allObjects[@]}" "${LFLAGS[@]}"
