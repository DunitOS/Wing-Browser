#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
W="$R/webkit-native-work"
D="$R/gtk-lane-work/deps/system"
B="$W/configure-jsc-native"
WC="$W/wpewebkit-2.54.5/Source/WebKit"
WTF="$W/wpewebkit-2.54.5/Source/WTF"
P="$PWD"
source "$R/env.sh"
python3 libc/build-objects.py
mkdir -p wpe
cp "$WC/Platform/IPC/unix/IPCUtilitiesUnix.cpp" wpe/IPCUtilitiesUnix.cpp
patch --batch wpe/IPCUtilitiesUnix.cpp < wpe-private-pair.patch
flags=(-O2 -std=c++23 -DNDEBUG -DBUILDING_WITH_CMAKE=1 -DHAVE_CONFIG_H=1 -DUSE_UNIX_DOMAIN_SOCKETS=1 -ffunction-sections -fdata-sections -I"$B" -I"$B/WTF/Headers" -I"$WTF" -I"$B/bmalloc/Headers" -I"$WC" -I"$WC/Platform/IPC")
"$W/target-cxx" "${flags[@]}" -c "$P/wpe/IPCUtilitiesUnix.cpp" -o "$P/IPCUtilitiesUnix.o"
"$W/target-cxx" "${flags[@]}" -c "$P/wpe-pair-witness.cpp" -o "$P/wpe-pair-witness.o"
"$W/target-cc" -O2 -Wall -Wextra -Werror -Wl,--gc-sections -Wl,--strip-all "$P/local-packet-op-witness.c" "$P/libc/socketpair.lo" -o "$P/local-packet-op-witness"
"$W/target-cc" -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -I"$D/include/glib-2.0" -I"$D/lib/glib-2.0/include" -c gsocket-witness.c -o gsocket-witness.o
"$W/target-cxx" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-all gsocket-witness.o IPCUtilitiesUnix.o wpe-pair-witness.o libc/{socketpair,getsockopt,getsockname,getpeername,sendmsg,recvmsg,sendto,recvfrom}.lo -Wl,--start-group "$D/lib/"lib{gio-2.0,gobject-2.0,gmodule-2.0,glib-2.0,ffi-call,pcre2-8,z}.a "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group -o gsocket-witness
