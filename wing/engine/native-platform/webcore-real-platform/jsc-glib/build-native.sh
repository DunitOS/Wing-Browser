#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK GLIB_JSC_BUILD OUTPUT_DIR" >&2; exit 2; fi
W=$(realpath "$1"); B=$(realpath "$2"); D=$(realpath -m "$3"); R=$(dirname "$W")
H="$W/webkit-deps/system"; L="$H/lib"; S="$W/wpewebkit-2.54.5/Source"; here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
mkdir -p "$D"
grep -q '^#define USE_GLIB 1$' "$B/cmakeconfig.h"
grep -q '^#define USE_GLIB_EVENT_LOOP 1$' "$B/cmakeconfig.h"
ninja -C "$B" -j2 JavaScriptCore JavaScriptCoreJIT
flags=(-std=c++23 -O2 -DNDEBUG -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1)
includes=(-I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$S/WTF" -I"$S/WTF/wtf" -I"$B/JavaScriptCore/PrivateHeaders" -I"$B/JavaScriptCore/Headers" -I"$H/include/glib-2.0" -I"$H/lib/glib-2.0/include" -I"$W/staged/system/include")
"$W/target-cxx" "${flags[@]}" "${includes[@]}" -c "$here/jsc-glib-witness.cpp" -o "$D/jsc-glib-witness.o"
mapfile -d '' jit_objects < <(find "$B/Source/JavaScriptCore/CMakeFiles/JavaScriptCoreJIT.dir" -name '*.o' -print0 | sort -z)
[[ ${#jit_objects[@]} -eq 53 ]]
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$D/jsc-glib-native" "$D/jsc-glib-witness.o" "${jit_objects[@]}" -Wl,--start-group "$B/lib/libJavaScriptCore.a" "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$L/libgio-2.0.a" "$L/libgobject-2.0.a" "$L/libffi-call.a" "$L/libgmodule-2.0.a" "$L/libglib-2.0.a" "$L/libpcre2-8.a" "$L/libz.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" "$R/sysroot-strict-sdk/lib/libdl.a" -Wl,--end-group
file "$D/jsc-glib-native"
sha256sum "$D/jsc-glib-native"
