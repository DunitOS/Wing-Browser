#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
W="$R/webkit-native-work"
B="$W/configure-jsc-native"
P="$PWD"
source "$R/env.sh"
WK="$W/wpewebkit-2.54.5/Source/WebKit"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
mkdir -p "$P/forward/WebCore"
printf '#include "%s"\n' "$WC/platform/PlatformExportMacros.h" > "$P/forward/WebCore/PlatformExportMacros.h"
flags=(-O2 -std=c++23 -DNDEBUG -DBUILDING_WITH_CMAKE=1 -DHAVE_CONFIG_H=1 -ffunction-sections -fdata-sections -I"$P/generated" -I"$P/forward" -I"$WK" -I"$WC/PAL" -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$W/staged/system/include")
"$W/target-cxx" "${flags[@]}" -c "$P/generated/MessageNames.cpp" -o "$P/MessageNames.o"
"$W/target-cxx" "${flags[@]}" -c "$P/message-names-witness.cpp" -o "$P/message-names-witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$P/message-names-witness" "$P/MessageNames.o" "$P/message-names-witness.o" -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
