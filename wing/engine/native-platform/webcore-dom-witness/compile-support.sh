#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR WITNESS_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath "$2")
P="$R/webcore-idl-bindings-work"; W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
G="$R/webcore-dom-integration-work/generated"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$R\/webcore-real-platform-work\/wtf-glib-build\/JavaScriptCore\/PrivateHeaders}")
# Known actual definitions of unresolved DOM references.
sources=("$WC/page/ProcessWarming.cpp" "$G/Settings.cpp" "$WC/page/SettingsBase.cpp"
 "$WC/dom/TreeScope.cpp" "$WC/dom/ScriptExecutionContext.cpp"
 "$WC/page/FrameDestructionObserver.cpp" "$WC/style/StyleDocumentScope.cpp" "$G/DocumentSyncData.cpp")
mkdir -p "$D/support"
failed=0; pids=()
for src in "${sources[@]}"; do
 n=$(basename "$src" .cpp)
 test -f "$src"
 "$W/target-cxx" -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$P/headers-glib-xslt" -I"$P/exact-generated" -I"$P/builtins" -I"$W/webkit-deps/system/include/libxml2" -I"$R/webkit-xslt-work/stage/system/include" "${flags[@]}" -c "$src" -o "$D/support/$n.o" >"$D/support/$n.log" 2>&1 &
 pids+=("$!")
 if (("${#pids[@]}" >= 2)); then for pid in "${pids[@]}"; do wait "$pid" || failed=1; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
