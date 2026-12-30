#!/bin/bash
# Real upstream WPEPlatform 2.54.5, standalone SDK-content witness, no WebCore.
set -euo pipefail
: "${WPE_SOURCE_ARCHIVE:?pinned upstream archive}"
: "${WPE_SOURCE_ROOT:?extracted upstream source root}"
: "${DUNIT_WTF_BUILD:?native WTF/bmalloc build with generated headers}"
: "${DUNIT_DEPS:?native dependency system prefix}"
: "${DUNIT_RUNTIME_CC:?target C wrapper}"
: "${DUNIT_RUNTIME_CXX:?target C++ wrapper}"
: "${DUNIT_QPA_ARCHIVE:?qualified native private QPA archive}"
: "${DUNIT_ATOMIC_ARCHIVE:?native libatomic}"
: "${DUNIT_ICU_DATA_ARCHIVE:?native reduced ICU data for fixture}"
: "${DUNIT_DL_ARCHIVE:?native libdl}"
: "${GLIB_MKENUMS:?host glib-mkenums}"
: "${LLVM_AR:?native archive tool}"
: "${OUT_DIR:?build folder}"
: "${ADAPTER_DIR:?Wing engine native-platform source directory}"
here=$(cd "$(dirname "$0")" && pwd)
verify() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
verify f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c "$WPE_SOURCE_ARCHIVE"
verify 980fede4310f47d640e2a8e054b6f3a67ee69cb8d657573dd2d6ffc9c7d22dd8 "$DUNIT_QPA_ARCHIVE"
verify aac34a6e47f67dc9908bdc118df5aa0c57f39279419113a0fa7fc790616fccde "$ADAPTER_DIR/keymap-data/evdev-pc105-us.xkb"
WPE_SOURCE_ROOT=$(realpath "$WPE_SOURCE_ROOT")
DUNIT_WTF_BUILD=$(realpath "$DUNIT_WTF_BUILD")
DUNIT_DEPS=$(realpath "$DUNIT_DEPS")
ADAPTER_DIR=$(realpath "$ADAPTER_DIR")
P="$WPE_SOURCE_ROOT/Source/WebKit/WPEPlatform"
mkdir -p "$OUT_DIR"; cd "$OUT_DIR"
mkdir -p include/wpe obj
# Verify source bytes used in the WPEPlatform translation units against the archive.
python3 - "$WPE_SOURCE_ARCHIVE" "$P" "$here/sources.txt" <<'PY'
import sys,tarfile,pathlib
arc,p,manifest=map(pathlib.Path,sys.argv[1:])
prefix='wpewebkit-2.54.5/Source/WebKit/WPEPlatform/'
expected=set(manifest.read_text().splitlines())
# Verify every upstream WPEPlatform source/header/template even if this profile
# does not compile optional platform-specific modules.
seen=set()
with tarfile.open(arc,'r|xz') as f:
 for member in f:
  if not member.isfile() or not member.name.startswith(prefix): continue
  rel=member.name[len(prefix):]
  if not (rel.endswith(('.cpp','.h','.in')) or rel=='CMakeLists.txt'): continue
  assert (p/rel).read_bytes()==f.extractfile(member).read(),rel
  if rel.startswith('wpe/'): seen.add(rel[4:])
assert expected <= seen,expected-seen
PY
# Avoid two copies of pragma-once headers, which would duplicate declarations.
for h in "$P"/wpe/*.h; do ln -sf "$h" "include/wpe/$(basename "$h")"; done
sed -e 's/^#cmakedefine \(.*\)$/\/\* #undef \1 \*\//' "$P/wpe/WPEConfig.h.in" > include/wpe/WPEConfig.h
sed -e 's/@PROJECT_VERSION_MAJOR@/2/g' -e 's/@PROJECT_VERSION_MINOR@/54/g' -e 's/@PROJECT_VERSION_MICRO@/5/g' "$P/wpe/WPEVersion.h.in" > include/wpe/WPEVersion.h
cp "$DUNIT_WTF_BUILD/cmakeconfig.h" include/
python3 - "$P" "$GLIB_MKENUMS" <<'PY'
import sys,re,subprocess
from pathlib import Path
p,tool=map(Path,sys.argv[1:]); include=Path('include/wpe')
manifest=(p/'CMakeLists.txt').read_text().split('set(WPEPlatform_INSTALLED_HEADERS',1)[1].split(')',1)[0]
headers=[str(include/x) for x in re.findall(r'/wpe/([^\s]+\.h)',manifest) if x!='WPEEnumTypes.h']
for ext,egl in [('h','WPE_TYPE_EGL'),('cpp','WPE_TYPE_GL')]:
 out=subprocess.check_output([str(tool),'--template',str(p/'wpe'/f'WPEEnumTypes.{ext}.in'),*headers],text=True)
 out=out.replace('w_pe','wpe').replace('WPE_TYPE_PE','WPE_TYPE').replace('WPE_TYPEEGL',egl).replace('wpeegl','wpe_egl')
 (include/f'WPEEnumTypes.{ext}').write_text(out)
PY
args=(-std=c++23 -O2 -DNDEBUG -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBKIT=1 -DUSE_GLIB=1 -DENABLE_2022_GLIB_API=1 -DEGL_NO_PLATFORM_SPECIFIC_TYPES=1 -DWPE_PLATFORM_COMPILATION=1 '-DWPE_PLATFORM_MODULE_DIR="/system/lib/wpe-platform-2.0/modules"' -ffunction-sections -fdata-sections -Iinclude -Iinclude/wpe -I"$P" -I"$P/wpe" -I"$DUNIT_WTF_BUILD/WTF/Headers" -I"$DUNIT_WTF_BUILD/bmalloc/Headers" -I"$WPE_SOURCE_ROOT/Source/WTF" -isystem "$DUNIT_DEPS/include" -isystem "$DUNIT_DEPS/include/glib-2.0" -isystem "$DUNIT_DEPS/lib/glib-2.0/include")
objects=()
while read -r unit; do
 extra=(); [[ "$unit" != WPESettings.cpp ]] || extra+=(-include vector)
 obj="obj/${unit%.cpp}.o"; objects+=("$obj")
 "$DUNIT_RUNTIME_CXX" "${args[@]}" "${extra[@]}" -c "$P/wpe/$unit" -o "$obj"
done < "$here/sources.txt"
"$DUNIT_RUNTIME_CXX" "${args[@]}" -c include/wpe/WPEEnumTypes.cpp -o obj/WPEEnumTypes.o
objects+=(obj/WPEEnumTypes.o)
"$LLVM_AR" rcsD libWPEPlatform.a "${objects[@]}"
args=(-std=c17 -O2 -Wall -Werror -Iinclude -I"$ADAPTER_DIR" -I"$ADAPTER_DIR/tests" -isystem "$DUNIT_DEPS/include" -isystem "$DUNIT_DEPS/include/glib-2.0" -isystem "$DUNIT_DEPS/lib/glib-2.0/include")
for unit in content keymap blit; do "$DUNIT_RUNTIME_CC" "${args[@]}" -c "$ADAPTER_DIR/$unit.c" -o "obj/$unit.o"; done
"$DUNIT_RUNTIME_CC" "${args[@]}" -c "$here/content_api_witness.c" -o obj/content_api_witness.o
sed "s|candidate/keymap-data/|$ADAPTER_DIR/keymap-data/|" "$here/map.S" > map.S
"$DUNIT_RUNTIME_CC" -c map.S -o obj/map.o
lib="$DUNIT_DEPS/lib"
"$DUNIT_RUNTIME_CXX" -Wl,--gc-sections -Wl,--strip-debug -o content_api_witness obj/content_api_witness.o obj/map.o obj/content.o obj/keymap.o obj/blit.o -Wl,--start-group libWPEPlatform.a "$DUNIT_QPA_ARCHIVE" "$DUNIT_WTF_BUILD/lib/libWTF.a" "$DUNIT_WTF_BUILD/lib/libbmalloc.a" "$lib/libepoxy.a" "$lib/libxkbcommon.a" "$lib/libgio-2.0.a" "$lib/libgobject-2.0.a" "$lib/libgmodule-2.0.a" "$lib/libglib-2.0.a" "$lib/libffi-call.a" "$lib/libpcre2-8.a" "$lib/libz.a" "$DUNIT_ATOMIC_ARCHIVE" "$lib/libicuuc.a" "$DUNIT_ICU_DATA_ARCHIVE" -Wl,--end-group "$DUNIT_DL_ARCHIVE"
sha256sum libWPEPlatform.a content_api_witness
