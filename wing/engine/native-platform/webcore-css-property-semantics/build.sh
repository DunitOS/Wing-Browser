#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 3 ]; then
    echo "Usage: $0 WEBKIT_NATIVE_WORK GPERF WORK_DIR_WITH_REPLAY_A" >&2
    exit 2
fi
w=$(realpath "$1"); gperf=$(realpath "$2"); d=$(realpath "$3"); here=$(cd "$(dirname "$0")"&&pwd)
r=$(dirname "$w"); wc="$w/wpewebkit-2.54.5/Source/WebCore"; b="$w/configure-jsc-native"; c="$d/css-generated"
source "$r/env.sh"
mkdir -p "$c"
(
cd "$c"
cp "$wc/css/CSSProperties.json" .
cat "$wc/css/CSSValueKeywords.in" "$wc/css/SVGCSSValueKeywords.in" > CSSValueKeywords.in
cp "$wc/css/CSSPseudoSelectors.json" .
python3 "$wc/css/scripts/process-css-properties.py" --defines "" --gperf-executable "$gperf"
python3 "$wc/css/scripts/process-css-values.py" --defines "" --gperf-executable "$gperf"
python3 "$wc/css/scripts/process-css-pseudo-selectors.py" --defines "" --gperf-executable "$gperf"
perl "$wc/dom/make_names.pl" --outputDir "$c" --fonts "$wc/css/WebKitFontFamilyNames.in"
)
python3 "$here/stage-headers.py" "$wc" "$d"
flags=(-std=c++23 -O2 -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBCORE=1 -I"$b" -I"$b/WTF/Headers" -I"$b/bmalloc/Headers" -I"$b/JavaScriptCore/PrivateHeaders" -I"$wc" -I"$wc/platform" -I"$wc/css" -I"$wc/css/parser" -I"$wc/page" -I"$wc/PAL" -I"$d/css-headers" -I"$d/css-headers/WebCore" -I"$c" -I"$d/replay-a/settings" -I"$w/staged/system/include")
"$w/target-cxx" "${flags[@]}" -c "$c/CSSPropertyNames.cpp" -o "$d/css-property-full.o"
"$w/target-cxx" "${flags[@]}" -c "$here/witness.cpp" -o "$d/css-property-full-probe.o"
"$w/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$d/css-semantics-native" "$d/css-property-full.o" "$d/css-property-full-probe.o" -Wl,--start-group "$b/lib/libWTF.a" "$b/lib/libbmalloc.a" "$w/staged/system/lib/libicui18n.a" "$w/staged/system/lib/libicuuc.a" "$w/witness-i18n/libicudata.a" "$w/atomic/libatomic.a" -Wl,--end-group "$r/sysroot-strict-sdk/lib/libdl.a"
