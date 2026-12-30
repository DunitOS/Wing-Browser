#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
WC="$R/webkit-native-work/wpewebkit-2.54.5/Source/WebCore"
GPERF="${GPERF:-$PWD/gperf-3.3/src/gperf}"
test -x "$GPERF"
"$GPERF" --version | head -2
mkdir -p minimal-css
cd minimal-css
cp "$WC/css/CSSProperties.json" .
cat "$WC/css/CSSValueKeywords.in" "$WC/css/SVGCSSValueKeywords.in" > CSSValueKeywords.in
cp "$WC/css/CSSPseudoSelectors.json" .
# Explicit minimal host generation profile. Not a complete WPE configuration.
python3 "$WC/css/scripts/process-css-properties.py" --defines "" --gperf-executable "$GPERF"
python3 "$WC/css/scripts/process-css-values.py" --defines "" --gperf-executable "$GPERF"
python3 "$WC/css/scripts/process-css-pseudo-selectors.py" --defines "" --gperf-executable "$GPERF"
