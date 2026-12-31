#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath "$2")
P="$R/webcore-idl-bindings-work"; W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$R\/webcore-real-platform-work\/wtf-glib-build\/JavaScriptCore\/PrivateHeaders}")
# Exact established coherent DOM profile; only new byte-identical actual
# generated names include root and same-build JSC public root are added.
sources=()
for n in HTMLNames MathMLNames SVGNames XMLNames XMLNSNames XLinkNames EventNames TagName Namespace NodeName WebKitFontFamilyNames; do
 sources+=("$D/generated/$n.cpp")
done
for src in dom/QualifiedName.cpp dom/QualifiedNameCache.cpp platform/CommonAtomStrings.cpp platform/ThreadGlobalData.cpp; do
 sources+=("$WC/$src")
done
mkdir -p "$D/objects"
pids=(); failed=0
for src in "${sources[@]}"; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$D/headers" -I"$D/generated" -I"$P/headers-glib-xslt" -I"$P/exact-generated" -I"$P/builtins" -I"$W/webkit-deps/system/include/libxml2" -I"$R/webkit-xslt-work/stage/system/include" "${flags[@]}" -I"$R/webcore-real-platform-work/wtf-glib-build/JavaScriptCore/Headers" -c "$src" -o "$D/objects/$n.o" >"$D/objects/$n.log" 2>&1 &
 pids+=("$!")
 if (("${#pids[@]}" >= 2)); then for pid in "${pids[@]}"; do wait "$pid" || failed=1; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
