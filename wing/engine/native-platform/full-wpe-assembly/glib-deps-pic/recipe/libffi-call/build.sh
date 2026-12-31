#!/bin/sh
# Static x86-64 System V call-only subset. Never build the upstream default target.
set -eu
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT}"
: "${DUNIT_NATIVE_CC:?set DUNIT_NATIVE_CC}"
: "${DESTDIR:?set DESTDIR}"
DUNIT_SYSROOT=$(CDPATH= cd -- "$DUNIT_SYSROOT" && pwd)
DUNIT_NATIVE_CC=$(realpath "$DUNIT_NATIVE_CC")
DESTDIR=$(realpath -m "$DESTDIR")
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
[ -x "$DUNIT_SYSROOT/bin/dunit-cc" ] && [ -x "$DUNIT_NATIVE_CC" ]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
mkdir "$work/source" "$work/build"
sha=ec4eced49619165c5a18a66b00a0a501250e74eb1b0e7b6547c8beabf95a98e2
url=https://github.com/libffi/libffi/releases/download/v3.8.3/libffi-3.8.3.tar.gz
if [ -n "${LIBFFI_SRC:-}" ]; then
    cp -- "$LIBFFI_SRC" "$work/source.tar.gz"
else
    curl --proto '=https' -fL "$url" -o "$work/source.tar.gz"
fi
printf '%s  %s\n' "$sha" "$work/source.tar.gz" | sha256sum -c -
tar xf "$work/source.tar.gz" --strip-components=1 -C "$work/source"
(cd "$work/source"; patch -p1 < "$here/patches/0001-explicit-dunit-sysv-call-only.patch")
export DUNIT_SYSROOT DUNIT_NATIVE_CC
cat > "$work/target-cc" <<'CC_WRAPPER'
#!/bin/sh
export CC="$DUNIT_NATIVE_CC"
exec "$DUNIT_SYSROOT/bin/dunit-cc" "$@"
CC_WRAPPER
chmod 755 "$work/target-cc"
cd "$work/build"
# Configure only upstream compile-time architecture/header probes. Generic
# x86_64-unknown-none avoids pretending Dunit is a Linux target. No default
# make rule is used: it would unconditionally include closures.c/tramp.c.
export CC="$work/target-cc"
export CFLAGS='-O2 -fPIC' CPPFLAGS='-U__linux__ -U__linux -Ulinux -D__dunit__'
../source/configure --build=$(../source/config.guess) \
    --host=x86_64-unknown-none --target=x86_64-unknown-none --prefix=/system \
    --disable-shared --enable-static --disable-raw-api \
    --disable-exec-static-tramp --disable-docs
# Require the config expected by the unmodified LP64 SysV call implementation.
grep -qx '#define SIZEOF_SIZE_T 8' fficonfig.h
grep -qx '#define SIZEOF_DOUBLE 8' fficonfig.h
grep -qx '#define SIZEOF_LONG_DOUBLE 16' fficonfig.h
grep -qx '#define FFI_CLOSURES 0' include/ffitarget.h
grep -qx '#define FFI_DUNIT_CALL_ONLY 1' include/ffitarget.h
if grep -Eq '^#define FFI_(GO_CLOSURES|EXEC_STATIC_TRAMP|EXEC_TRAMPOLINE_TABLE|MMAP_EXEC)' fficonfig.h include/ffitarget.h; then
    echo 'refusing any closure/executable trampoline configuration' >&2; exit 1
fi
# Retain upstream call C and assembly instructions, not a local FFI implementation.
for f in src/prep_cif.c src/types.c src/x86/ffi64.c src/x86/unix64.S; do
    "$CC" -O2 -fPIC -U__linux__ -U__linux -Ulinux -D__dunit__ \
        -I. -Iinclude -I../source/include -I../source/src \
        -c "../source/$f" -o "$(basename "$f").o"
done
ar rcsD libffi-call.a prep_cif.c.o types.c.o ffi64.c.o unix64.S.o
# Passive archive/header surface audit: no closure/thunk allocation, raw API,
# Win64 code or executable-memory services in this four-object subset.
nm -g libffi-call.a > symbols.txt
if grep -E '\b(ffi_[[:alnum:]_]*(closure|tramp|raw|efi64|win64|call_go)|mmap|mprotect|memfd_create|open_temp_exec_file|dlopen)\b' symbols.txt; then
    echo 'unexpected unsupported symbol in call-only archive' >&2; exit 1
fi
# All external non-libffi calls are ordinary allocation/copy/abort. Refuse
# introducing another platform dependency without a new port review.
awk '$1 == "U" && $2 !~ /^ffi_/ {print $2}' symbols.txt | sort -u > external.txt
printf '%s\n' abort free malloc memcpy realloc > expected.txt
# PIC compilation introduces only the ELF linker-provided GOT anchor, not
# another callable external API. Require exact symbol type and relocation
# use before excluding this one non-callable symbol from the original audit.
readelf -Ws libffi-call.a > elf-symbols.txt
readelf -rW libffi-call.a > elf-relocs.txt
awk '$NF == "_GLOBAL_OFFSET_TABLE_" {seen++; if ($4 != "NOTYPE" || $5 != "GLOBAL" || $6 != "DEFAULT" || $7 != "UND") bad=1} END {if (!seen || bad) exit 1}' elf-symbols.txt
awk '/_GLOBAL_OFFSET_TABLE_/ && $3 !~ /^R_X86_64_GOTPC(32|64)$/ {bad=1} END {if (bad) exit 1}' elf-relocs.txt
grep -Eq 'R_X86_64_(REX_)?GOTPCREL(X)?[[:space:]]' elf-relocs.txt
printf 'Validated non-callable linker GOT anchor:\n'
grep -E '[[:space:]]_GLOBAL_OFFSET_TABLE_$' elf-symbols.txt
printf 'Actual PIC GOT relocations: '
grep -Ec 'R_X86_64_(REX_)?GOTPCREL(X)?[[:space:]]' elf-relocs.txt
# Keep the exact original external *runtime* function whitelist unchanged.
# Only this separately validated linker metadata symbol can be omitted.
grep -vx '_GLOBAL_OFFSET_TABLE_' external.txt > callable-external.txt
printf 'Actual external runtime symbols:\n'; cat callable-external.txt
cmp expected.txt callable-external.txt
# Check static objects for NX stack and no writable+executable sections.
for o in prep_cif.c.o types.c.o ffi64.c.o unix64.S.o; do
    readelf -h "$o" | grep -q 'Advanced Micro Devices X86-64'
    objdump -h "$o" | awk '
        $2 == ".note.GNU-stack" {getline; seen=1; if ($0 ~ /CODE|ALLOC/) bad=1}
        /CODE/ && /CONTENTS|ALLOC/ && !/READONLY/ {bad=1}
        END {if (!seen || bad) exit 1}'
done
install -d "$DESTDIR/system/lib/pkgconfig" "$DESTDIR/system/include/libffi-call" "$DESTDIR/system/share/licenses/libffi-call"
install -m 644 libffi-call.a "$DESTDIR/system/lib/libffi-call.a"
install -m 644 include/ffi.h include/ffitarget.h "$DESTDIR/system/include/libffi-call/"
install -m 644 ../source/LICENSE "$DESTDIR/system/share/licenses/libffi-call/LICENSE"
# Distinct package/link/include identity. It does NOT provide generic libffi.pc.
cat > "$DESTDIR/system/lib/pkgconfig/libffi-call.pc" <<'PC'
prefix=/system
libdir=${prefix}/lib
includedir=${prefix}/include/libffi-call
Name: libffi-call
Description: Restricted static x86-64 SysV call-only subset of libffi (no closures)
Version: 3.8.3
Libs: -L${libdir} -lffi-call
Cflags: -I${includedir}
PC
