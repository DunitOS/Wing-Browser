#!/usr/bin/env bash
# Real static link attempt for local, detached HTMLDocument fixture only.
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath -m "$2"); WC="$R/webcore-dom-witness-work"; I="$R/webcore-idl-bindings-work"; P="$R/webcore-real-platform-work"; W="$R/webkit-native-work"; B="$P/wtf-glib-build"; L="$W/webkit-deps/system/lib"; F="$R/gtk-lane-work/deps/system/lib"; X="$R/webkit-xslt-work/pb-stage1/system/lib"
source "$R/env.sh"
mkdir -p "$D"
grep -q '^#define USE_GLIB 1$' "$B/cmakeconfig.h"
grep -q '^#define USE_GLIB_EVENT_LOOP 1$' "$B/cmakeconfig.h"
test -f "$P/jsc-glib/jsc-glib-native"
# All WebCore objects below use the coherent GLib/AT-SPI DOM profile.
# The separate WPE graphics macro probe and older generic objects are excluded.
objects=("$WC/dom-witness.o" "$I/probe-glib-xslt/Document.o" "$I/probe-glib/Node.o" "$I/probe-glib/Element.o" "$I/probe-glib/ContainerNode.o" "$I/probe-glib/HTMLDocument.o" "$WC/support/"*.o "$WC/support-public/"*.o "$R/webcore-names-coherent-work/objects/"*.o "$R/webcore-html-coherent-work/replay/objects/"*.o "$R/webcore-tokenizer-coherent-work/replay/objects/"*.o "$R/webcore-pal-coherent-work/replay/objects/"*.o "$P/css-coherent/"*.o "$P/bindings-compile/"*.o "$P/bindings-compile/replay/"*.o "$P/fonts-coherent/objects/"*.o)
mapfile -d '' jit_objects < <(find "$B/Source/JavaScriptCore/CMakeFiles/JavaScriptCoreJIT.dir" -name '*.o' -print0 | sort -z)
[[ ${#jit_objects[@]} -eq 53 ]]
libs=("$W/skia-native-cpu/libSkiaCPU.a" "$F/libfontconfig.a" "$F/libfreetype.a" "$F/libharfbuzz.a" "$F/libjpeg.a" "$F/libpng.a" "$F/libexpat.a" "$X/libxslt.a" "$X/libexslt.a" "$L/libxml2.a" "$L/libsoup-3.0.a" "$B/lib/libJavaScriptCore.a" "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$L/libgio-2.0.a" "$L/libgobject-2.0.a" "$L/libffi-call.a" "$L/libgmodule-2.0.a" "$L/libglib-2.0.a" "$L/libpcre2-8.a" "$L/libz.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" "$R/sysroot-strict-sdk/lib/libdl.a")
for f in "${objects[@]}" "${jit_objects[@]}" "${libs[@]}"; do test -f "$f"; done
sha256sum "${objects[@]}" "${jit_objects[@]}" "${libs[@]}" > "$D/inputs.sha256"
"$W/target-cxx" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-debug -Wl,--error-limit=0 -o "$D/dom-native" "${objects[@]}" "${jit_objects[@]}" -Wl,--start-group "${libs[@]}" -Wl,--end-group > "$D/link.log" 2>&1
