#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
B="$W/configure-jsc-native"
P="$PWD"
source "$R/env.sh"
mkdir -p "$P/patched" "$P/gen" "$P/forward/WebCore"
cp "$WC/html/parser/"{HTMLTokenizer.cpp,HTMLTokenizer.h,HTMLParserOptions.h} "$P/patched/"
python3 "$P/prepare-defaults.py" "$P/patched/HTMLParserOptions.h" "$WC/html/parser/HTMLParserOptions.cpp" "$WC/page/SettingsBase.h"
perl "$WC/dom/make_names.pl" --outputDir "$P/gen" --attrs "$WC/html/HTMLAttributeNames.in" --elements "$WC/html/HTMLTagNames.in"
printf '#include "%s"\n' "$WC/platform/CommonAtomStrings.h" > "$P/forward/WebCore/CommonAtomStrings.h"
printf '#include "%s"\n' "$WC/dom/QualifiedName.h" > "$P/forward/WebCore/QualifiedName.h"
python3 "$WC/html/parser/create-html-entity-table" -o "$P/HTMLEntityTable.cpp" "$WC/html/parser/HTMLEntityNames.in"
flags=(-O2 -std=c++23 -DNDEBUG -DBUILDING_WITH_CMAKE=1 -DHAVE_CONFIG_H=1 -DBUILDING_WEBCORE=1 -ffunction-sections -fdata-sections -I"$P/patched" -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$WC/PAL" -I"$WC/platform/text" -I"$WC/html/parser" -I"$WC/css/parser" -I"$WC/dom" -I"$P/gen" -I"$P/forward" -I"$W/staged/system/include")
for f in "$P/patched/HTMLTokenizer.cpp" "$WC/html/parser/HTMLEntityParser.cpp" "$WC/html/parser/HTMLEntitySearch.cpp" "$WC/platform/text/SegmentedString.cpp" HTMLEntityTable.cpp tokenizer-witness.cpp; do
    "$W/target-cxx" "${flags[@]}" -c "$f" -o "$(basename "$f" .cpp).o"
done
test -s HTMLTokenizer.o
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o tokenizer-witness HTMLTokenizer.o HTMLEntityParser.o HTMLEntitySearch.o SegmentedString.o HTMLEntityTable.o tokenizer-witness.o  -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
