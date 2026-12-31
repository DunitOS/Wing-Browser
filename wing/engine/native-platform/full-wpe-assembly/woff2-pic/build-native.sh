#!/usr/bin/env bash
# Build the original upstream library targets only, no guest execution.
set -euo pipefail
if [ "$#" != 4 ]; then echo "Usage: $0 DUNIT_RESUME SHARED_TOOLCHAIN SOURCE_ARCHIVE_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); T=$(realpath "$2"); A=$(realpath "$3"); D=$(realpath -m "$4")
source "$R/env.sh"
(cd "$A"; sha256sum -c <<'HASH'
98d35d11a78dc453aebb7d10c3748f3f73ff78c8267c0dc697b8631f67bf7e8f  brotli-1.2.1.tar.gz
add272bb09e6384a4833ffca4896350fdb16e0ca22df68c0384773c67a175594  woff2-1.0.2.tar.gz
HASH
)
mkdir -p "$D/stage/system/lib/pkgconfig"
tar xf "$A/brotli-1.2.1.tar.gz" -C "$D"
tar xf "$A/woff2-1.0.2.tar.gz" -C "$D"
export DUNIT_WPE_PREFIX="$D/stage" DUNIT_WPE_BUILD_ROOT="$D" DUNIT_SHARED_RUNTIME="$T/runtime-pic"
common=(-G Ninja "-DCMAKE_TOOLCHAIN_FILE=$T/target-shared.cmake" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/system -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_INSTALL_INCLUDEDIR=include -DCMAKE_EXPORT_COMPILE_COMMANDS=ON)
cmake -S "$D/brotli-1.2.1" -B "$D/brotli-build" "${common[@]}" -DBUILD_SHARED_LIBS=ON -DBROTLI_BUILD_FOR_PACKAGE=ON -DBROTLI_BUILD_TOOLS=OFF
ninja -C "$D/brotli-build" -j2 brotlicommon brotlidec brotlienc brotlicommon-static brotlidec-static brotlienc-static
DESTDIR="$D/stage" cmake --install "$D/brotli-build"
cmake -S "$D/woff2-1.0.2" -B "$D/woff2-build" "${common[@]}" -DBUILD_SHARED_LIBS=ON -DCANONICAL_PREFIXES=ON
ninja -C "$D/woff2-build" -j2 woff2common woff2dec woff2enc
DESTDIR="$D/stage" cmake --install "$D/woff2-build"
cmake -S "$D/woff2-1.0.2" -B "$D/woff2-static-build" "${common[@]}" -DBUILD_SHARED_LIBS=OFF -DCANONICAL_PREFIXES=ON
ninja -C "$D/woff2-static-build" -j2 woff2common woff2dec woff2enc
for n in woff2common woff2dec woff2enc; do install -m 644 "$D/woff2-static-build/lib$n.a" "$D/stage/system/lib/lib$n.a"; done
for n in brotlicommon brotlidec brotlienc; do ln -sfn "lib$n-static.a" "$D/stage/system/lib/lib$n.a"; done
install -D -m 644 "$D/brotli-1.2.1/LICENSE" "$D/stage/system/share/licenses/brotli/LICENSE"
install -D -m 644 "$D/woff2-1.0.2/LICENSE" "$D/stage/system/share/licenses/woff2/LICENSE"
