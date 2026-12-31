#!/usr/bin/env bash
# Stage the exact previously qualified, normalized PIC upstream static GIO backend for a built-in WPE link.
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath -m "$2"); N="$R/webkit-network-work"
A="$N/libgioopenssl-original-nodebug.a"; B="$N/libgioopenssl-replay-nodebug.a"; P="$R/pb-validation/glib-networking"
printf '%s  %s\n' ab27565eafdf060f67b3bf98e713d3ebaeb321420b496781878913d95c307a98 "$A" ab27565eafdf060f67b3bf98e713d3ebaeb321420b496781878913d95c307a98 "$B" | sha256sum -c -
cmp "$A" "$B"
printf '%s  %s\n' ea95636590098355a05e3027579dba1a9a950b05e456b2488ea03d82e4b6c18a "$N/glib-networking-2.90.1.tar.xz" | sha256sum -c -
# Verify the original qualified GIO ABI and OpenSSL source-profile baseline.
(cd "$N/gio-tls-deps"; sha256sum -c - <<'DEPS'
04b66a99f6d4f766ade86a7e563ce0f8f0cc88e984278eee85c011594f42287a  system/lib/libgio-2.0.a
1781852ffdd8316e5cbb65e7d57aafc68432c6c9ed6ae3caa4c611d6e63a0425  system/lib/libglib-2.0.a
4bbaaedbfb4cdd11cebdf06dc6d934dc35dba4872559df7acd0986352260cf9d  system/lib/libgobject-2.0.a
b2ecd47370abebc7fbfbcbb0f0e2ffa643a03f289de0a23e80f9d997d0da5f3b  system/lib/libgmodule-2.0.a
8a22a633c0ad6c3ba590aace251ee4171e14e9d4b08a79e921546b77b3e0beb2  system/lib/libcrypto.a
c7db36f6da732915685b45d3dac396b06d9b64df94529bd5b119eade5e111b1b  system/lib/libssl.a
DEPS
)
# The normalized archive is already genuine PIC; no separate guest test is needed here.
mkdir -p "$D/system/lib/pkgconfig" "$D/system/share/licenses/glib-networking"
readelf -rW "$A" > "$D/gioopenssl-relocations.txt"
if grep -Eq '\bR_X86_64_(32|32S)\b' "$D/gioopenssl-relocations.txt"; then echo 'Unexpected non-PIC absolute32 relocation' >&2; exit 1; fi
# This archive is a built-in static link input, not a dynamic GIO discovery module.
install -m 644 "$A" "$D/system/lib/libgioopenssl.a"
install -m 644 "$N/glib-networking-2.90.1/COPYING" "$N/glib-networking-2.90.1/LICENSE_EXCEPTION" "$D/system/share/licenses/glib-networking/"
cat > "$D/system/lib/pkgconfig/gioopenssl.pc" <<'PC'
prefix=/system
libdir=${prefix}/lib
Name: gioopenssl
Description: Native static PIC upstream GIO OpenSSL TLS backend for built-in registration
Version: 2.90.1
Requires: gio-2.0 openssl
Libs: -L${libdir} -lgioopenssl
PC
# No gio-querymodules or giomodule.cache modification for a built-in archive.
