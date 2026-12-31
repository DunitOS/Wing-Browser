#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR IDL_WORK_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath "$2")
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
mkdir -p "$D/headers/WebCore" "$D/probe"
for f in AccessibilityAtspi AccessibilityAtspiEnums AccessibilityObjectAtspi AccessibilityRootAtspi; do
 ln -sf "$WC/accessibility/atspi/$f.h" "$D/headers/WebCore/$f.h"
done
for f in "$D"/generated/*.h; do ln -sf "$f" "$D/headers/WebCore/$(basename "$f")"; done
pids=(); failed=0
for src in dom/Document.cpp dom/Node.cpp dom/Element.cpp dom/ContainerNode.cpp html/HTMLDocument.cpp; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$D/headers" -I"$D/generated" "${flags[@]}" -c "$WC/$src" -o "$D/probe/$n.o" >"$D/probe/$n.log" 2>&1 &
 pids+=("$!")
 if (( ${#pids[@]} >= 2 )); then for pid in "${pids[@]}"; do wait "$pid" || failed=1; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
