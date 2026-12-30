#!/usr/bin/env bash
set -euo pipefail
wc=$(realpath "$1"); out=$(realpath -m "$2"); mkdir -p "$out"
export LC_ALL=C
export PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0
perl "$wc/dom/make_names.pl" --outputDir "$out" --attrs "$wc/html/HTMLAttributeNames.in" --elements "$wc/html/HTMLTagNames.in" --factory --wrapperFactory
perl "$wc/dom/make_names.pl" --outputDir "$out" --attrs "$wc/mathml/mathattrs.in" --elements "$wc/mathml/mathtags.in" --factory --wrapperFactory
perl "$wc/dom/make_names.pl" --outputDir "$out" --attrs "$wc/svg/svgattrs.in" --elements "$wc/svg/svgtags.in" --factory --wrapperFactory
for f in svg/xlinkattrs.in xml/xmlnsattrs.in xml/xmlattrs.in; do
    perl "$wc/dom/make_names.pl" --outputDir "$out" --attrs "$wc/$f"
done
args=(--elements "$wc/html/HTMLTagNames.in" --elements "$wc/svg/svgtags.in" --elements "$wc/mathml/mathtags.in" --attrs "$wc/html/HTMLAttributeNames.in" --attrs "$wc/mathml/mathattrs.in" --attrs "$wc/svg/svgattrs.in" --attrs "$wc/svg/xlinkattrs.in" --attrs "$wc/xml/xmlattrs.in" --attrs "$wc/xml/xmlnsattrs.in")
for enum in TagName NodeName Namespace; do
    perl "$wc/dom/make_names.pl" --outputDir "$out" --enum "$enum" "${args[@]}"
done
(cd "$out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
