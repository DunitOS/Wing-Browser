#!/bin/bash
# New local test pair only. Private keys never leave this temporary directory.
# Regeneration changes source/hashes and requires a fresh actual test receipt.
set -euo pipefail
: "${OUT_DIR:?fresh output directory for public test PEMs only}"
here=$(cd -- "$(dirname -- "$0")" && pwd)
out=$(realpath -m "$OUT_DIR"); test ! -e "$out"; mkdir -p "$out"
work=$(mktemp -d); trap 'rm -rf -- "$work"' EXIT
openssl req -new -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
  -keyout "$work/decoy-ca.key" -out "$out/decoy-ca.pem" \
  -subj '/CN=Dunit isolated mutable decoy root' -days 90 -sha256 \
  -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign'
openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
  -keyout "$work/decoy-leaf.key" -out "$work/decoy-leaf.csr" \
  -subj '/CN=decoy.du.net.test' -sha256
openssl x509 -req -in "$work/decoy-leaf.csr" -CA "$out/decoy-ca.pem" \
  -CAkey "$work/decoy-ca.key" -CAserial "$work/serial" -CAcreateserial \
  -days 30 -sha256 -extfile "$here/decoy-extensions.cnf" -out "$out/decoy-leaf.pem"
openssl verify -CAfile "$out/decoy-ca.pem" -purpose sslserver -verify_hostname decoy.du.net.test "$out/decoy-leaf.pem"
