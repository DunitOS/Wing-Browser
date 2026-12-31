#!/bin/bash
# Bounded production-pin CA load/refusal only, no grant or browser activation.
set -euo pipefail
: "${DUNIT_OS:?DunitOS checkout}"
: "${DUNIT_PB:?Dunit-PB checkout}"
: "${DUNIT_SYSROOT:?current pinned native Dunit SDK}"
: "${DUNIT_SOCKET_ARCHIVE:?verified native vector producer archive}"
: "${DUNIT_STAGE_ROOT:?root of native Dunit-PB package stages}"
: "${DUNIT_DEPS_PREFIX:?merged target-only dependency system prefix}"
: "${DUNIT_CPP_LIBDIR:?localized historical native C++ runtime archive directory}"
: "${DUNIT_BUILTINS:?native compiler-rt builtins archive}"
: "${DUNIT_SOUP_ARCHIVE:?exact normalized native libsoup archive}"
: "${DUNIT_GIO_BACKEND_ARCHIVE:?exact normalized native GIO OpenSSL archive}"
: "${DUNIT_PEER_ENV_PROBE:?exact ordinary peer-aware native launcher ELF}"
: "${DUNIT_WING_CA_SOURCE:?exact genuine official curl CA extract PEM}"
: "${OUT_DIR:?fresh isolated output directory}"
here=$(cd -- "$(dirname -- "$0")" && pwd)
T="${DUNIT_TRUST_SOURCE:-$here/../network-trust-controlled}"
F="${DUNIT_ENV_PROBE_SOURCE:-$DUNIT_OS/tools/fixtures/native_wing_cohort/env-probe}"
O=$(realpath -m "$OUT_DIR"); test ! -e "$O"; mkdir -p "$O/elf"
S="$DUNIT_SYSROOT"; A="$DUNIT_STAGE_ROOT"; D="$DUNIT_DEPS_PREFIX"; R="$DUNIT_CPP_LIBDIR"
socket_source="$DUNIT_OS/runtime/dunit-posix-sockets"
libs=("$DUNIT_SOUP_ARCHIVE" "$DUNIT_GIO_BACKEND_ARCHIVE"
    "$A/openssl-original/system/lib/libssl.a" "$A/openssl-original/system/lib/libcrypto.a"
    "$A/gio/system/lib/libgio-2.0.a" "$A/gobject/system/lib/libgobject-2.0.a"
    "$A/gio/system/lib/libgmodule-2.0.a" "$A/glib-core/system/lib/libglib-2.0.a"
    "$A/libffi-call/system/lib/libffi-call.a" "$A/pcre2/system/lib/libpcre2-8.a"
    "$A/zlib/system/lib/libz.a" "$A/nghttp2/system/lib/libnghttp2.a"
    "$A/sqlite/system/lib/libsqlite3.a" "$A/libpsl/system/lib/libpsl.a"
    "$A/icu-original-candidate/system/lib/libicuuc.a" "$A/icu-original-candidate/system/lib/libicudata.a"
    "$R/libc++.a" "$R/libc++abi.a" "$R/libunwind.a" "$A/libatomic/system/lib/libatomic.a" "$DUNIT_BUILTINS")
python3 - "$here/inputs.json" "${libs[@]}" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=json.loads(Path(sys.argv[1]).read_text())
assert len(sys.argv[2:])==len(p["ordered_native_link_archives"])
for f,expected in zip(sys.argv[2:],p["ordered_native_link_archives"]):
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==expected["sha256"],f
PY
check(){ printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check eb29b923b8aa88ef19c141c26805a790a09a7e25929e4aa4237f76b35d2fcd53 "$S/lib/libc.a"
check 57ae6db6d3ccd89ac83403fca4ce9cea41cbb9d65acf09a55b34158661513932 "$S/bin/dunit-cc"
check 42d8c3c5592a4b8beb5050d04f2f8dc02f9be62b05fd844517d4a8232f399891 "$DUNIT_SOCKET_ARCHIVE"
check 470170ca7882cb31eb63775994136c231009fb01a3b01a3427a16245487fb938 "$socket_source/include/dunit/posix-sockets.h"
check 5ed79f71eb7712bb0b2c21eb1178a1580dd3339aa01d325788ab239c8decfa1e "$DUNIT_PEER_ENV_PROBE"
check d5aa8fba9947b24d38e14641a1fe3068c9ee5a310cd8f387e4c10d1b06072237 "$T/dunit-network-trust.c"
check a3011fd151515b940dfb4a77bc3859bb750ed25b9bb118973b90a0db5265efcc "$T/dunit-network-trust.h"
ar p "$DUNIT_SOCKET_ARCHIVE" socket.o > "$O/socket.o"
check 55a8b733db8fbc343a6f9fad69dc69de117ebb58ebdadf1963991e7d8d7c58b5 "$O/socket.o"
export CC="$DUNIT_OS/tools/dunit-native-cc" DUNIT_HOST_CC="${DUNIT_HOST_CC:-gcc}"
flags=(-std=c11 -O2 -Wall -Wextra -Werror -I "$T" -I "$F" -I "$socket_source/include" -I "$DUNIT_PB/curl" -I "$A/libsoup/system/include/libsoup-3.0" -I "$D/include/glib-2.0" -I "$D/lib/glib-2.0/include" -I "$A/openssl-original/system/include")
cc="$S/bin/dunit-cc"
# Use exactly the production pin, never define the Dunit test-CA macro.
"$cc" "${flags[@]}" -c "$T/dunit-network-trust.c" -o "$O/production-trust.o"
check 8af82e36ac15d0e05d7d75ef299e6b3df0144e3196207709508ec499c8624c6c "$O/production-trust.o"
"$cc" "${flags[@]}" "$here/public-ca-role.c" "$O/production-trust.o" "$O/socket.o" \
    -Wl,--start-group "${libs[@]}" -Wl,--end-group -Wl,--gc-sections -Wl,-Map="$O/positive.map" -pthread -lm -o "$O/elf/public-ca-role"
"$cc" "${flags[@]}" -DDUNIT_PUBLIC_CA_TAMPER_CONTROL "$here/public-ca-role.c" "$O/production-trust.o" "$O/socket.o" \
    -Wl,--start-group "${libs[@]}" -Wl,--end-group -Wl,--gc-sections -Wl,-Map="$O/tamper.map" -pthread -lm -o "$O/elf/public-ca-role-tamper"
python3 "$DUNIT_OS/tools/check_userspace_elf.py" "$O/elf/"* "$DUNIT_PEER_ENV_PROBE"
for map in "$O/positive.map" "$O/tamper.map"; do ! grep -Eq '/usr/lib/gcc/[^ ]*/libgcc(_eh)?\.a\(' "$map";done
# Only genuine pinned public bundle; no test roots in these overlays.
DUNIT_WING_CA_SOURCE="$DUNIT_WING_CA_SOURCE" OUT_DIR="$O/ca-candidate" bash "$T/stage-public-ca.sh"
for mode in positive tamper; do
    p="$O/$mode-overlay"
    mkdir -p "$p/app" "$p/system/libexec" "$p/system/boot-services/wing-trust"
    cp "$DUNIT_PEER_ENV_PROBE" "$p/app/wing-env-probe"
    cp "$O/ca-candidate/overlay/system/boot-services/wing-trust/ca.pem" "$p/system/boot-services/wing-trust/ca.pem"
    if [[ "$mode" == positive ]];then cp "$O/elf/public-ca-role" "$p/system/libexec/wing-env-role"
    else cp "$O/elf/public-ca-role-tamper" "$p/system/libexec/wing-env-role";fi
done
python3 - "$O/tamper-overlay/system/boot-services/wing-trust/ca.pem" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);b=bytearray(p.read_bytes())
off=b.index(b"-----BEGIN CERTIFICATE-----\n")+len(b"-----BEGIN CERTIFICATE-----\n")
b[off]=65 if b[off]!=65 else 66;p.write_bytes(b);assert len(b)==189475
PY
python3 - "$here/inputs.json" "$O" <<'PY'
from pathlib import Path
import hashlib,json,sys
p=json.loads(Path(sys.argv[1]).read_text());o=Path(sys.argv[2])
for rel,digest in p["exact_test_outputs"].items():
    assert hashlib.sha256((o/rel).read_bytes()).hexdigest()==digest,rel
PY
for mode in positive tamper;do
    cp "$here/$mode-markers.json" "$O/"
    (cd "$O/$mode-overlay";find . -type f -print0 | sort -z | xargs -0 sha256sum)> "$O/$mode-overlay.sha256"
done
echo "Exact native public CA parse/refusal fixture reconstructed; no network or activation"
