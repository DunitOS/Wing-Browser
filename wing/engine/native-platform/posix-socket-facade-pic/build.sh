#!/bin/bash
# Additive exact native PIC facade producer; never mutate stock SDK or primary
# selected dependency stage. All output is an explicit isolated prefix.
set -euo pipefail
: "${DUNIT_OS:?actual DunitOS checkout with pinned musl gitlink}"
: "${DUNIT_SYSROOT:?exact current stock native SDK}"
: "${DUNIT_LLVM_BIN:?exact actual LLVM 23.1.5 host tools}"
: "${DUNIT_BUILTINS:?exact native compiler-rt builtins archive}"
: "${OUT_DIR:?fresh isolated output directory}"
here=$(cd -- "$(dirname -- "$0")" && pwd)
OS=$(realpath "$DUNIT_OS");S=$(realpath "$DUNIT_SYSROOT");L=$(realpath "$DUNIT_LLVM_BIN");B=$(realpath "$DUNIT_BUILTINS")
O=$(realpath -m "$OUT_DIR");test ! -e "$O";mkdir -p "$O/system/lib" "$O/system/include/dunit" "$O/build-a" "$O/build-b" "$O/proof"
M="$OS/toolchains/dunit-musl/src/network";SRC="$OS/runtime/dunit-posix-sockets"
R=$("$L/clang" -print-resource-dir)/include
test "$(git -C "$OS" ls-tree HEAD toolchains/dunit-musl | awk '{print $3}')" = ecf96b8b191b2ce741bdaa476242c57d4c31b1b2
test "$(git -C "$OS/toolchains/dunit-musl" rev-parse HEAD)" = ecf96b8b191b2ce741bdaa476242c57d4c31b1b2
git -C "$OS/toolchains/dunit-musl" show ecf96b8b191b2ce741bdaa476242c57d4c31b1b2:src/network/dunit_local_packet.h | cmp - "$M/dunit_local_packet.h"
python3 - "$here/inputs.json" "$OS" "$S" "$L" "$B" <<'PY'
import hashlib,json,sys
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_text())
def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
for key,root in zip(("source_sha256","native_sdk_sha256","host_llvm_sha256"),sys.argv[2:5]):
    for rel,digest in x[key].items():assert sha(Path(root)/rel)==digest,(key,rel)
assert sha(sys.argv[5])==x["native_compiler_rt_builtins_sha256"]
PY
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH OBJC_INCLUDE_PATH OBJCPLUS_INCLUDE_PATH LIBRARY_PATH COMPILER_PATH GCC_EXEC_PREFIX SDKROOT CCC_OVERRIDE_OPTIONS PYTHONOPTIMIZE
export LC_ALL=C
flags=(--target=x86_64-unknown-dunit --no-default-config --sysroot="$S" -nostdinc -isystem "$S/include" -isystem "$R" -D__DUNIT__=1 -fno-stack-protector -std=c11 -O2 -Wall -Wextra -Werror -fPIC -march=x86-64 -mtune=generic)
for lane in build-a build-b; do
    "$L/clang" "${flags[@]}" -I "$SRC/include" -I "$SRC/musl-header-adapter" -I "$M" -c "$SRC/socket.c" -o "$O/$lane/socket.o"
    "$L/llvm-ar" rcsD "$O/$lane/libdunit_posix_sockets.a" "$O/$lane/socket.o"
done
cmp "$O/build-a/socket.o" "$O/build-b/socket.o"
cmp "$O/build-a/libdunit_posix_sockets.a" "$O/build-b/libdunit_posix_sockets.a"
cp "$O/build-a/libdunit_posix_sockets.a" "$O/system/lib/"
cp "$SRC/include/dunit/posix-sockets.h" "$O/system/include/dunit/"
archive="$O/system/lib/libdunit_posix_sockets.a"
test "$("$L/llvm-ar" t "$archive")" = socket.o
"$L/llvm-ar" p "$archive" socket.o | cmp - "$O/build-a/socket.o"
flags+=(-I "$O/system/include")
"$L/clang" "${flags[@]}" -c "$here/scoped-link-probe.c" -o "$O/proof/scoped-link-probe.o"
# Use explicit target-only -l:libc.so; the stock DSO has no SONAME, so
# passing its absolute path would put that scratch path in DT_NEEDED.
qualified=(--fatal-warnings --no-undefined -z separate-loadable-segments -z text -z now -z relro -z noexecstack --eh-frame-hdr)
"$L/ld.lld" --sysroot="$S" -m elf_x86_64 -shared "${qualified[@]}" \
    -soname libdunit_posix_sockets_scoped_probe.so -Map="$O/proof/shared.map" -o "$O/proof/libdunit_posix_sockets_scoped_probe.so" \
    "$O/proof/scoped-link-probe.o" "$archive" -L"$S/lib" -l:libc.so
"$L/ld.lld" --sysroot="$S" -m elf_x86_64 -static -z noexecstack -Map="$O/proof/static.map" -o "$O/proof/scoped-link-probe" \
    "$S/lib/crt1.o" "$S/lib/crti.o" "$O/proof/scoped-link-probe.o" --start-group "$archive" "$S/lib/libc.a" "$B" --end-group "$S/lib/crtn.o"
for name in net_socket_coexistence net_socket_posix; do
    "$L/clang" "${flags[@]}" -c "$OS/userspace/ctests/$name.c" -o "$O/proof/$name.o"
    "$L/ld.lld" --sysroot="$S" -m elf_x86_64 -static -z noexecstack -Map="$O/proof/$name.map" -o "$O/proof/$name" \
        "$S/lib/crt1.o" "$S/lib/crti.o" "$O/proof/$name.o" --start-group "$archive" "$S/lib/libc.a" "$B" --end-group "$S/lib/crtn.o"
done
"$L/clang" "${flags[@]}" -fPIE -c "$here/shared-main.c" -o "$O/proof/shared-main.o"
"$L/ld.lld" --sysroot="$S" -m elf_x86_64 -pie -dynamic-linker /system/lib/ld-musl-x86_64.so.1 "${qualified[@]}" \
    -Map="$O/proof/shared-main.map" -o "$O/proof/shared-main" "$S/lib/Scrt1.o" "$S/lib/crti.o" "$O/proof/shared-main.o" \
    -L"$O/proof" -l:libdunit_posix_sockets_scoped_probe.so -L"$S/lib" -l:libc.so "$S/lib/crtn.o"
"$L/llvm-readelf" -h -S -r "$O/build-a/socket.o" > "$O/proof/member-readelf.txt"
"$L/llvm-readelf" -h -l -d -r --dyn-syms "$O/proof/libdunit_posix_sockets_scoped_probe.so" > "$O/proof/shared-readelf.txt"
"$L/llvm-readelf" -h -l -d -r "$O/proof/shared-main" > "$O/proof/shared-main-readelf.txt"
! grep -Eq '\bR_X86_64_32(S)?\b' "$O/proof/member-readelf.txt"
for f in shared-readelf.txt shared-main-readelf.txt; do ! grep -Eq 'TEXTREL|\(RPATH\)|\(RUNPATH\)' "$O/proof/$f";done
test "$(readelf -d "$O/proof/libdunit_posix_sockets_scoped_probe.so" | sed -n 's/.*Shared library: \[\(.*\)\].*/\1/p')" = libc.so
test "$(readelf -d "$O/proof/shared-main" | sed -n 's/.*Shared library: \[\(.*\)\].*/\1/p' | tr '\n' ' ')" = "libdunit_posix_sockets_scoped_probe.so libc.so "
python3 "$OS/tools/check_userspace_elf.py" "$O/proof/net_socket_coexistence" "$O/proof/net_socket_posix" "$O/proof/scoped-link-probe"
python3 "$OS/tools/check_userspace_elf.py" --allow-dynamic "$O/proof/shared-main" "$O/proof/libdunit_posix_sockets_scoped_probe.so"
# The generic ELF checker is necessary but does not check the kernel's
# exact auxiliary PHDR table contract; apply the existing native SDK gate too.
PYTHONPATH="$OS/tools/sdk" python3 - "$O/proof" <<'PYSDK'
import sys
from pathlib import Path
import dunit_cxx as boot
import dunit_cxx_runtime_shared as sdk
p=Path(sys.argv[1])
for name in ("net_socket_coexistence", "net_socket_posix", "scoped-link-probe"):
    boot.require_profile_image(p/name,pie=False)
boot.require_profile_image(p/"shared-main",pie=True)
sdk.image_metadata(p/"shared-main",pie=True,dependencies=("libdunit_posix_sockets_scoped_probe.so","libc.so"))
sdk.image_metadata(p/"libdunit_posix_sockets_scoped_probe.so",pie=False,soname=("libdunit_posix_sockets_scoped_probe.so",),dependencies=("libc.so",))
print("Native SDK static/PIE PHDR and strict shared-image metadata PASS")
PYSDK
"$L/llvm-nm" --defined-only "$O/proof/scoped-link-probe" > "$O/proof/static-symbols.txt"
"$L/llvm-nm" -D --defined-only "$O/proof/libdunit_posix_sockets_scoped_probe.so" > "$O/proof/shared-symbols.txt"
for sym in dunit_socket_use_grant socket getaddrinfo sendmsg recvmsg; do
    grep -Eq " T $sym$" "$O/proof/static-symbols.txt"
    grep -Eq " T $sym$" "$O/proof/shared-symbols.txt"
done
for map in static net_socket_coexistence net_socket_posix shared; do
    grep -Fq 'libdunit_posix_sockets.a(socket.o)' "$O/proof/$map.map"
done
LOCAL="$O/local-overlay"
mkdir -p "$LOCAL/app" "$LOCAL/system/lib"
cp "$O/proof/net_socket_coexistence" "$LOCAL/app/net_socket_coexistence_pic"
cp "$O/proof/scoped-link-probe" "$LOCAL/app/scoped_pic_static"
cp "$O/proof/shared-main" "$LOCAL/app/scoped_pic_dynamic"
cp "$O/proof/libdunit_posix_sockets_scoped_probe.so" "$LOCAL/system/lib/"
cp "$S/lib/libc.so" "$S/lib/ld-musl-x86_64.so.1" "$LOCAL/system/lib/"
cp "$here/local-markers.json" "$O/"
cp "$here/authorized-markers.json" "$O/"
# The exact earlier focused developer stock boot composition is optional.
# It is not a stock/release image. Rebuild only the genuine worker ELF.
if [[ -n "${DUNIT_AUTH_BASE_OVERLAY:-}" ]];then
    python3 - "$here/inputs.json" "$DUNIT_AUTH_BASE_OVERLAY" <<'PY'
import hashlib,json,sys
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_text());r=Path(sys.argv[2])
actual={str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in r.rglob("*") if p.is_file()}
assert actual==x["authorized_base_overlay_sha256"]
PY
    cp -a "$DUNIT_AUTH_BASE_OVERLAY" "$O/authorized-overlay"
    cp "$O/proof/net_socket_posix" "$O/authorized-overlay/system/libexec/net_socket_posix"
fi
python3 - "$here/inputs.json" "$O" <<'PY'
import hashlib,json,sys
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_text());r=Path(sys.argv[2])
for rel,digest in x["exact_outputs"].items():
    if rel.startswith("authorized-overlay/") and not (r/"authorized-overlay").exists():continue
    assert hashlib.sha256((r/rel).read_bytes()).hexdigest()==digest,rel
PY
for mode in local authorized; do
    if [[ -d "$O/$mode-overlay" ]];then (cd "$O/$mode-overlay";find . -type f -print0 | sort -z | xargs -0 sha256sum)> "$O/$mode-overlay.sha256";fi
done
echo "Exact native PIC facade and scoped link fixtures reconstructed, no stock activation"
