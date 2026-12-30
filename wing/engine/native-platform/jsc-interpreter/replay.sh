#!/usr/bin/env bash
# Source-only replay for the bounded Dunit JavaScriptCore C-loop witness.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
die() { printf '%s\n' "$*" >&2; exit 1; }
need_file() { [[ -f "$1" ]] || die "Missing file: $1"; }
dir() { [[ -d "$1" ]] || die "Missing directory: $1"; }
usage() {
    cat <<'EOF'
Usage: replay.sh configure|build|link|qemu

configure: JSC_WORK, JSC_TARBALL, JSC_TOOLCHAIN, JSC_ICU_PREFIX,
           JSC_ATOMIC, JSC_MEMORY_PATCH (optional), JSC_RUBY (optional)
build:     JSC_BUILD (defaults to JSC_WORK/build), JSC_JOBS (default 2)
link:      JSC_BUILD, JSC_OUTPUT (new directory), JSC_TARGET_CC,
           JSC_TARGET_CXX, JSC_ICU_PREFIX, JSC_REDUCED_ICU,
           JSC_ATOMIC, JSC_MUSL_LIB
qemu:      JSC_OUTPUT, JSC_KERNEL, JSC_STOCK, JSC_TEMPLATE,
           JSC_ISO_BUILDER, JSC_QEMU_HARNESS, JSC_QEMU_DATA, JSC_RAM_MIB
All paths are local; no fetch, installation or kernel modifications.
EOF
}
profile() {
    local config=$1 system
    need_file "$config"
    while IFS= read -r line; do
        [[ -z "$line" ]] || grep -Fxq "$line" "$config" || die "Unexpected effective configuration: $line"
    done < "$here/effective-config.txt"
    system=$(find "$(dirname "$config")/CMakeFiles" -mindepth 2 -maxdepth 2 -name CMakeSystem.cmake -print -quit)
    [[ -n "$system" ]] || die 'Missing CMake target metadata'
    grep -Fxq 'set(CMAKE_SYSTEM_NAME "Dunit")' "$system" || die 'Expected Dunit CMake target'
    grep -Fxq 'set(CMAKE_SYSTEM_PROCESSOR "x86_64")' "$system" || die 'Expected x86_64 CMake target'
}
mode=${1:-}
[[ $# -eq 1 ]] || { usage; exit 2; }
case "$mode" in
configure)
    : "${JSC_WORK:?}" "${JSC_TARBALL:?}" "${JSC_TOOLCHAIN:?}" "${JSC_ICU_PREFIX:?}" "${JSC_ATOMIC:?}"
    memory_patch=${JSC_MEMORY_PATCH:-$here/../memory-telemetry/wpe-2.54.5-dunit-memory-telemetry.patch}
    for path in "$JSC_TARBALL" "$JSC_TOOLCHAIN" "$JSC_ATOMIC" "$memory_patch" "$JSC_ICU_PREFIX/lib/libicudata.a" "$JSC_ICU_PREFIX/lib/libicui18n.a" "$JSC_ICU_PREFIX/lib/libicuuc.a" "$JSC_ICU_PREFIX/include/unicode/utypes.h"; do need_file "$path"; done
    [[ $(sha256sum "$JSC_TARBALL" | cut -d' ' -f1) == f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c ]] || die 'Source tarball digest mismatch'
    [[ ! -e "$JSC_WORK" ]] || die 'Configure requires a new work directory'
    mkdir -p "$JSC_WORK/source"
    tar -xf "$JSC_TARBALL" -C "$JSC_WORK/source" --strip-components=1
    for patch in "$here/webkit-dunit.patch" "$here/webkit-dunit-entropy.patch" "$here/webkit-dunit-stdio.patch" "$memory_patch"; do
        patch --batch --forward --fuzz=0 -p1 -d "$JSC_WORK/source" < "$patch"
    done
    ruby=( )
    if [[ -n ${JSC_RUBY:-} ]]; then ruby=(-DRUBY_EXECUTABLE="$JSC_RUBY" -DRuby_EXECUTABLE="$JSC_RUBY"); fi
    cmake -S "$JSC_WORK/source" -B "$JSC_WORK/build" -G Ninja \
        -DCMAKE_TOOLCHAIN_FILE="$JSC_TOOLCHAIN" -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_EXE_LINKER_FLAGS="-L$(dirname "$JSC_ATOMIC")" \
        -DCMAKE_SHARED_LINKER_FLAGS="-L$(dirname "$JSC_ATOMIC")" \
        -DICU_ROOT="$JSC_ICU_PREFIX" -DICU_INCLUDE_DIR="$JSC_ICU_PREFIX/include" \
        -DICU_DATA_LIBRARY_RELEASE="$JSC_ICU_PREFIX/lib/libicudata.a" \
        -DICU_I18N_LIBRARY_RELEASE="$JSC_ICU_PREFIX/lib/libicui18n.a" \
        -DICU_UC_LIBRARY_RELEASE="$JSC_ICU_PREFIX/lib/libicuuc.a" \
        -DPORT=JSCOnly -DENABLE_STATIC_JSC=ON -DENABLE_JIT=OFF \
        -DENABLE_DFG_JIT=OFF -DENABLE_FTL_JIT=OFF -DENABLE_C_LOOP=ON \
        -DENABLE_WEBASSEMBLY=OFF -DENABLE_SAMPLING_PROFILER=OFF \
        -DUSE_SYSTEM_MALLOC=ON -DUSE_HEADER_MAPS=OFF -DUSE_LIBBACKTRACE=OFF \
        -DENABLE_JSC_GLIB_API=OFF -DEVENT_LOOP_TYPE=Generic \
        -DENABLE_REMOTE_INSPECTOR=OFF "${ruby[@]}"
    profile "$JSC_WORK/build/cmakeconfig.h"
    ;;
build)
    build=${JSC_BUILD:-${JSC_WORK:?}/build}
    profile "$build/cmakeconfig.h"
    cmake --build "$build" --parallel "${JSC_JOBS:-2}" --target JavaScriptCore JavaScriptCoreJIT
    ;;
link)
    : "${JSC_BUILD:?}" "${JSC_OUTPUT:?}" "${JSC_TARGET_CC:?}" "${JSC_TARGET_CXX:?}" "${JSC_ICU_PREFIX:?}" "${JSC_REDUCED_ICU:?}" "${JSC_ATOMIC:?}" "${JSC_MUSL_LIB:?}"
    build=$JSC_BUILD
    profile "$build/cmakeconfig.h"
    for path in "$build/lib/libJavaScriptCore.a" "$build/lib/libWTF.a" "$build/lib/libbmalloc.a" "$JSC_ICU_PREFIX/lib/libicui18n.a" "$JSC_ICU_PREFIX/lib/libicuuc.a" "$JSC_REDUCED_ICU" "$JSC_ATOMIC" "$JSC_MUSL_LIB/libdl.a"; do need_file "$path"; done
    objdir="$build/Source/JavaScriptCore/CMakeFiles/JavaScriptCoreJIT.dir"
    dir "$objdir"
    mapfile -d '' -t interpreter_objects < <(find "$objdir" -name '*.o' -print0 | LC_ALL=C sort -z)
    [[ ${#interpreter_objects[@]} -eq 53 ]] || die "Expected 53 upstream interpreter objects; got ${#interpreter_objects[@]}"
    [[ ! -e "$JSC_OUTPUT" ]] || die 'Link requires a new output directory'
    mkdir -p "$JSC_OUTPUT"
    "$JSC_TARGET_CC" -O2 -I"$build/JavaScriptCore/Headers" -c "$here/witness.c" -o "$JSC_OUTPUT/witness.o"
    "$JSC_TARGET_CXX" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-all \
        -o "$JSC_OUTPUT/jsc-witness-size" "$JSC_OUTPUT/witness.o" "${interpreter_objects[@]}" \
        -Wl,--start-group "$build/lib/libJavaScriptCore.a" "$build/lib/libWTF.a" "$build/lib/libbmalloc.a" \
        "$JSC_ICU_PREFIX/lib/libicui18n.a" "$JSC_ICU_PREFIX/lib/libicuuc.a" "$JSC_REDUCED_ICU" "$JSC_ATOMIC" \
        -Wl,--end-group "$JSC_MUSL_LIB/libdl.a"
    LC_ALL=C readelf -h "$JSC_OUTPUT/jsc-witness-size" | grep -Eq 'Machine:[[:space:]]+Advanced Micro Devices X86-64' || die 'Expected x86-64 ELF'
    if LC_ALL=C readelf -l "$JSC_OUTPUT/jsc-witness-size" | grep -q INTERP; then die 'Expected a static ELF'; fi
    file "$JSC_OUTPUT/jsc-witness-size"
    stat -c '%s bytes' "$JSC_OUTPUT/jsc-witness-size"
    sha256sum "$JSC_OUTPUT/jsc-witness-size"
    ;;
qemu)
    : "${JSC_OUTPUT:?}" "${JSC_KERNEL:?}" "${JSC_STOCK:?}" "${JSC_TEMPLATE:?}" "${JSC_ISO_BUILDER:?}" "${JSC_QEMU_HARNESS:?}" "${JSC_QEMU_DATA:?}"
    ram=${JSC_RAM_MIB:-256}
    [[ "$ram" == 256 || "$ram" == 512 ]] || die 'Qualified witness lanes use 256 or 512 MiB'
    for path in "$JSC_OUTPUT/jsc-witness-size" "$JSC_KERNEL" "$JSC_STOCK" "$JSC_ISO_BUILDER" "$JSC_QEMU_HARNESS"; do need_file "$path"; done
    dir "$JSC_TEMPLATE"; dir "$JSC_QEMU_DATA"
    iso="$JSC_OUTPUT/jsc-native-$ram.iso"
    run="$JSC_OUTPUT/qemu-$ram"
    [[ ! -e "$iso" && ! -e "$run" ]] || die 'QEMU replay requires fresh ISO and run paths'
    python3 "$JSC_ISO_BUILDER" --kernel "$JSC_KERNEL" --stock "$JSC_STOCK" --template "$JSC_TEMPLATE" --output "$iso" "$JSC_OUTPUT/jsc-witness-size"
    python3 "$JSC_QEMU_HARNESS" --mem "${ram}M" --iso "$iso" --markers-file "$here/markers.json" --workdir "$run" --qmp-transport stdio --qemu-arg=-L --qemu-arg="$JSC_QEMU_DATA" --json
    ;;
*) usage; exit 2 ;;
esac
