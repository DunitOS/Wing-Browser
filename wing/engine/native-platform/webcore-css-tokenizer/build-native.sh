#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
B="$W/configure-jsc-native"
P="$PWD"
source "$R/env.sh"
mkdir -p "$P/patched" "$P/forward/WebCore"
python3 "$P/prepare-lexical.py" "$WC" "$P/patched"
for name in CSSParserToken.h CSSTokenizer.h CSSTokenizerInputStream.h; do printf '#include "%s"\n' "$P/patched/$name" > "$P/forward/WebCore/$name"; done
printf '#include "%s"\n' "$WC/css/CSSUnits.h" > "$P/forward/WebCore/CSSUnits.h"
flags=(-O2 -std=c++23 -DNDEBUG -DBUILDING_WITH_CMAKE=1 -DHAVE_CONFIG_H=1 -DBUILDING_WEBCORE=1 -ffunction-sections -fdata-sections -I"$P/patched" -I"$P/forward" -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/css" -I"$WC/css/parser" -I"$WC/platform" -I"$WC/PAL" -I"$WC/platform/text" -I"$W/staged/system/include")
for name in CSSParserToken CSSTokenizer CSSTokenizerInputStream; do "$W/target-cxx" "${flags[@]}" -c "$P/patched/$name.cpp" -o "$P/$name.o"; done
"$W/target-cxx" "${flags[@]}" -c "$WC/css/CSSUnits.cpp" -o "$P/CSSUnits.o"
"$W/target-cxx" "${flags[@]}" -c "$P/css-tokenizer-witness.cpp" -o "$P/css-tokenizer-witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$P/css-tokenizer-witness" "$P/"{CSSParserToken,CSSTokenizer,CSSTokenizerInputStream,CSSUnits,css-tokenizer-witness}.o -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
