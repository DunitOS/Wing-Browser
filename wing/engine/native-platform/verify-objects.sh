#!/bin/sh
# Compile-only embedded WPEPlatform adapter plus independent raster/clip witnesses.
# Requires pinned upstream release and actual target dependencies; never
# substitutes host GLib, host XKB, or a fake WPEPlatform implementation.
set -eu
: "${WPE_SOURCE_ARCHIVE:?official wpewebkit-2.54.5.tar.xz}"
: "${DUNIT_GLIB_PREFIX:?qualified Dunit GLib /system staging prefix}"
: "${DUNIT_XKB_PREFIX:?qualified Dunit xkbcommon /system staging prefix}"
: "${DUNIT_RUNTIME_CC:?strict Dunit runtime C compiler}"
: "${DUNIT_RUNTIME_CXX:?strict Dunit C++ linker driver}"
: "${DUNIT_QPA_ARCHIVE:?qualified native private multi-surface QPA archive}"
: "${GLIB_MKENUMS:?host glib-mkenums from real upstream GLib}"
: "${LLVM_AR:?pinned llvm-ar}"
: "${OUT_DIR:?build output directory}"
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
OUT_DIR=$(realpath -m "$OUT_DIR")
verify() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
verify f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c "$WPE_SOURCE_ARCHIVE"
verify 980fede4310f47d640e2a8e054b6f3a67ee69cb8d657573dd2d6ffc9c7d22dd8 "$DUNIT_QPA_ARCHIVE"
verify 125ebfc5c434484937f70461384faf74b83ae29dcea14e37a13c73fef73a1a90 "$here/tests/dunit_qpa_private.h"
verify aac34a6e47f67dc9908bdc118df5aa0c57f39279419113a0fa7fc790616fccde "$here/keymap-data/evdev-pc105-us.xkb"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
mkdir -p "$work/upstream" "$work/include/wpe" "$work/build"
# Only upstream header templates/CMake manifest are needed to compile adapter.
tar xf "$WPE_SOURCE_ARCHIVE" --strip-components=1 -C "$work/upstream" wpewebkit-2.54.5/Source/WebKit/WPEPlatform
wpe="$work/upstream/Source/WebKit/WPEPlatform"
cp "$wpe"/wpe/*.h "$work/include/wpe/"
sed -e 's/^#cmakedefine WPE_PLATFORM_HEADLESS/#define WPE_PLATFORM_HEADLESS/' -e 's/^#cmakedefine \(.*\)$/\/\* #undef \1 \*\//' "$wpe/wpe/WPEConfig.h.in" > "$work/include/wpe/WPEConfig.h"
sed -e 's/@PROJECT_VERSION_MAJOR@/2/g' -e 's/@PROJECT_VERSION_MINOR@/54/g' -e 's/@PROJECT_VERSION_MICRO@/5/g' "$wpe/wpe/WPEVersion.h.in" > "$work/include/wpe/WPEVersion.h"
python3 - "$wpe" "$work/include/wpe" "$GLIB_MKENUMS" <<'PY'
from pathlib import Path
import re,sys,subprocess
root,include,mkenum=map(Path,sys.argv[1:])
manifest=(root/'CMakeLists.txt').read_text()
headers=manifest.split('set(WPEPlatform_INSTALLED_HEADERS',1)[1].split(')',1)[0]
headers=[str(include/x) for x in re.findall(r'/wpe/([^\s]+\.h)',headers) if x!='WPEEnumTypes.h']
out=subprocess.check_output([str(mkenum),'--template',str(root/'wpe/WPEEnumTypes.h.in'),*headers],text=True)
out=out.replace('w_pe','wpe').replace('WPE_TYPE_PE','WPE_TYPE').replace('WPE_TYPEEGL','WPE_TYPE_EGL').replace('wpeegl','wpe_egl')
(include/'WPEEnumTypes.h').write_text(out)
PY
cp -a "$DUNIT_GLIB_PREFIX/include/glib-2.0" "$work/include/"
cp "$DUNIT_GLIB_PREFIX/lib/glib-2.0/include/glibconfig.h" "$work/include/glib-2.0/"
cp -a "$DUNIT_XKB_PREFIX/include/xkbcommon" "$work/include/"
cp "$here"/content.c "$here"/content.h "$here"/keymap.c "$here"/keymap.h "$here"/blit.c "$here"/blit.h "$work/build/"
cp "$here"/tests/*.[ch] "$work/build/"
cp "$DUNIT_QPA_ARCHIVE" "$work/build/libdunit_qpa_private.a"
cd "$work"
for unit in content keymap blit raster content_api_witness raster_witness blit_witness; do
    "$DUNIT_RUNTIME_CC" -std=c17 -O2 -Wall -Werror -Iinclude -Iinclude/glib-2.0 -Ibuild -c "build/$unit.c" -o "build/$unit.o"
done
"$LLVM_AR" rcsD build/libwing-wpe-content.a build/content.o build/keymap.o build/blit.o
"$DUNIT_RUNTIME_CXX" build/raster_witness.o build/raster.o build/libdunit_qpa_private.a -o build/wpe_raster_witness
 "$DUNIT_RUNTIME_CXX" build/blit_witness.o build/blit.o -o build/wing_blit_witness
install -d "$OUT_DIR"
install -m 644 build/libwing-wpe-content.a build/content_api_witness.o "$OUT_DIR/"
install -m 755 build/wpe_raster_witness build/wing_blit_witness "$OUT_DIR/"
printf '%s\n' 'Embedded native adapter objects compiled. Content API witness remains unlinked pending actual target WPEPlatform/WebKit library.'
