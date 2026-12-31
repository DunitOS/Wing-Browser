#!/usr/bin/env bash
# Position-independent native SQLite archive for full WPE SHARED build preparation.
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath -m "$2"); W="$R/webkit-native-work"
source "$R/env.sh"
mkdir -p "$D/source" "$D/stage/system/lib" "$D/stage/system/include"
if [ ! -f "$D/sqlite-autoconf-3550000.tar.gz" ]; then curl --proto '=https' -fL 'https://sqlite.org/2026/sqlite-autoconf-3550000.tar.gz' -o "$D/sqlite-autoconf-3550000.tar.gz"; fi
printf '1d9c4569215c99f8e8e1c4a8aa405a89105de45bb1ce010a6bfba9dfa74049e8  %s\n' "$D/sqlite-autoconf-3550000.tar.gz" | sha256sum -c -
python3 - "$D" <<'PY'
import sys,hashlib,tarfile
from pathlib import Path
D=Path(sys.argv[1]); f=D/'sqlite-autoconf-3550000.tar.gz'; root='sqlite-autoconf-3550000'
assert hashlib.sha3_256(f.read_bytes()).hexdigest()=='21ba795069fe2197759d1622c281c299e1953c6640c327bc5604e2b0a8367a27'
with tarfile.open(f) as a:
 for m in a.getmembers(): assert (m.name==root or m.name.startswith(root+'/')) and (m.isfile() or m.isdir())
 a.extractall(D/'source',filter='data')
assert hashlib.sha3_256((D/'source'/root/'sqlite3.c').read_bytes()).hexdigest()=='0ec0baba5c3f7d2a1b50193495f90d4336bf218d7d10ee29af0c7dedf16d3156'
PY
S="$D/source/sqlite-autoconf-3550000"
# Same native recipe options, apart from actual -fPIC for shared linking.
flags=(-O2 -D_FILE_OFFSET_BITS=64 -ffunction-sections -fdata-sections -DSQLITE_THREADSAFE=1 -DSQLITE_OMIT_LOAD_EXTENSION -DSQLITE_OMIT_WAL -DSQLITE_MAX_MMAP_SIZE=0 -DSQLITE_ENABLE_API_ARMOR -DHAVE_READLINE=0 -DHAVE_EDITLINE=0 -DHAVE_LINENOISE=0 -DSQLITE_NOHAVE_SYSTEM=1)
"$W/target-cc" "${flags[@]}" -fPIC -ffile-prefix-map="$S"=/usr/src/sqlite-autoconf-3550000 -c "$S/sqlite3.c" -o "$D/sqlite3.o"
"$DUNIT_LLVM_BIN/llvm-ar" rcsD "$D/stage/system/lib/libsqlite3.a" "$D/sqlite3.o"
install -m 644 "$S/sqlite3.h" "$S/sqlite3ext.h" "$D/stage/system/include/"
file "$D/sqlite3.o"
sha256sum "$D/stage/system/lib/libsqlite3.a"
