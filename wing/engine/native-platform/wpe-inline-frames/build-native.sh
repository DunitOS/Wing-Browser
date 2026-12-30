#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebKit"
B="$W/configure-jsc-native"
D="$R/gtk-lane-work/deps/system"
WTF="$W/wpewebkit-2.54.5/Source/WTF"
P="$PWD"
source "$R/env.sh"
python3 libc/build-objects.py
"$W/target-cxx" -O2 -std=c++23 -DNDEBUG -DBUILDING_WITH_CMAKE=1 -DHAVE_CONFIG_H=1 -ffunction-sections -fdata-sections -I"$P/patched" -I"$B" -I"$B/WTF/Headers" -I"$WTF" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$D/include/glib-2.0" -I"$D/lib/glib-2.0/include" -c "$P/inline-frame-witness.cpp" -o "$P/inline-frame-witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-all "$P/inline-frame-witness.o" "$P/libc/"{socketpair,getsockopt,getsockname,getpeername,sendmsg,recvmsg,sendto,recvfrom}.lo -Wl,--start-group "$D/lib/"lib{gio-2.0,gobject-2.0,gmodule-2.0,glib-2.0,ffi-call,pcre2-8,z}.a "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group -o "$P/inline-frame-witness"
