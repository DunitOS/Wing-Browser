#!/bin/sh
# Build upstream native static libjpeg API only, without optional acceleration.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT}"
: "${DUNIT_NATIVE_CC:?set DUNIT_NATIVE_CC to DunitOS tools/dunit-native-cc}"
: "${DESTDIR:?set DESTDIR}"
sha=6d47c2b56790451c118a7a5d6a905c7a0f0ca51ba7adeaf5321f576d95ed385a
url=https://github.com/libjpeg-turbo/libjpeg-turbo/releases/download/3.2.2/libjpeg-turbo-3.2.2.tar.gz
DUNIT_SYSROOT=$(CDPATH= cd -- "$DUNIT_SYSROOT" && pwd)
DUNIT_NATIVE_CC=$(realpath "$DUNIT_NATIVE_CC")
DUNIT_HOST_CC=${DUNIT_HOST_CC:-cc}
export DUNIT_SYSROOT DUNIT_NATIVE_CC DUNIT_HOST_CC
[ -x "$DUNIT_SYSROOT/bin/dunit-cc" ] && [ -x "$DUNIT_NATIVE_CC" ]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
mkdir "$work/src"
if [ -n "${LIBJPEG_TURBO_SRC:-}" ]; then
    cp -- "$LIBJPEG_TURBO_SRC" "$work/upstream.tar.gz"
else
    curl --proto '=https' -fL "$url" -o "$work/upstream.tar.gz"
fi
printf '%s  %s\n' "$sha" "$work/upstream.tar.gz" | sha256sum -c -
tar -xzf "$work/upstream.tar.gz" --strip-components=1 -C "$work/src"
cat > "$work/target-cc" <<'WRAPPER'
#!/bin/sh
exec env CC="$DUNIT_NATIVE_CC" "$DUNIT_SYSROOT/bin/dunit-cc" "$@"
WRAPPER
chmod 755 "$work/target-cc"
# CMake's Linux model gives the appropriate conventional Unix build settings
# (not a Linux runtime claim). Cross mode avoids executing any target probe on
# the host. Dunit wrapper supplies target headers, ISA and musl linkage.
# Limit the installed API to classic libjpeg, without the separate TurboJPEG
# wrapper, duplicated bundled PNG codec, utilities, shared libs or tests.
cmake -S "$work/src" -B "$work/build" -G 'Unix Makefiles' \
    -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=x86_64 \
    -DCMAKE_C_COMPILER="$work/target-cc" \
    -DCMAKE_AR="$DUNIT_SYSROOT/bin/x86_64-dunit-ar" \
    -DCMAKE_RANLIB="$(command -v ranlib)" \
    -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS_RELEASE='-O2 -DNDEBUG -ffunction-sections -fdata-sections -fPIC' \
    -DBUILD=20261217 -DENABLE_STATIC=ON -DENABLE_SHARED=OFF \
    -DWITH_SIMD=OFF -DREQUIRE_SIMD=OFF -DWITH_TURBOJPEG=OFF -DWITH_TOOLS=OFF -DWITH_TESTS=OFF \
    -DWITH_JPEG7=OFF -DWITH_JPEG8=OFF
cmake --build "$work/build" --target jpeg-static --parallel "${JOBS:-2}"
[ -f "$work/build/libjpeg.a" ]
# Install only upstream's libjpeg public headers and actual license notices.
install -d "$DESTDIR/system/lib" "$DESTDIR/system/include" "$DESTDIR/system/share/licenses/libjpeg-turbo"
install -m 644 "$work/build/libjpeg.a" "$DESTDIR/system/lib/libjpeg.a"
install -m 644 "$work/build/jconfig.h" "$work/src/src/jerror.h" "$work/src/src/jmorecfg.h" "$work/src/src/jpeglib.h" "$DESTDIR/system/include/"
install -m 644 "$work/src/LICENSE.md" "$work/src/README.ijg" "$DESTDIR/system/share/licenses/libjpeg-turbo/"

# Publish actual metadata for this exact native static codec.
install -d "$DESTDIR/system/lib/pkgconfig"
install -m 644 "$here/pkgconfig/libjpeg.pc" "$DESTDIR/system/lib/pkgconfig/"
