#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath -m "$2"); WC="$R/webkit-native-work/wpewebkit-2.54.5/Source/WebCore"
G="$R/webcore-dom-integration-work/generated"
mkdir -p "$D/generated" "$D/headers/WebCore"
# Existing verified official DOM names recipe (upstream make_names.pl).
bash "$R/webcore-dom-integration-work/generate-dom.sh" "$WC" "$D/generated"
export LC_ALL=C PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0
(cd "$D/generated"; python3 "$WC/dom/make-event-names.py" --event-names "$WC/dom/EventNames.json")
perl "$WC/dom/make_names.pl" --outputDir "$D/generated" --fonts "$WC/css/WebKitFontFamilyNames.in"
for n in Namespace NodeName TagName HTMLNames MathMLNames SVGNames XMLNames XMLNSNames XLinkNames EventNames WebKitFontFamilyNames; do
 for ext in cpp h; do cmp "$G/$n.$ext" "$D/generated/$n.$ext"; done
 ln -sf "$D/generated/$n.h" "$D/headers/WebCore/$n.h"
done
printf '22 official names sources and headers reproduced exactly\n'
