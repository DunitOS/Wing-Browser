#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ../..)"
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
B="$W/configure-jsc-native"
P="$PWD"
source "$R/env.sh"
python3 "$P/prepare-property-lookup.py" "$P/../minimal-css/CSSPropertyNames.cpp" "$P"
cp "$P/../minimal-css/CSSPropertyNames.h" "$P/"
flags=(-O2 -std=c++23 -DNDEBUG -DBUILDING_WITH_CMAKE=1 -DHAVE_CONFIG_H=1 -DBUILDING_WEBCORE=1 -ffunction-sections -fdata-sections -I"$P" -I"$P/../minimal-css" -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/css" -I"$WC/platform" -I"$WC/PAL" -I"$W/staged/system/include")
"$W/target-cxx" "${flags[@]}" -c "$P/CSSPropertyNamesLookup.cpp" -o "$P/CSSPropertyNamesLookup.o"
"$W/target-cxx" "${flags[@]}" -c "$P/property-lookup-witness.cpp" -o "$P/property-lookup-witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$P/property-lookup-witness" "$P/CSSPropertyNamesLookup.o" "$P/property-lookup-witness.o" -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
