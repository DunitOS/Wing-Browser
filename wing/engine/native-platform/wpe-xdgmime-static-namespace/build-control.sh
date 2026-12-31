#!/usr/bin/env bash
# Real pinned WebKit bundled XDGMIME + real native GIO consumer link only.
# Reads an actual configured WPE source/build graph; does not mutate it.
set -euo pipefail
[[ $# == 5 ]] || { echo "Usage: $0 SDK_ROOT WPE_SOURCE WPE_BUILD SELECTED_NATIVE_PREFIX FRESH_OUT_UNDER_SDK" >&2; exit 2; }
BASE=$(cd "$(dirname "$0")" && pwd -P)
SDK=$(realpath "$1"); SOURCE=$(realpath "$2"); BUILD=$(realpath "$3"); P=$(realpath "$4"); OUT=$(realpath -m "$5")
T="$SDK/full-wpe-assembly-work/shared-toolchain"; S="$SOURCE/Source/ThirdParty/xdgmime"
[[ "$SOURCE" == "$SDK/"* && "$BUILD" == "$SDK/"* && "$P" == "$SDK/"* && "$OUT" == "$SDK/"* && ! -e "$OUT" && -f "$BUILD/compile_commands.json" ]] || { echo 'Refuse outside/existing or unconfigured source/build input' >&2; exit 2; }
printf '%s  %s\n' 04b66a99f6d4f766ade86a7e563ce0f8f0cc88e984278eee85c011594f42287a "$P/system/lib/libgio-2.0.a" | sha256sum -c -
mkdir -p "$OUT/src" "$OUT/objects"
cp -- "$S/src/"*.c "$S/src/"*.h "$OUT/src/"
# Exact original or exact already-corrected source only.
python3 - "$OUT" <<'PY'
import pathlib,sys,hashlib,re
out=pathlib.Path(sys.argv[1]);items=[('xdgmimeint.h','f5f765b8a5388cc1e7fcd446b20f894233e6ad873bf54cc3f07f6b551bc1d26b','62d997a5b9bc5041dd0b03333a34b39069d37cce09964d554bff54c9323dedc7','#define _xdg_reverse_ucs4    XDG_RESERVED_ENTRY(reverse_ucs4)','#define _xdg_binary_or_text_fallback XDG_RESERVED_ENTRY(binary_or_text_fallback)'),('xdgmimecache.h','1ff0b96720696b9059e4202fd0c627bf08f2013b747d51512dd554d87fd551bc','a4e05905845127b8326bfb2eea6c8fea72fd1bd8dbc5ef4f375e234d0842b5a3','#define _xdg_mime_cache_glob_dump                     XDG_RESERVED_ENTRY(cache_glob_dump)','#define _caches                                     XDG_RESERVED_ENTRY(caches)')]
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for name,pre,post,needle,addition in items:
 p=out/'src'/name
 if sha(p)==pre:
  x=p.read_text();assert x.count(needle)==1;p.write_text(x.replace(needle,needle+'\n'+addition))
 assert sha(p)==post,name
PY
# shellcheck source=/dev/null
source "$SDK/env.sh"
export DUNIT_WPE_PREFIX="$P" DUNIT_WPE_BUILD_ROOT="$OUT" DUNIT_SHARED_RUNTIME="$T/runtime-pic" PKG_CONFIG_PATH= PKG_CONFIG_SYSROOT_DIR="$P" PKG_CONFIG_LIBDIR="$P/system/lib/pkgconfig"
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH OBJC_INCLUDE_PATH LIBRARY_PATH LD_LIBRARY_PATH CFLAGS CXXFLAGS LDFLAGS CMAKE_PREFIX_PATH
python3 - "$BUILD" "$S" "$OUT" <<'PY'
import json,pathlib,subprocess,shlex,sys,hashlib
build,source,out=map(pathlib.Path,sys.argv[1:]);commands=json.loads((build/'compile_commands.json').read_text());xs=[x for x in commands if 'CMakeFiles/xdgmime.dir/' in x['command']];assert len(xs)==8,len(xs)
for x in xs:
 a=shlex.split(x['command']);assert '-DXDG_PREFIX=_wk_xdg' in a;src=pathlib.Path(x['file']);assert src.parent==source/'src';obj=out/'objects'/(src.name+'.o');i=a.index('-o');a[i+1]=str(obj);a=[v.replace(str(source/'src'),str(out/'src')) for v in a];assert '-MF' not in a;result=subprocess.run(a,cwd=x['directory'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/'objects'/(src.name+'.log')).write_bytes((shlex.join(a)+'\n').encode()+result.stdout+f'\nEXIT={result.returncode}\n'.encode());assert result.returncode==0,result.stdout.decode();print('ACTUAL_WK_XDG_COMPILE',src.name,hashlib.sha256(obj.read_bytes()).hexdigest())
PY
AR="$SDK/llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin/llvm-ar"
"$AR" crsD "$OUT/libxdgmime-namespaced.a" "$OUT"/objects/*.o
python3 - "$OUT/libxdgmime-namespaced.a" "$P/system/lib/libgio-2.0.a" <<'PY'
import subprocess,sys,re

def strong(p):
 return {m.group(2) for l in subprocess.check_output(['nm','-g','--defined-only',p],text=True).splitlines() if (m:=re.match(r'^\s*[0-9a-fA-F]+\s+([A-Z])\s+(\S+)$',l)) and m.group(1) not in ('W','V','U','C')}
a,b=map(strong,sys.argv[1:]);assert not a&b,a&b;assert '__wk_xdg_caches' in a and '__wk_xdg_binary_or_text_fallback' in a;assert '_caches' not in a and '_xdg_binary_or_text_fallback' not in a;assert '_caches' in b and '_xdg_binary_or_text_fallback' in b;print('ACTUAL_STRONG_SYMBOL_INTERSECTION',len(a),len(b),len(a&b))
PY
cp "$BASE/two-real-mime-consumers.c" "$OUT/"
read -r -a CF <<< "$(pkg-config --static --cflags gio-2.0)"; read -r -a LF <<< "$(pkg-config --static --libs gio-2.0)"
"$T/target-cc" --target=x86_64-unknown-dunit -std=gnu17 -O2 -Wall -Wextra -Werror -I"$OUT/src" "${CF[@]}" -c "$OUT/two-real-mime-consumers.c" -o "$OUT/two-real-mime-consumers.o"
"$T/target-cc" --target=x86_64-unknown-dunit -static "$OUT/two-real-mime-consumers.o" -Wl,--start-group "$OUT/libxdgmime-namespaced.a" "${LF[@]}" -Wl,--end-group "-Wl,-Map=$OUT/two-real-mime-consumers.map" -o "$OUT/two-real-mime-consumers"
# Final static link localizes hidden symbols; inspect all symbols, not nm -g.
nm "$OUT/two-real-mime-consumers" | grep -E '(_gio_xdg_get_mime_type_for_data|_wk_xdg_get_mime_type_for_data|__wk_xdg_caches|__wk_xdg_binary_or_text_fallback|_caches|_xdg_binary_or_text_fallback)$' > "$OUT/actual-linked-separate-symbols.log"
for sym in _gio_xdg_get_mime_type_for_data _wk_xdg_get_mime_type_for_data __wk_xdg_caches __wk_xdg_binary_or_text_fallback _caches _xdg_binary_or_text_fallback; do grep -q " $sym\$" "$OUT/actual-linked-separate-symbols.log"; done
sha256sum "$OUT/libxdgmime-namespaced.a" "$OUT/two-real-mime-consumers"
echo 'Actual two-consumer native link completed; run the official DunitOS ELF checker on output. No guest execution.'
