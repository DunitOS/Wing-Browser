#!/usr/bin/env bash
# Compile-only parser tree modules; document core is not linked by this probe.
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK WITNESS_OUTPUT" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath "$2"); R=$(dirname "$W")
WC="$W/wpewebkit-2.54.5/Source/WebCore"
source "$R/env.sh"
source "$D/webcore-probe-flags.sh"
test -f "$D/generated/CSSPropertyNames.h"
mkdir -p "$D/tree-compile-only"
pids=()
for n in HTMLTreeBuilder HTMLConstructionSite HTMLDocumentParser HTMLDocumentParserFastPath HTMLElementStack HTMLFormattingElementList HTMLMetaCharsetParser; do
 "$W/target-cxx" "${flags[@]}" -c "$WC/html/parser/$n.cpp" -o "$D/tree-compile-only/$n.o" &
 pids+=("$!")
 if (( ${#pids[@]} >= 3 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
