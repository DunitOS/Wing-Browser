#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
B="$W/configure-jsc-native"
source "$R/env.sh"
python3 "$WC/html/parser/create-html-entity-table" -o "$PWD/HTMLEntityTable.cpp" "$WC/html/parser/HTMLEntityNames.in"
flags=(-O2 -std=c++23 -DNDEBUG -DBUILDING_WITH_CMAKE=1 -DHAVE_CONFIG_H=1 -DBUILDING_WEBCORE=1 -ffunction-sections -fdata-sections -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$WC/PAL" -I"$WC/platform/text" -I"$WC/html/parser" -I"$W/staged/system/include")
for f in "$WC/html/parser/HTMLEntityParser.cpp" "$WC/html/parser/HTMLEntitySearch.cpp" "$WC/platform/text/SegmentedString.cpp" HTMLEntityTable.cpp entity-witness.cpp; do
    "$W/target-cxx" "${flags[@]}" -c "$f" -o "$(basename "$f" .cpp).o"
done
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o entity-witness HTMLEntityParser.o HTMLEntitySearch.o SegmentedString.o HTMLEntityTable.o entity-witness.o  -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
