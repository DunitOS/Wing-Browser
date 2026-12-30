#!/usr/bin/env bash
# Native x86-64 Dunit witness against an existing native JSC/WTF build.
set -euo pipefail
if [ "$#" != 2 ]; then
    echo "Usage: $0 WEBKIT_NATIVE_WORK GENERATED_REPLAY_DIR" >&2
    exit 2
fi
w=$(realpath "$1"); d=$(realpath "$2"); here=$(cd "$(dirname "$0")" && pwd)
s="$w/wpewebkit-2.54.5/Source"; b="$w/configure-jsc-native"
flags=(-std=c++23 -O2 -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -I"$b" -I"$b/WTF/Headers" -I"$b/bmalloc/Headers" -I"$b/JavaScriptCore/PrivateHeaders" -I"$s/WebCore" -I"$s/WebCore/platform" -I"$s/WebCore/PAL" -I"$d/http" -I"$w/staged/system/include")
mkdir -p "$d/native/exported/WebCore"
cp "$s/WebCore/platform/PlatformExportMacros.h" "$d/native/exported/WebCore/"
"$w/target-cxx" -std=c++23 -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -I"$b" -I"$b/WTF/Headers" -I"$b/bmalloc/Headers" -I"$b/JavaScriptCore/PrivateHeaders" -I"$s/WebKit" -I"$s/WebCore/PAL" -I"$d/native/exported" -I"$d/serializers" -I"$w/staged/system/include" -fsyntax-only "$here/serializer-header-probe.cpp"
"$w/target-cxx" "${flags[@]}" -c "$d/http/HTTPHeaderNames.cpp" -o "$d/native/http-header.o"
"$w/target-cxx" "${flags[@]}" -c "$here/http-probe.cpp" -o "$d/native/http-probe.o"
"$w/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$d/native/http-names-native" "$d/native/http-header.o" "$d/native/http-probe.o" -Wl,--start-group "$b/lib/libWTF.a" "$b/lib/libbmalloc.a" "$w/staged/system/lib/libicui18n.a" "$w/staged/system/lib/libicuuc.a" "$w/witness-i18n/libicudata.a" "$w/atomic/libatomic.a" -Wl,--end-group "$(dirname "$w")/sysroot-strict-sdk/lib/libdl.a"
