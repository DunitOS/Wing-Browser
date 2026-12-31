#!/bin/sh
# Build official Expat release 2.11.0 from the prepared exact Git source.
# Experimental trusted-local-input dependency; not an untrusted XML guarantee.
set -eu
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT to the native Dunit musl SDK}"
: "${DUNIT_NATIVE_CC:?set DUNIT_NATIVE_CC to DunitOS tools/dunit-native-cc}"
: "${DESTDIR:?set DESTDIR to an isolated package stage}"
: "${EXPAT_SRC:?set EXPAT_SRC to a prepared pinned upstream Git checkout}"
: "${CMAKE:=cmake}"
rev=bbdb35e85b68284cb20ad8876c56e9b80175babb
[ "$(git -C "$EXPAT_SRC" rev-parse --verify "$rev^{commit}")" = "$rev" ]
DUNIT_SYSROOT=$(CDPATH= cd -- "$DUNIT_SYSROOT" && pwd)
DUNIT_NATIVE_CC=$(realpath "$DUNIT_NATIVE_CC")
DUNIT_HOST_CC=${DUNIT_HOST_CC:-cc}
[ -x "$DUNIT_SYSROOT/bin/dunit-cc" ] && [ -x "$DUNIT_NATIVE_CC" ]
[ -x "$DUNIT_SYSROOT/bin/x86_64-dunit-ar" ]
mkdir -p "$DESTDIR"
DESTDIR=$(CDPATH= cd -- "$DESTDIR" && pwd)
export DUNIT_SYSROOT DUNIT_NATIVE_CC DUNIT_HOST_CC
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
mkdir "$work/src"
git -C "$EXPAT_SRC" archive "$rev" expat | tar -xf - -C "$work/src"
[ -f "$work/src/expat/CMakeLists.txt" ] && [ -f "$work/src/expat/COPYING" ]
cat > "$work/target-cc" <<'WRAPPER'
#!/bin/sh
exec env CC="$DUNIT_NATIVE_CC" "$DUNIT_SYSROOT/bin/dunit-cc" "$@"
WRAPPER
chmod 755 "$work/target-cc"
# Cross-compilation feature checks must actually link against native libc;
# do not use CMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY, which could accept
# declarations without symbols. The cross toolchain never runs target code.
# Enforce the existing native OS entropy functions; never XML_POOR_ENTROPY or
# a replacement entropy implementation. Do not build hostile-input/fuzz suites.
"$CMAKE" -S "$work/src/expat" -B "$work/build" -G 'Unix Makefiles' \
    -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=x86_64 \
    -DCMAKE_C_COMPILER="$work/target-cc" -DCMAKE_AR="$DUNIT_SYSROOT/bin/x86_64-dunit-ar" \
    -DCMAKE_FIND_ROOT_PATH="$DUNIT_SYSROOT" \
    -DCMAKE_FIND_ROOT_PATH_MODE_PROGRAM=NEVER \
    -DCMAKE_FIND_ROOT_PATH_MODE_LIBRARY=ONLY \
    -DCMAKE_FIND_ROOT_PATH_MODE_INCLUDE=ONLY \
    -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=ONLY \
    "-DCMAKE_C_FLAGS=-ffunction-sections -fdata-sections -fPIC -ffile-prefix-map=$work/src/expat=/usr/src/expat-2.11.0 -ffile-prefix-map=$work/build=/usr/src/expat-2.11.0/build" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/system \
    -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_INSTALL_INCLUDEDIR=include \
    -DEXPAT_SHARED_LIBS=OFF -DEXPAT_BUILD_TOOLS=OFF -DEXPAT_BUILD_EXAMPLES=OFF \
    -DEXPAT_BUILD_TESTS=OFF -DEXPAT_BUILD_FUZZERS=OFF -DEXPAT_BUILD_DOCS=OFF \
    -DEXPAT_BUILD_PKGCONFIG=ON \
    -DEXPAT_WITH_GETENTROPY=ON -DEXPAT_WITH_GETRANDOM=ON -DEXPAT_WITH_SYS_GETRANDOM=ON
"$CMAKE" --build "$work/build" --parallel "${JOBS:-2}"
DESTDIR="$DESTDIR" "$CMAKE" --install "$work/build"
licenses="$DESTDIR/system/share/licenses/expat"
install -d "$licenses"
install -m 644 "$work/src/expat/COPYING" "$licenses/COPYING"
install -m 644 "$work/src/expat/AUTHORS" "$licenses/AUTHORS"
