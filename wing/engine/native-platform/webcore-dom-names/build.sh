#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK WORK_DIR" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath "$2"); R=$(dirname "$W"); WC="$W/wpewebkit-2.54.5/Source/WebCore"; B="$W/configure-jsc-native"; G="$D/a"; here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
mkdir -p "$D/exported/WebCore"
for f in "$G"/*.h; do ln -sf "$f" "$D/exported/WebCore/$(basename "$f")"; done
ln -sf "$WC/dom/QualifiedName.h" "$D/exported/WebCore/QualifiedName.h"
flags=(-std=c++23 -O2 -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBCORE=1 -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$WC/PAL" -I"$D/exported" -I"$G" -I"$WC/dom" -I"$W/staged/system/include")
# Compile the complete generated name-table translation units, not substitutes.
for name in TagName NodeName Namespace HTMLNames MathMLNames SVGNames XMLNames XMLNSNames XLinkNames; do
    "$W/target-cxx" "${flags[@]}" -c "$G/$name.cpp" -o "$D/$name.o"
done
"$W/target-cxx" "${flags[@]}" -c "$here/witness.cpp" -o "$D/witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$D/dom-names-native" "$D/TagName.o" "$D/NodeName.o" "$D/witness.o" -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
