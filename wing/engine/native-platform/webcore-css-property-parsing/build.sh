#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then
    echo "Usage: $0 WEBKIT_NATIVE_WORK WORK_DIR_WITH_CSS_GENERATED" >&2
    exit 2
fi
w=$(realpath "$1"); d=$(realpath "$2"); here=$(cd "$(dirname "$0")"&&pwd)
r=$(dirname "$w"); wc="$w/wpewebkit-2.54.5/Source/WebCore"; b="$w/configure-jsc-native"; c="$d/css-generated"
source "$r/env.sh"
# Private include paths follow the upstream base CMake list. WebCore root
# precedes PAL, so config.h resolves to the real WebCore configuration.
mapfile -t dirs < <(python3 - "$wc" <<'PY'
import pathlib,re,sys
wc=pathlib.Path(sys.argv[1]); text=(wc/'CMakeLists.txt').read_text(); block=re.search(r'^set\(WebCore_PRIVATE_INCLUDE_DIRECTORIES\s+(.*?)\)',text,re.M|re.S).group(1)
for tok in re.findall(r'"\$\{WEBCORE_DIR\}([^"]*)"',block):
    p=wc/tok.lstrip('/')
    if p.is_dir(): print(str(p))
PY
)
flags=(-std=c++23 -O2 -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBCORE=1 -I"$b" -I"$b/WTF/Headers" -I"$b/bmalloc/Headers" -I"$b/JavaScriptCore/PrivateHeaders" -I"$wc" -I"$wc/platform" -I"$d/css-headers" -I"$d/css-headers/WebCore" -I"$c" -I"$d/replay-a/settings" -I"$wc/PAL" -I"$w/staged/system/include")
full_flags=("${flags[@]}")
for dir in "${dirs[@]}"; do full_flags+=(-I"$dir"); done
"$w/target-cxx" "${full_flags[@]}" -c "$c/CSSPropertyParsing.cpp" -o "$d/css-property-parsing.o"
"$w/target-cxx" "${flags[@]}" -c "$here/witness.cpp" -o "$d/css-parser-fast-probe.o"
"$w/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$d/css-parser-fast-native" "$d/css-property-parsing.o" "$d/css-parser-fast-probe.o" -Wl,--start-group "$b/lib/libWTF.a" "$b/lib/libbmalloc.a" "$w/staged/system/lib/libicui18n.a" "$w/staged/system/lib/libicuuc.a" "$w/witness-i18n/libicudata.a" "$w/atomic/libatomic.a" -Wl,--end-group "$r/sysroot-strict-sdk/lib/libdl.a"
