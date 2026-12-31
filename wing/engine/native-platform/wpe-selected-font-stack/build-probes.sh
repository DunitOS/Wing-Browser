#!/usr/bin/env bash
# Real existing native Dunit WPE SDK only. Builds separate witnesses and
# developer overlay inputs; never installs or activates selected WebKit roles.
set -euo pipefail
[[ $# == 4 ]] || { echo "Usage: $0 SDK_ROOT SELECTED_NATIVE_PREFIX DUNIT_OS_ROOT FRESH_OUT_UNDER_SDK" >&2; exit 2; }
BASE=$(cd "$(dirname "$0")" && pwd -P)
SDK=$(realpath "$1"); P=$(realpath "$2"); OS=$(realpath "$3"); OUT=$(realpath -m "$4")
T="$SDK/full-wpe-assembly-work/shared-toolchain"
[[ "$P" == "$SDK/"* && "$OUT" == "$SDK/"* && ! -e "$OUT" && -x "$T/target-cc" && -x "$T/target-cxx" ]] || { echo 'Refuse unstaged toolchain/prefix or existing/outside output' >&2; exit 2; }
(cd "$P/system/lib" && sha256sum -c - <<'PINS'
038eaca53db91bd2bea5e33ef178d06f9050e5b781a0b888e3299dde5f6ba912  libfontconfig.a
0c0f5220777675b1f704fc81c34d3d856105a4b4cb7f77cb154ffac611e6c7af  libfreetype.a
ae5e69125a7796e623e785209c683ae8a994853d12df7bed8b3ebfc81a3006bd  libexpat.a
16eb40b0363fbf80da187a3a8b937e664e88a0ec345ec73c38612c8689828209  libz.a
1781852ffdd8316e5cbb65e7d57aafc68432c6c9ed6ae3caa4c611d6e63a0425  libglib-2.0.a
9fdbf2ce666990233c3b1fdb479d7460901b8d4f54efc6dde433cf63a72f0fd9  libpcre2-8.a
PINS
)
(cd "$T" && printf '%s  %s\n' 841e8c90de05bedb7cc0bb41ecb669f7ad15be08a982266d1eb9749ed07354fa target-cc 841e8c90de05bedb7cc0bb41ecb669f7ad15be08a982266d1eb9749ed07354fa target-cxx | sha256sum -c -)
(cd "$OS" && sha256sum -c - <<'ASSETS'
f725daee537e2a08f5ae0b5e09cd788664d3a2f03b8fc8d40708b71577c6f266  abi/include/dunit/main-stack.h
6038a160b491e121c1f12c7bccb4a9c8730296e3adc1086a059404ed84b7451c  assets/fonts/DejaVuSans.ttf
b5babc084554ebdd142fe099d8b7c573ff161738bca913723d3e84f5c3df1c78  assets/fonts/DejaVuSansMono.ttf
7a083b136e64d064794c3419751e5c7dd10d2f64c108fe5ba161eae5e5958a93  assets/fonts/DejaVu-LICENSE.txt
ASSETS
)
cmp "$OS/abi/include/dunit/main-stack.h" "$SDK/webkit-native-work/native-abi-include/dunit/main-stack.h"
mkdir -p "$OUT"
for f in dunit-wing-fonts.c dunit-wing-fonts.h font-profile-check.c dunit-selected-main-stack.cpp main-stack-note-witness.c verify-selected-main-stack.py positive-markers.json negative-tampered-markers.json negative-missing-markers.json; do cp -- "$BASE/$f" "$OUT/$f"; done
# shellcheck source=/dev/null
source "$SDK/env.sh"
export DUNIT_WPE_PREFIX="$P" DUNIT_WPE_BUILD_ROOT="$OUT" DUNIT_SHARED_RUNTIME="$T/runtime-pic"
export PKG_CONFIG_PATH= PKG_CONFIG_SYSROOT_DIR="$P" PKG_CONFIG_LIBDIR="$P/system/lib/pkgconfig"
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH OBJC_INCLUDE_PATH LIBRARY_PATH LD_LIBRARY_PATH CFLAGS CXXFLAGS LDFLAGS CMAKE_PREFIX_PATH
read -r -a CF <<< "$(pkg-config --static --cflags glib-2.0 fontconfig freetype2)"
read -r -a LF <<< "$(pkg-config --static --libs glib-2.0 fontconfig freetype2)"
for f in dunit-wing-fonts font-profile-check; do "$T/target-cc" --target=x86_64-unknown-dunit -std=gnu17 -O2 -Wall -Wextra -Werror "${CF[@]}" -c "$OUT/$f.c" -o "$OUT/$f.o"; done
"$T/target-cc" --target=x86_64-unknown-dunit -static "$OUT/dunit-wing-fonts.o" "$OUT/font-profile-check.o" -Wl,--start-group "${LF[@]}" -Wl,--end-group "-Wl,-Map=$OUT/font-profile-check.map" -o "$OUT/font-profile-check"
"$T/target-cxx" --target=x86_64-unknown-dunit -DDUNIT_WING_PRIVATE_COHORT_RUNTIME=1 -std=c++23 -O3 -fPIC -ffunction-sections -fdata-sections -Wall -Wextra -Werror -c "$OUT/dunit-selected-main-stack.cpp" -o "$OUT/dunit-selected-main-stack.o"
if "$T/target-cxx" --target=x86_64-unknown-dunit -std=c++23 -c "$OUT/dunit-selected-main-stack.cpp" -o "$OUT/unselected-note.o" > "$OUT/negative-unselected-compile.log" 2>&1; then echo 'unselected request was unexpectedly admitted' >&2; exit 1; fi
grep -q 'requires the native private cohort profile' "$OUT/negative-unselected-compile.log"
"$T/target-cc" --target=x86_64-unknown-dunit -std=gnu17 -O2 -Wall -Wextra -Werror -c "$OUT/main-stack-note-witness.c" -o "$OUT/main-stack-note-witness.o"
"$T/target-cxx" --target=x86_64-unknown-dunit -static -Wl,--gc-sections "$OUT/dunit-selected-main-stack.o" "$OUT/main-stack-note-witness.o" -o "$OUT/main-stack-note-witness"
"$T/target-cxx" --target=x86_64-unknown-dunit -static -Wl,--gc-sections "$OUT/main-stack-note-witness.o" -o "$OUT/no-note-negative"
"$T/target-cxx" --target=x86_64-unknown-dunit -static -Wl,--gc-sections "$OUT/dunit-selected-main-stack.o" "$OUT/dunit-selected-main-stack.o" "$OUT/main-stack-note-witness.o" -o "$OUT/duplicate-note-negative"
python3 "$OS/tools/check_userspace_elf.py" "$OUT/font-profile-check" "$OUT/main-stack-note-witness"
python3 "$OUT/verify-selected-main-stack.py" "$OUT/main-stack-note-witness"
if python3 "$OUT/verify-selected-main-stack.py" "$OUT/no-note-negative" "$OUT/duplicate-note-negative" > "$OUT/note-verifier-negative.log" 2>&1; then echo 'note negative admitted' >&2; exit 1; fi
grep -q 'got 0' "$OUT/note-verifier-negative.log"
grep -q 'got 2' "$OUT/note-verifier-negative.log"
(cd "$OUT" && sha256sum -c - <<'ELFS'
aaee84d92a10e1c3a8d6773a51dc270d997bc5fbc64c4e7faa94a6d4fa71e7e1  font-profile-check
ed65de535c6862e087cc01b1a767694753e8bd48f3083525039b21523baed032  dunit-selected-main-stack.o
465e58bd0c39119db33f9d9c2cea50d4c9b0b67b6d3123bba733f65f9611460a  main-stack-note-witness
662917c21c62cd933faccbf4fdcc2ce138f626a8c9c7378ce9fdd512a2165480  no-note-negative
a4c73a2929b75be8fab4c70e9645f4d70e453801fdcaccef63cbd54bfa7eac20  duplicate-note-negative
ELFS
)
for case in overlay negative-tampered negative-missing; do
  dir="$OUT/$case/system/boot-services/wing-fonts"
  mkdir -p "$dir" "$OUT/$case/app"
  cp "$OUT/font-profile-check" "$OUT/$case/app/wing_font_profile"
  cp "$OS/assets/fonts/DejaVuSans.ttf" "$OS/assets/fonts/DejaVu-LICENSE.txt" "$dir/"
  if [[ "$case" != negative-missing ]]; then cp "$OS/assets/fonts/DejaVuSansMono.ttf" "$dir/"; fi
done
python3 - "$OUT/negative-tampered/system/boot-services/wing-fonts/DejaVuSansMono.ttf" <<'PY'
import pathlib,sys
p=pathlib.Path(sys.argv[1]); b=bytearray(p.read_bytes()); b[-1]^=1; p.write_bytes(b)
PY
for case in overlay negative-tampered negative-missing; do (cd "$OUT/$case" && find . -type f -print0 | sort -z | xargs -0 sha256sum > "$OUT/$case.sha256"); done
(cd "$OUT" && sha256sum -c - <<'OVERLAYS'
e4f0b98183fd190e0ea1e75cca2e0727e6fc34deeda0dd0ea0d5c492f81e447d  overlay.sha256
c65a613e0851de218adb35f17e1d3e16348719ba08a8ab16f6eab4e434ffbc5a  negative-tampered.sha256
5733d1770bd62d5e9f463b26b5fb925201123ab6fce54223129109c153916e1e  negative-missing.sha256
OVERLAYS
)
echo 'Exact native probes and three immutable developer overlays built. Guest execution uses the official DunitOS QEMU harness separately.'
