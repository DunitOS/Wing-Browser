#!/bin/sh
# Native target static 8-bit PCRE2 interpreter, no JIT or executable-memory allocator.
set -eu
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT}"
: "${DESTDIR:?set DESTDIR}"
: "${DUNIT_NATIVE_CC:?set DUNIT_NATIVE_CC to DunitOS tools/dunit-native-cc}"
url=https://github.com/PCRE2Project/pcre2/releases/download/pcre2-10.50/pcre2-10.50.tar.gz
sha=6b82c13aec938cc8187e31d067277160ebd2262524c3ecd2dbf392511d623e4d
DUNIT_SYSROOT=$(CDPATH= cd -- "$DUNIT_SYSROOT" && pwd)
DUNIT_NATIVE_CC=$(realpath "$DUNIT_NATIVE_CC")
DUNIT_HOST_CC=${DUNIT_HOST_CC:-cc}
export DUNIT_SYSROOT DUNIT_NATIVE_CC DUNIT_HOST_CC
[ -x "$DUNIT_SYSROOT/bin/dunit-cc" ] && [ -x "$DUNIT_NATIVE_CC" ]
recipe_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
mkdir "$work/src"
if [ -n "${PCRE2_TARBALL:-}" ]; then archive=$PCRE2_TARBALL; else archive=$work/pcre2.tar.gz; curl --fail --location --silent --show-error "$url" -o "$archive"; fi
printf '%s  %s\n' "$sha" "$archive" | sha256sum -c -
tar -xzf "$archive" --strip-components=1 -C "$work/src"
git -C "$work/src" apply --check "$recipe_dir/patches/0001-config-sub-dunit.patch"
git -C "$work/src" apply "$recipe_dir/patches/0001-config-sub-dunit.patch"
cat >"$work/target-cc" <<'WRAPPER'
#!/bin/sh
exec env CC="$DUNIT_NATIVE_CC" "$DUNIT_SYSROOT/bin/dunit-cc" "$@"
WRAPPER
chmod 755 "$work/target-cc"
(
 cd "$work/src"
 ./configure --build="$(sh config.guess)" --host=x86_64-unknown-dunit \
   --prefix=/system --disable-shared --enable-static --disable-symvers \
   --enable-pcre2-8 --disable-pcre2-16 --disable-pcre2-32 --enable-unicode \
   --disable-jit --disable-jit-sealloc --disable-pcre2grep-jit \
   --disable-pcre2grep-callout --disable-pcre2grep-callout-fork \
   --disable-pcre2grep-libz --disable-pcre2grep-libbz2 \
   --disable-pcre2test-libreadline --disable-pcre2test-libedit \
   CC="$work/target-cc" AR="$DUNIT_SYSROOT/bin/x86_64-dunit-ar" \
   CFLAGS='-O2 -ffunction-sections -fdata-sections -fPIC -U__linux__ -U__linux -Ulinux' \
   LDFLAGS='-static -Wl,--gc-sections'
 make -j"${JOBS:-2}" libpcre2-8.la libpcre2-posix.la
)
install -d "$DESTDIR/system/lib/pkgconfig" "$DESTDIR/system/include" "$DESTDIR/system/share/licenses/pcre2"
install -m 644 "$work/src/.libs/libpcre2-8.a" "$work/src/.libs/libpcre2-posix.a" "$DESTDIR/system/lib/"
install -m 644 "$work/src/src/pcre2.h" "$work/src/src/pcre2posix.h" "$DESTDIR/system/include/"
install -m 644 "$work/src/libpcre2-8.pc" "$work/src/libpcre2-posix.pc" "$DESTDIR/system/lib/pkgconfig/"
install -m 644 "$work/src/LICENCE.md" "$DESTDIR/system/share/licenses/pcre2/LICENCE.md"
