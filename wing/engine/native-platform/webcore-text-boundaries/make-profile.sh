#!/usr/bin/env bash
# Real upstream ICU data: retain existing locale subset plus all break rules.
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK OUTPUT_DIR" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath -m "$2"); here=$(cd "$(dirname "$0")"&&pwd)
mkdir -p "$D/full" "$D/profile"
cat "$W/full-data/icu-data-000" "$W/full-data/icu-data-001" "$W/full-data/icu-data-002" > "$D/full/icudt79l.dat"
printf '%s  %s\n' 208a8392975e81a351fd9e3759f7a2c7a5659c97ef258c7a7435e2d9c31a61ce "$D/full/icudt79l.dat" | sha256sum -c -
printf '%s  %s\n' c2788bf8e8d07fb1869367bb92e79b11e22143f5499f935e7b90ff661e35b5c3 "$W/witness-i18n/icudt79l.dat" | sha256sum -c -
"$W/icupkg-host-wrapper" -l "$D/full/icudt79l.dat" > "$D/full-files.txt"
"$W/icupkg-host-wrapper" -l "$W/witness-i18n/icudt79l.dat" > "$D/base-files.txt"
{ cat "$D/base-files.txt"; grep '^brkitr/' "$D/full-files.txt"; } | LC_ALL=C sort -u > "$D/keep.txt"
LC_ALL=C sort -u "$D/full-files.txt" > "$D/full-sorted.txt"
LC_ALL=C comm -23 "$D/full-sorted.txt" "$D/keep.txt" > "$D/remove.txt"
"$W/icupkg-host-wrapper" -r "$D/remove.txt" "$D/full/icudt79l.dat" "$D/profile/icudt79l.dat"
"$W/icupkg-host-wrapper" -l "$D/profile/icudt79l.dat" | LC_ALL=C sort -u > "$D/result-items.txt"
diff "$D/keep.txt" "$D/result-items.txt"
diff "$here/profile-items.txt" "$D/result-items.txt"
printf '%s  %s\n' 6295f67d9855a87606f4070c7af454aed8c1271f86637e310cb8b6dc58c35fab "$D/profile/icudt79l.dat" | sha256sum -c -
(cd "$D/profile"; "$W/target-cc" -c "$here/icu-data.S" -o icu-data.o)
