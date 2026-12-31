#!/bin/sh
# Optional host SDK packaging of original full ICU data into bounded guest assets.
# Runtime full-data loading remains unqualified; never silently use test profiles.
set -eu
[ "$#" -eq 2 ] || { echo "usage: $0 exact-icudt79l.dat output-directory" >&2; exit 2; }
data=$(realpath "$1"); out=$(realpath -m "$2")
printf '%s  %s\n' 208a8392975e81a351fd9e3759f7a2c7a5659c97ef258c7a7435e2d9c31a61ce "$data" | sha256sum -c -
mkdir -p "$out"
split -b 12M -d -a 3 "$data" "$out/icu-data-"
(cd "$out"; sha256sum -c - <<'HASHES'
db7adb318ce23b4d0e19d73a485540e7ed0a762eab615b0055face640c2d9d36  icu-data-000
0efd9b44998362e0b40dd4321f918b4e082c352d62988a7e5c69ca22e67c22a4  icu-data-001
125e2923279bb47c30f43c221c1cd4ff2a8edde2aad65e394a0f314797b839cf  icu-data-002
HASHES
)
cat "$out"/icu-data-000 "$out"/icu-data-001 "$out"/icu-data-002 | sha256sum | grep -q '^208a8392975e81a351fd9e3759f7a2c7a5659c97ef258c7a7435e2d9c31a61ce '
