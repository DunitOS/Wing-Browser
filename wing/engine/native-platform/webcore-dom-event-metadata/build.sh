#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 3 ]; then echo "Usage: $0 WEBKIT_NATIVE_WORK OUTPUT_DIR DOM_GENERATOR" >&2; exit 2; fi
W=$(realpath "$1"); D=$(realpath -m "$2"); DOM_GENERATOR=$(realpath "$3"); R=$(dirname "$W"); WC="$W/wpewebkit-2.54.5/Source/WebCore"; B="$W/configure-jsc-native"; here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
mkdir -p "$D/generated"
bash "$DOM_GENERATOR" "$WC" "$D/generated"
(cd "$D/generated"; python3 "$WC/dom/make-event-names.py" --event-names "$WC/dom/EventNames.json")
python3 "$here/stage-headers.py" "$WC" "$D"
for f in "$D/generated/"*.h; do ln -sf "$f" "$D/headers/WebCore/$(basename "$f")"; done
mapfile -t dirs < <(python3 - "$WC" <<'PY'
import pathlib,re,sys
wc=pathlib.Path(sys.argv[1]); text=(wc/'CMakeLists.txt').read_text(); block=re.search(r'^set\(WebCore_PRIVATE_INCLUDE_DIRECTORIES\s+(.*?)\)',text,re.M|re.S).group(1)
for tok in re.findall(r'"\$\{WEBCORE_DIR\}([^"]*)"',block):
    p=wc/tok.lstrip('/')
    if p.is_dir(): print(str(p))
PY
)
flags=(-std=c++23 -O2 -DNDEBUG -D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -DHAVE_CONFIG_H=1 -DBUILDING_WITH_CMAKE=1 -DBUILDING_WEBCORE=1 -I"$B" -I"$B/WTF/Headers" -I"$B/bmalloc/Headers" -I"$B/JavaScriptCore/PrivateHeaders" -I"$WC" -I"$WC/platform" -I"$D/headers" -I"$D/headers/WebCore" -I"$D/generated" -I"$WC/PAL" -I"$W/staged/system/include")
for dir in "${dirs[@]}"; do flags+=(-I"$dir"); done
pids=()
for f in "$D/generated/EventNames.cpp" "$WC/dom/NameValidation.cpp" "$WC/dom/QualifiedName.cpp" "$WC/dom/QualifiedNameCache.cpp" "$WC/platform/CommonAtomStrings.cpp"; do
 n=$(basename "$f" .cpp); "$W/target-cxx" "${flags[@]}" -c "$f" -o "$D/$n.o" &
 pids+=("$!")
 if (( ${#pids[@]} >= 3 )); then for pid in "${pids[@]}"; do wait "$pid"; done; pids=(); fi
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$W/target-cxx" "${flags[@]}" -c "$here/witness.cpp" -o "$D/witness.o"
"$W/target-cxx" -Wl,--gc-sections -Wl,--strip-debug -o "$D/dom-event-native" "$D"/{EventNames,NameValidation,witness}.o -Wl,--start-group "$B/lib/libWTF.a" "$B/lib/libbmalloc.a" "$W/staged/system/lib/libicui18n.a" "$W/staged/system/lib/libicuuc.a" "$W/witness-i18n/libicudata.a" "$W/atomic/libatomic.a" -Wl,--end-group "$R/sysroot-strict-sdk/lib/libdl.a"
