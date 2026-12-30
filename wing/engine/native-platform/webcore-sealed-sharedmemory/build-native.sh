#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
B="$W/configure-jsc-native"
WTF="$W/wpewebkit-2.54.5/Source/WTF"
P="$PWD"
source "$R/env.sh"
mkdir -p patched
cp "$WC/platform/unix/SharedMemoryUnix.cpp" patched/SharedMemoryUnix.cpp
# Reproduce the exact tested platform TU from the two-file source patch.
python3 - <<'PY'
from pathlib import Path
p=Path('sealed-sharedmemory.patch').read_text()
a=p.index('--- a/Source/WebCore/platform/unix/SharedMemoryUnix.cpp')
Path('sealed-platform-only.patch').write_text(p[a:])
PY
patch --batch patched/SharedMemoryUnix.cpp < sealed-platform-only.patch
flags=(-O2 -std=c++23 -DNDEBUG -DBUILDING_WITH_CMAKE=1 -DHAVE_CONFIG_H=1 -DBUILDING_WEBCORE=1 -DUSE_UNIX_DOMAIN_SOCKETS=1 -ffunction-sections -fdata-sections -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$WC/PAL" -I"$WTF" -I"$W/staged/system/include")
"$W/target-cxx" "${flags[@]}" -c "$P/patched/SharedMemoryUnix.cpp" -o "$P/SharedMemoryUnix.o"
"$W/target-cxx" "${flags[@]}" -c "$P/sealed-webcore-witness.cpp" -o "$P/sealed-webcore-witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$P/sealed-webcore-witness" "$P/SharedMemoryUnix.o" "$P/sealed-webcore-witness.o" -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
