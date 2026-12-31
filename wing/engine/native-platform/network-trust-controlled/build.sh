#!/bin/bash
# Build the isolated static trust controls only. Never install a production role.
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
: "${DUNIT_BOOT_INIT:?exact feature-enabled private cohort init ELF with exact env helper}"
: "${DUNIT_BOOT_NETD:?exact stock developer netd ELF}"
: "${OUT_DIR:?fresh isolated output directory}"
here=$(cd -- "$(dirname -- "$0")" && pwd)
F="${DUNIT_COHORT_SOURCE:-$DUNIT_OS/tools/fixtures/native_wing_cohort}"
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
check 3896f861c53bfc4c33416a8813007e912b4db6d87f2d5549725e1d2d9c442011 "$DUNIT_PB/curl/dunit_net_bootstrap.h"
check 470170ca7882cb31eb63775994136c231009fb01a3b01a3427a16245487fb938 "$socket_source/include/dunit/posix-sockets.h"
check 0d73d424e1d5da204e9c30793679e8604374dc99603398073f2138615e3dc520 "$DUNIT_BOOT_INIT"
check 76aecdc64e9530d1fcabfa927886b60ace181e834c59da5a471d1d789b74f022 "$DUNIT_BOOT_NETD"
ar p "$DUNIT_SOCKET_ARCHIVE" socket.o > "$O/socket.o"
check 55a8b733db8fbc343a6f9fad69dc69de117ebb58ebdadf1963991e7d8d7c58b5 "$O/socket.o"
export CC="$DUNIT_OS/tools/dunit-native-cc" DUNIT_HOST_CC="${DUNIT_HOST_CC:-gcc}"
flags=(-std=c11 -O2 -Wall -Wextra -Werror -I "$here" -I "$F" -I "$socket_source/include" -I "$DUNIT_PB/curl" -I "$A/libsoup/system/include/libsoup-3.0" -I "$D/include/glib-2.0" -I "$D/lib/glib-2.0/include" -I "$A/openssl-original/system/include")
cc="$S/bin/dunit-cc"
"$cc" "${flags[@]}" -DWING_ROLE=1 "$here/trust-cohort-ui.c" "$O/socket.o" -o "$O/elf/wing-fixture-ui"
"$cc" "${flags[@]}" -DWING_ROLE=1 -DWING_TRUST_BAD_PIN_CONTROL "$here/trust-cohort-ui.c" "$O/socket.o" -o "$O/elf/wing-fixture-ui-tamper"
"$cc" "${flags[@]}" -DWING_ROLE=2 "$F/cohort-fixture.c" "$O/socket.o" -o "$O/elf/wing-fixture-web"
"$cc" "${flags[@]}" -DWING_ROLE=2 "$here/trust-cohort-web-tamper.c" "$O/socket.o" -o "$O/elf/wing-fixture-web-tamper-eof"
"$cc" "${flags[@]}" "$here/trust-baseline.c" "$O/socket.o" \
    -Wl,--start-group "${libs[@]}" -Wl,--end-group -Wl,--gc-sections -Wl,-Map="$O/baseline.map" -pthread -lm -o "$O/elf/wing-trust-baseline"
"$cc" "${flags[@]}" -DWING_ROLE=3 -DDUNIT_WING_TRUST_TEST_FIXTURE "$here/trust-cohort-network.c" "$here/dunit-network-trust.c" "$O/socket.o" \
    -Wl,--start-group "${libs[@]}" -Wl,--end-group -Wl,--gc-sections -Wl,-Map="$O/network.map" -pthread -lm -o "$O/elf/wing-fixture-net"
# Public pin object is compile-only, not a boot service/production executable.
"$cc" "${flags[@]}" -c "$here/dunit-network-trust.c" -o "$O/production-trust.o"
python3 "$DUNIT_OS/tools/check_userspace_elf.py" "$O/elf/"*
for map in "$O/baseline.map" "$O/network.map"; do
    ! grep -Eq '/usr/lib/gcc/[^ ]*/libgcc(_eh)?\.a\(' "$map"
done
bundle="$DUNIT_OS/tests/fixtures/net-https/system/etc/ssl/roots.dcrt"
check bb269253bf951def1ba4442c883f6e210acf5f5eff1579760f14aec15bf58188 "$bundle"
python3 - "$bundle" "$O/test-root.der" <<'PY'
import hashlib,sys,struct
from pathlib import Path
blob=Path(sys.argv[1]).read_bytes();payload,digest=blob[:-32],blob[-32:]
assert hashlib.sha256(payload).digest()==digest
assert struct.unpack_from("<4sIIQI",payload)==(b"DCRT",1,1,1,1)
n,=struct.unpack_from("<I",payload,24);der=payload[28:]
assert n==len(der) and hashlib.sha256(der).hexdigest()=="d51a0c0fba592d365de43c2cd64a6e5dd5062fd0052fd158fd5481df675382ee"
Path(sys.argv[2]).write_bytes(der)
PY
openssl x509 -inform DER -in "$O/test-root.der" -out "$O/test-root.pem"
check 0fe25df21adf2fbc8dca669aa5533390af26dd719a11ac893f231faf93a47fb6 "$O/test-root.pem"
p="$O/positive-overlay"
mkdir -p "$p/app" "$p/system/libexec" "$p/system/boot-services/wing-trust" "$p/system/etc/ssl" "$p/system/lib/gio/modules" "$p/data/wing-trust" "$p/system/share/network"
cp "$DUNIT_BOOT_INIT" "$p/app/init"
cp "$DUNIT_BOOT_NETD" "$p/system/libexec/netd"
cp "$DUNIT_OS/services/boot/netd.toml" "$p/system/boot-services/"
cp "$DUNIT_OS/assets/network/defaults.toml" "$p/system/share/network/"
cp "$O/elf/"{wing-fixture-ui,wing-fixture-web,wing-fixture-net,wing-trust-baseline} "$p/system/libexec/"
cat > "$p/system/boot-services/native-wing-cohort.conf" <<'CATALOG'
format=1
ui="/system/libexec/wing-fixture-ui"
web="/system/libexec/wing-fixture-web"
network="/system/libexec/wing-fixture-net"
CATALOG
cp "$O/test-root.pem" "$p/system/boot-services/wing-trust/ca.pem"
cp "$O/test-root.pem" "$p/system/etc/ssl/cert.pem"
printf '%s\n' '# initial disposable default config' > "$p/system/etc/ssl/openssl.cnf"
printf '%s\n' '# initial disposable module cache' > "$p/system/lib/gio/modules/giomodule.cache"
cp "$here/test-public/"{decoy-ca,decoy-leaf}.pem "$p/data/wing-trust/"
cp "$DUNIT_OS/tests/net-https-pki/"{valid,wrong,expired,untrusted}.pem "$p/data/wing-trust/"
cp -a "$p" "$O/tamper-overlay"
cp "$O/elf/wing-fixture-ui-tamper" "$O/tamper-overlay/system/libexec/wing-fixture-ui"
cp "$O/elf/wing-fixture-web-tamper-eof" "$O/tamper-overlay/system/libexec/wing-fixture-web"
python3 - "$O/tamper-overlay/system/boot-services/wing-trust/ca.pem" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);b=bytearray(p.read_bytes());off=b.index(b"\n")+1
b[off]=65 if b[off]!=65 else 66;p.write_bytes(b)
assert len(b)==615
PY
python3 - "$here/inputs.json" "$O" <<'PY'
from pathlib import Path
import hashlib,json,sys
p=json.loads(Path(sys.argv[1]).read_text());o=Path(sys.argv[2])
for rel,digest in p["exact_test_outputs"].items():
    assert hashlib.sha256((o/rel).read_bytes()).hexdigest()==digest,rel
PY
for mode in positive tamper; do
    cp "$here/$mode-markers.json" "$O/"
    (cd "$O/$mode-overlay";find . -type f -print0 | sort -z | xargs -0 sha256sum)> "$O/$mode-overlay.sha256"
done
echo "Exact isolated static trust fixtures reconstructed; no production activation"
