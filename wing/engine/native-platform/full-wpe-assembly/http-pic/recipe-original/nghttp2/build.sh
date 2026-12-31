#!/bin/sh
set -eu
: "${DUNIT_SYSROOT:?set native Dunit SDK sysroot}"
: "${DUNIT_NATIVE_CC:?set actual host C cross-compiler}"
: "${DESTDIR:?set install root}"
recipe=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DUNIT_SYSROOT=$(realpath "$DUNIT_SYSROOT")
DUNIT_NATIVE_CC=$(realpath "$DUNIT_NATIVE_CC")
DESTDIR=$(realpath -m "$DESTDIR")
export DUNIT_SYSROOT DUNIT_NATIVE_CC
w=$(mktemp -d); trap 'rm -rf -- "$w"' EXIT HUP INT TERM
src="$w/nghttp2-1.72.0.tar.xz"
if [ -n "${NGHTTP2_SRC:-}" ]; then cp "$NGHTTP2_SRC" "$src"; else curl --proto '=https' -fL 'https://github.com/nghttp2/nghttp2/releases/download/v1.72.0/nghttp2-1.72.0.tar.xz' -o "$src"; fi
printf '19c0d906518f5bdd83d15a682380c5feada51af719ba80060d0d8b770ee7ef6e  %s\n' "$src" | sha256sum -c -
tar xf "$src" -C "$w"
cd "$w/nghttp2-1.72.0"; patch -p1 < "$recipe/patches/0001-dunit-target-name.patch"
cat > "$w/target-cc" <<'WRAPPER'
#!/bin/sh
exec env CC="$DUNIT_NATIVE_CC" "$DUNIT_SYSROOT/bin/dunit-cc" "$@"
WRAPPER
chmod 755 "$w/target-cc"
mkdir "$w/build"; cd "$w/build"
CC="$w/target-cc" AR="$DUNIT_SYSROOT/bin/x86_64-dunit-ar" CFLAGS='-O2 -ffunction-sections -fdata-sections' ../nghttp2-1.72.0/configure --host=x86_64-unknown-dunit --build=x86_64-pc-linux-gnu --enable-lib-only --disable-shared --enable-static --prefix=/system
make -j"${JOBS:-2}" -C lib
make -C lib DESTDIR="$DESTDIR" install
rm -f "$DESTDIR/system/lib/libnghttp2.la"
install -d "$DESTDIR/system/share/licenses/nghttp2"
install -m 644 ../nghttp2-1.72.0/COPYING "$DESTDIR/system/share/licenses/nghttp2/"
