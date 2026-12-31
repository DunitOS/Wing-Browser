#!/bin/bash
# Build the exact previously qualified native HTTPS witness, not a WebKit role.
# The static artifacts below must already be built for DunitOS; never substitute
# workstation libraries or install this test service into a release image.
set -euo pipefail
: "${DUNIT_OS:?DunitOS checkout with verified native socket vector producer}"
: "${DUNIT_PB:?Dunit-PB checkout containing the pinned grant bootstrap helper}"
: "${DUNIT_SYSROOT:?current pinned native Dunit SDK}"
: "${DUNIT_SOCKET_ARCHIVE:?verified native vector producer archive}"
: "${DUNIT_STAGE_ROOT:?root of native Dunit-PB package stages}"
: "${DUNIT_DEPS_PREFIX:?merged target-only dependency system prefix}"
: "${DUNIT_CPP_LIBDIR:?localized historical native C++ runtime archive directory}"
: "${DUNIT_BUILTINS:?native compiler-rt builtins archive}"
: "${DUNIT_SOUP_ARCHIVE:?exact normalized native libsoup archive}"
: "${DUNIT_GIO_BACKEND_ARCHIVE:?exact normalized native GIO OpenSSL archive}"
: "${DUNIT_BOOT_INIT:?exact stock developer init ELF}"
: "${DUNIT_BOOT_NETD:?exact stock developer netd ELF}"
: "${OUT_DIR:?fresh isolated output directory}"
here=$(cd -- "$(dirname -- "$0")" && pwd)
out=$(realpath -m "$OUT_DIR")
test ! -e "$out"
mkdir -p "$out/overlay/app" "$out/overlay/data" "$out/overlay/system/boot-services" "$out/overlay/system/libexec" "$out/overlay/system/share/network"
S="$DUNIT_SYSROOT"; A="$DUNIT_STAGE_ROOT"; D="$DUNIT_DEPS_PREFIX"; R="$DUNIT_CPP_LIBDIR"
socket_source="$DUNIT_OS/runtime/dunit-posix-sockets"
libs=(
    "$DUNIT_SOUP_ARCHIVE"
    "$DUNIT_GIO_BACKEND_ARCHIVE"
    "$A/openssl-original/system/lib/libssl.a"
    "$A/openssl-original/system/lib/libcrypto.a"
    "$A/gio/system/lib/libgio-2.0.a"
    "$A/gobject/system/lib/libgobject-2.0.a"
    "$A/gio/system/lib/libgmodule-2.0.a"
    "$A/glib-core/system/lib/libglib-2.0.a"
    "$A/libffi-call/system/lib/libffi-call.a"
    "$A/pcre2/system/lib/libpcre2-8.a"
    "$A/zlib/system/lib/libz.a"
    "$A/nghttp2/system/lib/libnghttp2.a"
    "$A/sqlite/system/lib/libsqlite3.a"
    "$A/libpsl/system/lib/libpsl.a"
    "$A/icu-original-candidate/system/lib/libicuuc.a"
    "$A/icu-original-candidate/system/lib/libicudata.a"
    "$R/libc++.a" "$R/libc++abi.a" "$R/libunwind.a"
    "$A/libatomic/system/lib/libatomic.a"
    "$DUNIT_BUILTINS"
)
python3 - "$here/proof.json" "${libs[@]}" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=json.loads(Path(sys.argv[1]).read_text())
assert len(sys.argv[2:]) == len(p["ordered_native_link_archives"])
for f, expected in zip(sys.argv[2:],p["ordered_native_link_archives"]):
    data=Path(f).read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected["sha256"]:
        raise ValueError(f"unverified {expected['name']} input: {f}")
PY
check() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check eb29b923b8aa88ef19c141c26805a790a09a7e25929e4aa4237f76b35d2fcd53 "$S/lib/libc.a"
check 57ae6db6d3ccd89ac83403fca4ce9cea41cbb9d65acf09a55b34158661513932 "$S/bin/dunit-cc"
check 42d8c3c5592a4b8beb5050d04f2f8dc02f9be62b05fd844517d4a8232f399891 "$DUNIT_SOCKET_ARCHIVE"
check 3896f861c53bfc4c33416a8813007e912b4db6d87f2d5549725e1d2d9c442011 "$DUNIT_PB/curl/dunit_net_bootstrap.h"
check 470170ca7882cb31eb63775994136c231009fb01a3b01a3427a16245487fb938 "$socket_source/include/dunit/posix-sockets.h"
check c08842dbac52ff5d168c41039a22deec8e2f0a33d697c0755447aa0ecbc89469 "$DUNIT_BOOT_INIT"
check 76aecdc64e9530d1fcabfa927886b60ace181e834c59da5a471d1d789b74f022 "$DUNIT_BOOT_NETD"
check 83068812f707636b181b487603042da8f866bbbfb172ba063ffc5c3b051d5248 "$DUNIT_OS/tools/net_https_transport.py"
ar p "$DUNIT_SOCKET_ARCHIVE" socket.o > "$out/socket.o"
check 55a8b733db8fbc343a6f9fad69dc69de117ebb58ebdadf1963991e7d8d7c58b5 "$out/socket.o"
export CC="$DUNIT_OS/tools/dunit-native-cc" DUNIT_HOST_CC="${DUNIT_HOST_CC:-gcc}"
"$S/bin/dunit-cc" -std=c11 -O2 -Wall -Wextra -Werror \
    -I "$DUNIT_PB/curl" -I "$socket_source/include" \
    -I "$A/libsoup/system/include/libsoup-3.0" \
    -I "$D/include/glib-2.0" -I "$D/lib/glib-2.0/include" \
    "$here/soup-https-controlled.c" "$out/socket.o" \
    -Wl,--start-group "${libs[@]}" -Wl,--end-group \
    -Wl,--gc-sections -Wl,-Map="$out/link.map" -pthread -lm \
    -o "$out/overlay/system/libexec/net-https-soup-native"
# Considered host libgcc LOAD is not a pulled member. Refuse actual member use.
if grep -Eq '/usr/lib/gcc/[^ ]*/libgcc(_eh)?\.a\(' "$out/link.map"; then
    echo "unexpected host GCC compiler runtime archive member" >&2; exit 1
fi
python3 "$DUNIT_OS/tools/check_userspace_elf.py" "$out/overlay/system/libexec/net-https-soup-native"
# Only this bound test root from the existing stock test peer; no private keys.
bundle="$DUNIT_OS/tests/fixtures/net-https/system/etc/ssl/roots.dcrt"
check bb269253bf951def1ba4442c883f6e210acf5f5eff1579760f14aec15bf58188 "$bundle"
python3 - "$bundle" "$out/root.der" <<'PY'
import hashlib,sys,struct
from pathlib import Path
blob=Path(sys.argv[1]).read_bytes()
payload,digest=blob[:-32],blob[-32:]
assert hashlib.sha256(payload).digest()==digest
magic,fmt,version,generation,count=struct.unpack_from("<4sIIQI",payload)
assert (magic,fmt,version,generation,count)==(b"DCRT",1,1,1,1)
n,=struct.unpack_from("<I",payload,24)
der=payload[28:]
assert n==len(der) and hashlib.sha256(der).hexdigest()=="d51a0c0fba592d365de43c2cd64a6e5dd5062fd0052fd158fd5481df675382ee"
Path(sys.argv[2]).write_bytes(der)
PY
openssl x509 -inform DER -in "$out/root.der" -out "$out/overlay/data/native-soup-test-ca.pem"
check 0fe25df21adf2fbc8dca669aa5533390af26dd719a11ac893f231faf93a47fb6 "$out/overlay/data/native-soup-test-ca.pem"
cp "$DUNIT_BOOT_INIT" "$out/overlay/app/init"
cp "$DUNIT_BOOT_NETD" "$out/overlay/system/libexec/netd"
cp "$DUNIT_OS/services/boot/netd.toml" "$out/overlay/system/boot-services/"
cp "$DUNIT_OS/tests/fixtures/net-https/system/boot-services/netd-ipv4.conf" "$out/overlay/system/boot-services/"
cp "$DUNIT_OS/assets/network/defaults.toml" "$out/overlay/system/share/network/"
cp "$here/net-https-soup-native.toml" "$out/overlay/system/boot-services/"
cp "$here/markers.json" "$out/markers.json"
# Verify exact tested executable and every actual staged ISO overlay file.
python3 - "$here/proof.json" "$out/overlay" <<'PY'
import hashlib,json,sys
from pathlib import Path
p=json.loads(Path(sys.argv[1]).read_text())
r=Path(sys.argv[2])
for key,entry in p["actual_overlay_files"].items():
    f=r/key.lstrip("/")
    if not f.is_file() or f.stat().st_size!=entry["size"] or hashlib.sha256(f.read_bytes()).hexdigest()!=entry["sha256"]:
        raise ValueError(f"replay differs from exact guest-qualified overlay: {key}")
PY
(cd "$out/overlay"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$out/overlay.sha256"
echo "Exact native Soup witness and isolated overlay reconstructed"
