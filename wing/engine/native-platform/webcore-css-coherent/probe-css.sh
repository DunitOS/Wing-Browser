#!/usr/bin/env bash
# Genuine CSS parser and selector compilation; not a linked page renderer.
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 RESUME_DIR IDL_WORK_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); I=$(realpath "$2"); D=$(realpath "$3"); W="$R/webkit-native-work"; WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$R/webcore-real-platform-work/replay/webcore-probe-flags.sh"
JSC="$R/webcore-real-platform-work/wtf-glib-build/JavaScriptCore/PrivateHeaders"
flags=("${flags[@]/$W\/configure-jsc-native\/JavaScriptCore\/PrivateHeaders/$JSC}")
test -f "$I/generated/JSNode.h"
test -f "$JSC/JavaScriptCore/JSObject.h"
mkdir -p "$D" "$I/headers/WebCore"
for f in AccessibilityAtspi AccessibilityAtspiEnums AccessibilityObjectAtspi AccessibilityRootAtspi; do
 ln -sf "$WC/accessibility/atspi/$f.h" "$I/headers/WebCore/$f.h"
done
for f in "$I"/generated/*.h; do ln -sf "$f" "$I/headers/WebCore/$(basename "$f")"; done
sources=(css/parser/CSSParser.cpp css/parser/CSSParserContext.cpp css/parser/CSSSelectorParser.cpp css/parser/CSSPropertyParser.cpp css/parser/CSSParserFastPaths.cpp css/parser/CSSParserToken.cpp css/parser/CSSParserTokenRange.cpp css/parser/CSSTokenizer.cpp css/parser/CSSAtRuleID.cpp css/parser/CSSCustomPropertySyntax.cpp css/CSSSelector.cpp css/CSSSelectorList.cpp css/parser/MutableCSSSelector.cpp css/StyleSheetContents.cpp)
pids=(); failed=0
for src in "${sources[@]}"; do
 n=$(basename "$src" .cpp)
 "$W/target-cxx" -DUSE_ATSPI=1 -I"$WC/accessibility/atspi" -I"$I/headers" -I"$I/generated" "${flags[@]}" -c "$WC/$src" -o "$D/$n.o" >"$D/$n.log" 2>&1 &
 pids+=("$!")
 if (( ${#pids[@]} >= 2 )); then for pid in "${pids[@]}"; do wait "$pid" || failed=1; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
exit "$failed"
