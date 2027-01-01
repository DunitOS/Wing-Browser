#!/usr/bin/env bash
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd)
: "${DUNIT_JSC_BUILD:?}" "${DUNIT_NATIVE_PREFIX:?}" "${DUNIT_TARGET_CC:?}" "${DUNIT_TARGET_CXX:?}"
B=$(realpath "$DUNIT_JSC_BUILD"); P=$(realpath "$DUNIT_NATIVE_PREFIX"); export DUNIT_WPE_BUILD_ROOT="$B"
mkdir -p "$B/witness"; cd "$B"
closure=$(python3 - "$B" "$P" <<'PY'
import sys,pathlib,shlex
b,p=map(pathlib.Path,sys.argv[1:]);s=(b/'build.ninja').read_text().splitlines();i=next(i for i,l in enumerate(s) if l.startswith('build bin/jsc:'))+1
while s[i].startswith('  '):
 if s[i].startswith('  LINK_LIBRARIES ='):
  a=shlex.split(s[i].partition('=')[2]);break
 i+=1
else:raise SystemExit('actual closure missing')
o=[x for x in a if x.endswith('.o')];assert len(o)==53 and len(set(o))==53
rest=[x for x in a if not x.endswith('.o')];assert rest==['-ldl','lib/libJavaScriptCore.a','lib/libWTF.a',str(p/'system/lib/libicudata.a'),str(p/'system/lib/libicui18n.a'),str(p/'system/lib/libicuuc.a'),'lib/libbmalloc.a','-ldl','-latomic'],rest
assert all((b/x).is_file() for x in a if not x.startswith('-')),'complete real JSCOnly archive and JavaScriptCoreJIT object targets first'
assert all(not any(c.isspace() for c in x) for x in a)
print(' '.join(a))
PY
)
read -r -a args <<< "$closure"
"$DUNIT_TARGET_CC" -std=gnu17 -O2 -Wall -Wextra -I"$B/JavaScriptCore/Headers" -c "$R/witness.c" -o "$B/witness/witness.o"
"$DUNIT_TARGET_CXX" -static -Wl,--gc-sections -Wl,-Map="$B/witness/jsc-ipint-witness.map" -o "$B/witness/jsc-ipint-witness" "$B/witness/witness.o" "${args[@]}"
