#!/usr/bin/env bash
# Genuine native coherent GLib JSC/AT-SPI WebCore HTML parser and element object compilation only.
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 RESUME_DIR IDL_WORK_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); I=$(realpath "$2"); D=$(realpath -m "$3")
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$R\/webcore-real-platform-work\/wtf-glib-build\/JavaScriptCore\/PrivateHeaders}")
test -f "$I/exact-generated/JSNode.h"
test -f "$I/builtins/WebCoreJSBuiltins.h"
test -f "$R/webkit-xslt-work/pb-stage1/system/include/libxslt/transform.h"
test -f "$W/webkit-deps/system/include/libxml2/libxml/tree.h"
mkdir -p "$D/headers/WebCore" "$D/objects"
for f in AccessibilityAtspi AccessibilityAtspiEnums AccessibilityObjectAtspi AccessibilityRootAtspi; do
 ln -sf "$WC/accessibility/atspi/$f.h" "$D/headers/WebCore/$f.h"
done
python3 - "$I" "$D" <<'PYLINK'
from pathlib import Path
import sys
i=Path(sys.argv[1]); d=Path(sys.argv[2])
for directory in (i/'exact-generated', i/'builtins'):
    for path in directory.glob('*.h'):
        link=d/'headers/WebCore'/path.name
        if link.is_symlink(): link.unlink()
        link.symlink_to(path)
PYLINK
sources=(html/parser/HTMLTreeBuilder.cpp html/parser/HTMLConstructionSite.cpp html/parser/HTMLDocumentParser.cpp html/parser/HTMLDocumentParserFastPath.cpp html/parser/HTMLElementStack.cpp html/parser/HTMLFormattingElementList.cpp html/parser/HTMLMetaCharsetParser.cpp html/HTMLHtmlElement.cpp html/HTMLBodyElement.cpp html/HTMLHeadElement.cpp)
pids=(); names=(); failed=0
for src in "${sources[@]}"; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$D/headers" -I"$I/exact-generated" -I"$I/builtins" -I"$W/webkit-deps/system/include/libxml2" -I"$R/webkit-xslt-work/pb-stage1/system/include" "${flags[@]}" -c "$WC/$src" -o "$D/objects/$n.o" >"$D/objects/$n.log" 2>&1 &
 pids+=("$!"); names+=("$n")
 if (( ${#pids[@]} >= 2 )); then for i in "${!pids[@]}"; do if wait "${pids[$i]}"; then echo "PASS ${names[$i]}"; else failed=1; echo "FAIL ${names[$i]}"; fi; done; pids=(); names=(); fi
done
for i in "${!pids[@]}"; do if wait "${pids[$i]}"; then echo "PASS ${names[$i]}"; else failed=1; echo "FAIL ${names[$i]}"; fi; done
exit "$failed"
