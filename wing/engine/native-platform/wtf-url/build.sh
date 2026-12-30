#!/bin/bash
set -euo pipefail
: "${WTF_BUILD:?qualified JSCOnly CMake build directory}"
: "${TARGET_CXX:?strict Dunit compiler/linker}"
: "${ICU_PREFIX:?native ICU prefix}"
: "${REDUCED_ICU:?native reduced ICU test archive}"
: "${ATOMIC_ARCHIVE:?native libatomic}"
: "${DL_ARCHIVE:?native libdl archive}"
: "${OUT_DIR:?build output}"
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT_DIR"
# Use the actual upstream URL translation-unit profile, not a reimplementation.
flags_file="$OUT_DIR/url-flags.txt"
python3 - "$WTF_BUILD/build.ninja" "$flags_file" <<'PY'
from pathlib import Path
import sys
ninja,output=map(Path,sys.argv[1:])
entry=ninja.read_text().split('build Source/WTF/wtf/CMakeFiles/WTF.dir/URL.cpp.o:',1)[1].split('\n\n',1)[0].splitlines()
flags=[line.split(' = ',1)[1] for line in entry if any(line.startswith('  '+key+' =') for key in ('DEFINES','FLAGS','INCLUDES'))]
assert len(flags)==3
output.write_text(' '.join(flags)+'\n')
PY
read -ra flags < "$flags_file"
"$TARGET_CXX" "${flags[@]}" -c "$here/url-witness.cpp" -o "$OUT_DIR/witness.o"
"$TARGET_CXX" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-all "$OUT_DIR/witness.o" \
  -Wl,--start-group "$WTF_BUILD/lib/libWTF.a" "$WTF_BUILD/lib/libbmalloc.a" \
  "$ICU_PREFIX/lib/libicui18n.a" "$ICU_PREFIX/lib/libicuuc.a" "$REDUCED_ICU" "$ATOMIC_ARCHIVE" \
  -Wl,--end-group "$DL_ARCHIVE" -o "$OUT_DIR/wtf-url-witness"
