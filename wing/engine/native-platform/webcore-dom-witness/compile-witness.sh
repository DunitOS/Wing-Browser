#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR WITNESS_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath "$2")
P="$R/webcore-idl-bindings-work"; W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$R\/webcore-real-platform-work\/wtf-glib-build\/JavaScriptCore\/PrivateHeaders}")
# Exact profile of Document.cpp native compile witness. No library linkage.
"$W/target-cxx" -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$P/headers-glib-xslt" -I"$P/exact-generated" -I"$P/builtins" -I"$W/webkit-deps/system/include/libxml2" -I"$R/webkit-xslt-work/stage/system/include" "${flags[@]}" -c "$D/dom-witness.cpp" -o "$D/dom-witness.o"
