#!/usr/bin/env bash
# Genuine generated WebCore binding implementation compile-only probe.
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 RESUME_DIR IDL_WORK_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); I=$(realpath "$2"); D=$(realpath "$3"); W="$R/webkit-native-work"; WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$R\/webcore-real-platform-work\/wtf-glib-build\/JavaScriptCore\/PrivateHeaders}")
test -f "$I/exact-generated/JSNode.cpp"
test -f "$I/builtins/WebCoreJSBuiltins.h"
mkdir -p "$D" "$D/generated-aux" "$D/headers/WebCore"
"$W/ruby-wrapper" "$WC/domjit/generate-abstract-heap.rb" "$WC/domjit/DOMJITAbstractHeapRepository.yaml" "$D/generated-aux/DOMJITAbstractHeapRepository.h"
for f in AccessibilityAtspi AccessibilityAtspiEnums AccessibilityObjectAtspi AccessibilityRootAtspi; do ln -sf "$WC/accessibility/atspi/$f.h" "$D/headers/WebCore/$f.h"; done
python3 - "$I" "$D" <<'PYLINK'
from pathlib import Path
import sys
p=Path(sys.argv[1]); d=Path(sys.argv[2])
for src in (p/'exact-generated',p/'builtins'):
    for f in src.glob('*.h'):
        l=d/'headers/WebCore'/f.name
        if l.is_symlink(): l.unlink()
        l.symlink_to(f)
PYLINK
pids=(); failed=0
for n in ${BINDING_UNITS:-JSNode JSElement JSDocument JSCustomElementRegistry JSDOMWindow}; do
 test -f "$I/exact-generated/$n.cpp"
 "$W/target-cxx" -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$D/headers" -I"$D/generated-aux" -I"$I/exact-generated" -I"$I/builtins" -I"$W/webkit-deps/system/include/libxml2" -I"$R/webkit-xslt-work/pb-stage1/system/include" "${flags[@]}" -I"$R/webcore-real-platform-work/wtf-glib-build/JavaScriptCore/Headers" -c "$I/exact-generated/$n.cpp" -o "$D/$n.o" > "$D/$n.log" 2>&1 &
 pids+=("$!")
 if (( ${#pids[@]} >= 2 )); then for pid in "${pids[@]}"; do wait "$pid" || failed=1; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
