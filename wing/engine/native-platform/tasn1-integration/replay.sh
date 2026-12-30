#!/usr/bin/env bash
# Bounded WPE FindTasn1 compile/link replay; never execute target code on host.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
: "${WPE_SOURCE_ARCHIVE:?pinned wpewebkit-2.54.5.tar.xz}"
: "${DUNIT_DEP_ROOT:?staging root containing system/lib/libtasn1.a}"
: "${DUNIT_SYSROOT:?native musl sysroot containing bin/dunit-cc}"
: "${DUNIT_OS_ROOT:?dunit-os checkout for native CC and ELF checker}"
: "${WPE_TASN1_WORK:?new isolated run directory}"
for path in WPE_SOURCE_ARCHIVE DUNIT_DEP_ROOT DUNIT_SYSROOT DUNIT_OS_ROOT; do
    printf -v "$path" '%s' "$(realpath -e "${!path}")"
done
WPE_TASN1_WORK=$(realpath -m "$WPE_TASN1_WORK")
[[ ! -e "$WPE_TASN1_WORK" ]] || { echo 'A fresh work directory is required' >&2; exit 1; }
echo "f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c  $WPE_SOURCE_ARCHIVE" | sha256sum -c -
archive="$DUNIT_DEP_ROOT/system/lib/libtasn1.a"
header="$DUNIT_DEP_ROOT/system/include/libtasn1.h"
pc="$DUNIT_DEP_ROOT/system/lib/pkgconfig/libtasn1.pc"
for required in "$archive" "$header" "$pc" "$DUNIT_SYSROOT/lib/libc.a" "$DUNIT_SYSROOT/lib/crt1.o" "$DUNIT_SYSROOT/lib/crti.o" "$DUNIT_SYSROOT/lib/crtn.o" "$DUNIT_SYSROOT/lib/libc.so" "$DUNIT_SYSROOT/bin/dunit-cc" "$DUNIT_OS_ROOT/tools/dunit-native-cc"; do
    [[ -f "$required" && ! -L "$required" ]] || { echo "Missing regular input: $required" >&2; exit 1; }
done
mkdir -p "$WPE_TASN1_WORK/modules" "$WPE_TASN1_WORK/absent/system/lib/pkgconfig"
tar -xOf "$WPE_SOURCE_ARCHIVE" wpewebkit-2.54.5/Source/cmake/FindTasn1.cmake > "$WPE_TASN1_WORK/modules/FindTasn1.cmake"
echo "8ff18b43fc0dc1fd2c149ccdff3bfeb943b92dc791e850a41da4dc13f8219ba9  $WPE_TASN1_WORK/modules/FindTasn1.cmake" | sha256sum -c -
# Native musl wrapper supplies the correct CRT and libc; the host GCC only emits
# the baseline x86_64 machine code. CMake does not run target executables.
export CC="$DUNIT_OS_ROOT/tools/dunit-native-cc"
export DUNIT_HOST_CC="${DUNIT_HOST_CC:-gcc}"
libgcc=$("$CC" -print-libgcc-file-name)
[[ -f "$libgcc" ]] || { echo "Missing selected compiler runtime: $libgcc" >&2; exit 1; }
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH LIBRARY_PATH PKG_CONFIG_PATH CMAKE_PREFIX_PATH CMAKE_INCLUDE_PATH CMAKE_LIBRARY_PATH
audit_map() {
    local map=$1
    shift
    # Every linked input must be the exact listed object, target library, CRT or
    # the native compiler wrapper's selected compiler-builtins archive.
    if ! diff -u <(printf '%s\n' "$@" | LC_ALL=C sort) <(sed -n 's/^LOAD //p' "$map" | LC_ALL=C sort); then
        echo "Unexpected link input: $map" >&2; exit 1
    fi
    grep '^LOAD ' "$map"
}
configure() {
    local lane=$1 root=$2
    shift 2
    export PKG_CONFIG_LIBDIR="$root/system/lib/pkgconfig"
    if [[ "$lane" == fallback ]]; then
        export PKG_CONFIG_LIBDIR="$WPE_TASN1_WORK/absent/system/lib/pkgconfig"
    fi
    export PKG_CONFIG_SYSROOT_DIR="$root"
    cmake -S "$here" -B "$WPE_TASN1_WORK/$lane" -G Ninja \
        -DCMAKE_SYSTEM_NAME=Dunit -DCMAKE_SYSTEM_PROCESSOR=x86_64 \
        -DCMAKE_C_COMPILER="$DUNIT_SYSROOT/bin/dunit-cc" \
        -DCMAKE_C_COMPILER_TARGET=x86_64-dunit \
        -DCMAKE_FIND_ROOT_PATH="$root;$DUNIT_SYSROOT" \
        -DCMAKE_PREFIX_PATH=/system \
        -DCMAKE_FIND_ROOT_PATH_MODE_PROGRAM=NEVER \
        -DCMAKE_FIND_ROOT_PATH_MODE_LIBRARY=ONLY \
        -DCMAKE_FIND_ROOT_PATH_MODE_INCLUDE=ONLY \
        -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=ONLY \
        -DCMAKE_FIND_USE_PACKAGE_REGISTRY=FALSE \
        -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=FALSE \
        -DPKG_CONFIG_USE_CMAKE_PREFIX_PATH=FALSE \
        -DWPE_CMAKE_MODULES="$WPE_TASN1_WORK/modules" \
        -DDUNIT_DEP_ROOT="$root" -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_EXPORT_COMPILE_COMMANDS=ON --debug-find-pkg=Tasn1 "$@"
}
# Empty target dependency root must fail in the exact upstream finder.
if configure absent "$WPE_TASN1_WORK/absent" > "$WPE_TASN1_WORK/absent.log" 2>&1; then
    echo 'Unexpected success with missing target package' >&2; exit 1
fi
grep -F 'Could NOT find Tasn1 (missing: Tasn1_LIBRARY)' "$WPE_TASN1_WORK/absent.log"
export PKG_CONFIG_LIBDIR="$DUNIT_DEP_ROOT/system/lib/pkgconfig"
export PKG_CONFIG_SYSROOT_DIR="$DUNIT_DEP_ROOT"
[[ $(pkg-config --modversion libtasn1) == 4.21.0 ]] || { echo 'Wrong target pkg-config version' >&2; exit 1; }
pkg-config --cflags --libs --static libtasn1 | tee "$WPE_TASN1_WORK/pkg-config.log"
for lane in pkgconfig fallback; do
    # Exercise pkg-config and the real fallback search, not alternate find modules.
    configure "$lane" "$DUNIT_DEP_ROOT" > "$WPE_TASN1_WORK/$lane-configure.log" 2>&1
    grep -F 'Dunit Tasn1 ' "$WPE_TASN1_WORK/$lane-configure.log"
    cmake --build "$WPE_TASN1_WORK/$lane" --verbose | tee "$WPE_TASN1_WORK/$lane-build.log"
    grep -F "$archive(version.o)" "$WPE_TASN1_WORK/$lane/tasn1-link.map" > /dev/null
    grep -F "$DUNIT_SYSROOT/lib/libc.a(" "$WPE_TASN1_WORK/$lane/tasn1-link.map" > /dev/null
    audit_map "$WPE_TASN1_WORK/$lane/tasn1-link.map" \
        "$DUNIT_SYSROOT/lib/crt1.o" "$DUNIT_SYSROOT/lib/crti.o" \
        CMakeFiles/tasn1-link.dir/witness.c.obj "$archive" \
        "$DUNIT_SYSROOT/lib/libc.a" "$libgcc" "$DUNIT_SYSROOT/lib/crtn.o"
    # The Dunit compiler may use host GCC's compiler-builtins archive, but never
    # host libc/CRT/third-party link inputs. The guest ELF is statically linked.
    python3 "$DUNIT_OS_ROOT/tools/check_userspace_elf.py" "$WPE_TASN1_WORK/$lane/tasn1-link"
    sha256sum "$WPE_TASN1_WORK/$lane/tasn1-link"
done
cmp "$WPE_TASN1_WORK/pkgconfig/tasn1-link" "$WPE_TASN1_WORK/fallback/tasn1-link"
# WPE's real shared-library build also needs PIC. Force every member of the
# same static archive into a target DSO, with no unresolved link references
# or text relocations. This test artifact is not a WebKit shared library.
shared="$WPE_TASN1_WORK/libtasn1-linkcheck.so"
"$DUNIT_SYSROOT/bin/dunit-cc" -shared -Wl,-soname,libtasn1-linkcheck.so \
    -Wl,--no-undefined,-z,text,-z,noexecstack -Wl,-Map="$WPE_TASN1_WORK/pic-link.map" \
    -Wl,--whole-archive "$archive" -Wl,--no-whole-archive -o "$shared"
audit_map "$WPE_TASN1_WORK/pic-link.map" "$DUNIT_SYSROOT/lib/crti.o" "$archive" \
    "$DUNIT_SYSROOT/lib/libc.so" "$libgcc" "$DUNIT_SYSROOT/lib/crtn.o"
python3 "$DUNIT_OS_ROOT/tools/check_userspace_elf.py" --allow-dynamic "$shared"
LC_ALL=C readelf -d "$shared" | tee "$WPE_TASN1_WORK/pic-dynamic.log"
[[ $(sed -n 's/.*(NEEDED).*\[\(.*\)\].*/\1/p' "$WPE_TASN1_WORK/pic-dynamic.log") == libc.so ]]
if grep -q TEXTREL "$WPE_TASN1_WORK/pic-dynamic.log"; then echo 'Unexpected text relocation' >&2; exit 1; fi
sha256sum "$shared"
sha256sum "$archive" "$header" "$pc" "$DUNIT_SYSROOT/lib/libc.a" "$DUNIT_SYSROOT/lib/crt1.o"
echo 'PASS: original WPE finder selects and links the real native target archive (no guest execution)'
