#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR IDL_WORK_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath "$2")
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$R\/webcore-real-platform-work\/wtf-glib-build\/JavaScriptCore\/PrivateHeaders}")
mkdir -p "$D/headers-glib-xslt/WebCore" "$D/probe-glib-xslt"
for f in AccessibilityAtspi AccessibilityAtspiEnums AccessibilityObjectAtspi AccessibilityRootAtspi; do
 ln -sf "$WC/accessibility/atspi/$f.h" "$D/headers-glib-xslt/WebCore/$f.h"
done
python3 - "$D" <<'PYLINK'
from pathlib import Path
import sys
d=Path(sys.argv[1])
for directory in (d/'exact-generated', d/'builtins'):
    for path in directory.glob('*.h'):
        link=d/'headers-glib-xslt/WebCore'/path.name
        if link.is_symlink(): link.unlink()
        link.symlink_to(path)
PYLINK
pids=(); failed=0
for src in dom/Document.cpp; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$D/headers-glib-xslt" -I"$D/exact-generated" -I"$D/builtins" -I"$W/webkit-deps/system/include/libxml2" -I"$R/webkit-xslt-work/stage/system/include" "${flags[@]}" -c "$WC/$src" -o "$D/probe-glib-xslt/$n.o" >"$D/probe-glib-xslt/$n.log" 2>&1 &
 pids+=("$!")
 if (( ${#pids[@]} >= 2 )); then for pid in "${pids[@]}"; do wait "$pid" || failed=1; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
