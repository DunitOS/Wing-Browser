#!/bin/bash
# Prepare ONLY the fixed public CA candidate in the existing sealed namespace.
# No production service activation or stock/global trust change.
set -euo pipefail
: "${DUNIT_WING_CA_SOURCE:?provide exact official curl CA extract PEM, Dec 3 2026}"
: "${OUT_DIR:?fresh isolated output directory}"
out=$(realpath -m "$OUT_DIR"); test ! -e "$out"
printf 'e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12  %s\n' "$DUNIT_WING_CA_SOURCE" | sha256sum -c -
test "$(wc -c < "$DUNIT_WING_CA_SOURCE")" = 189475
test "$(grep -c '^-----BEGIN CERTIFICATE-----$' "$DUNIT_WING_CA_SOURCE")" = 113
# Host parse checks the supplied PEM artifact only, not public trust runtime.
openssl crl2pkcs7 -nocrl -certfile "$DUNIT_WING_CA_SOURCE" -out /dev/null
mkdir -p "$out/overlay/system/boot-services/wing-trust"
cp "$DUNIT_WING_CA_SOURCE" "$out/overlay/system/boot-services/wing-trust/ca.pem"
test ! -e "$out/overlay/system/boot-services/wing-trust/no-dynamic-modules"
echo "Prepared pinned public CA candidate only (not native public HTTPS proof)"
