#!/usr/bin/env bash
# Genuine native coherent GLib JSC/AT-SPI PAL codec/registry compilation only.
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 RESUME_DIR IDL_WORK_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); I=$(realpath "$2"); D=$(realpath -m "$3")
W="$R/webkit-native-work"
WC="$W/wpewebkit-2.54.5/Source/WebCore"; PAL="$WC/PAL/pal"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$R\/webcore-real-platform-work\/wtf-glib-build\/JavaScriptCore\/PrivateHeaders}")
test -f "$I/exact-generated/JSNode.h"
test -f "$I/builtins/WebCoreJSBuiltins.h"
test -f "$R/webkit-xslt-work/pb-stage1/system/include/libxslt/transform.h"
test -f "$W/webkit-deps/system/include/libxml2/libxml/tree.h"
test -f "$W/staged/system/include/unicode/ucnv.h"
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
sources=(ThreadGlobalData.cpp text/TextCodec.cpp text/TextCodecICU.cpp text/TextCodecUTF8.cpp text/TextEncoding.cpp text/TextEncodingRegistry.cpp text/TextCodecLatin1.cpp text/TextCodecUTF16.cpp text/TextCodecReplacement.cpp text/TextCodecSingleByte.cpp text/TextCodecCJK.cpp text/TextCodecUserDefined.cpp text/EncodingTables.cpp text/TextEncodingDetectorICU.cpp)
pids=(); names=(); failed=0
for src in "${sources[@]}"; do
 n=PAL$(basename "$src" .cpp)
 "$W/target-cxx" -I"$WC/PAL" -I"$PAL" -I"$PAL/text" -DBUILDING_PAL=1 -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$D/headers" -I"$I/exact-generated" -I"$I/builtins" -I"$W/webkit-deps/system/include/libxml2" -I"$R/webkit-xslt-work/pb-stage1/system/include" "${flags[@]}" -c "$PAL/$src" -o "$D/objects/$n.o" >"$D/objects/$n.log" 2>&1 &
 pids+=("$!"); names+=("$n")
 if (( ${#pids[@]} >= 2 )); then for i in "${!pids[@]}"; do if wait "${pids[$i]}"; then echo "PASS ${names[$i]}"; else failed=1; echo "FAIL ${names[$i]}"; fi; done; pids=(); names=(); fi
done
for i in "${!pids[@]}"; do if wait "${pids[$i]}"; then echo "PASS ${names[$i]}"; else failed=1; echo "FAIL ${names[$i]}"; fi; done
exit "$failed"
