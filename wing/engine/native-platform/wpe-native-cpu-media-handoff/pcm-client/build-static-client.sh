#!/usr/bin/env bash
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd); : "${PREFIX:?verified native PIC GStreamer target prefix}" "${DUNIT_SYSROOT:?}" "${DUNIT_BACKEND_CC:?}" "${DUNIT_CC_INTRINSICS:?}"
OUT=${OUT:-"$R/build-output"}; test ! -e "$OUT"; mkdir -p "$OUT/stage/system/lib" "$OUT/stage/system/include/wing-pcm"
export CC="$DUNIT_BACKEND_CC" PKG_CONFIG_PATH= PKG_CONFIG_SYSROOT_DIR="$PREFIX" PKG_CONFIG_LIBDIR="$PREFIX/system/lib/pkgconfig:$PREFIX/system/lib/gstreamer-1.0/pkgconfig"
common=(-std=gnu11 -O2 -Wall -Wextra -Werror -U__linux__ -U__linux -Ulinux -D__DUNIT__ -D__dunit__ -DGST_STATIC_COMPILATION "-I$DUNIT_CC_INTRINSICS" "-I$R")
for f in pcm_wire pcm_client gst_dunit_pcm_sink; do
 "$DUNIT_SYSROOT/bin/dunit-cc" -c "${common[@]}" -fPIC -ffunction-sections -fdata-sections $(pkg-config --cflags gstreamer-audio-1.0) "$R/$f.c" -o "$OUT/$f.o"
done
AR="$OUT/stage/system/lib/libwing-pcm-sink.a"; ar rcsD "$AR" "$OUT/"{pcm_wire,pcm_client,gst_dunit_pcm_sink}.o
cp "$R/"{pcm_wire.h,pcm_client.h,gst_dunit_pcm_sink.h} "$OUT/stage/system/include/wing-pcm/"
printf '%s  %s\n' bb4cc5a975ead439814322162291a20ad09a2a1dc51cf8fc044c98a5d4fa0280 "$AR" | sha256sum -c -
