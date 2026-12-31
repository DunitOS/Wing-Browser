#!/usr/bin/env bash
# Full-WPE native PIC compile-only rebuild; not a replay of the historical
# static PB runtime receipt. Upstream HarfBuzz core source/features from
# the pinned PB recipe, new verified shared-runtime-compatible headers.
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 RESUME_DIR OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); D=$(realpath "$2"); L="$R/llvm-host/llvm/LLVM-23.1.5-Linux-X64/bin"
S="$R/sysroot-strict-sdk"; H="$R/clang-localized-runtime/libcxx/include/c++/v1"
F="$R/gtk-lane-work/deps/system"; B="$D/harfbuzz-build"; G="$D/harfbuzz-source"
P="$R/pb-validation/harfbuzz"; STAGE="$D/harfbuzz-stage"
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH OBJC_INCLUDE_PATH LIBRARY_PATH
printf '%s  %s\n' e2ec49090744383cdbe7df808c1cedaafba06a97be8dc4211fe546ba585f12cb "$D/harfbuzz-15.2.0.tar.xz" | sha256sum -c -
test -f "$G/src/harfbuzz.cc"
"$L/clang++" --version | grep '23.1.5'
printf '%s  %s\n' 621d3383effe61fe2df7b40f4394e660c581b09765697d2f7a7014a7e91b69e7 "$H/__config_site" | sha256sum -c -
mkdir -p "$B/deps" "$STAGE/system/lib/pkgconfig" "$STAGE/system/include/harfbuzz" "$STAGE/system/share/licenses/harfbuzz"
cp -aL "$F/include/freetype2" "$B/deps/"
cp "$F/lib/libfreetype.a" "$F/lib/pkgconfig/freetype2.pc" "$F/lib/libz.a" "$F/lib/pkgconfig/zlib.pc" "$B/deps/"
(cd "$B/deps"; sha256sum -c "$P/ft-deps.sha256")
resource=$("$L/clang" -print-resource-dir)
# The exact upstream core feature flags and FreeType hook declarations from
# PB are kept. No arbitrary SDK policy edit: use the established native
# full-WPE Clang target and the same public headers as the shared C++ runtime.
flags=(--target=x86_64-unknown-dunit --no-default-config --sysroot="$S"
 -march=x86-64 -nostdinc -nostdinc++ -isystem "$H" -isystem "$S/include"
 -isystem "$resource/include" -D_GNU_SOURCE -D__DUNIT__=1 -std=c++20
 -fexceptions -frtti -fasynchronous-unwind-tables -fno-stack-protector -fPIC
 -O2 -Wall -Wextra -DHAVE_PTHREAD=1 -DHAVE_ATEXIT=1 -DHB_NO_MMAP=1
 -DNDEBUG -DHAVE_FREETYPE=1 -DHAVE_FT_GET_TRANSFORM=1
 -DHAVE_FT_GET_VAR_BLEND_COORDINATES=1 -DHAVE_FT_SET_VAR_BLEND_COORDINATES=1
 -DHAVE_FT_DONE_MM_VAR=1 -I"$B/deps/freetype2")
printf '%q ' "$L/clang++" "${flags[@]}" -c "$G/src/harfbuzz.cc" -o "$B/harfbuzz.o" > "$D/harfbuzz-command.txt"
printf '\n' >> "$D/harfbuzz-command.txt"
"$L/clang++" "${flags[@]}" -c "$G/src/harfbuzz.cc" -o "$B/harfbuzz.o"
"$L/llvm-ar" csrD "$B/libharfbuzz.a" "$B/harfbuzz.o"
nm -u "$B/harfbuzz.o" > "$B/external.txt"
grep -Eq '[[:space:]]pthread_mutex_lock$' "$B/external.txt"
grep -Eq '[[:space:]]pthread_mutex_unlock$' "$B/external.txt"
for sym in FT_New_Memory_Face FT_Reference_Face FT_Done_Face FT_Get_Advance FT_Load_Glyph; do grep -Eq "[[:space:]]U $sym$" "$B/external.txt"; done
if grep -Eq '[[:space:]](mmap|mprotect|dlopen)$' "$B/external.txt"; then echo 'Unexpected native loader/mmap dependency' >&2; exit 1; fi
install -m 644 "$B/libharfbuzz.a" "$STAGE/system/lib/"
python3 - "$G/src" "$STAGE/system/include/harfbuzz" <<'PY'
import re,sys,shutil
from pathlib import Path
src,out=map(Path,sys.argv[1:]);data=(src/'meson.build').read_text()
m=re.search(r'^hb_base_headers = files\(\n(.*?)\n\)',data,re.S|re.M)
if not m: raise SystemExit('upstream base-header inventory not found')
headers=re.findall(r"'([A-Za-z0-9._-]+)'",m.group(1))+['hb-version.h','hb-ft.h']
if len(headers)!=len(set(headers)) or not {'hb.h','hb-ot.h','hb-version.h'} <= set(headers):
    raise SystemExit('invalid core header inventory')
for h in headers: shutil.copyfile(src/h,out/h)
s=(src/'hb-features.h.in').read_text();s=s.replace('#mesondefine HB_HAS_FREETYPE','#define HB_HAS_FREETYPE 1');s=re.sub(r'^#mesondefine (HB_HAS_[A-Z0-9_]+)$',r'/* #undef \1 */',s,flags=re.M)
if '#mesondefine ' in s: raise SystemExit('unknown optional feature template')
(out/'hb-features.h').write_text(s)
PY
install -m 644 "$G/COPYING" "$STAGE/system/share/licenses/harfbuzz/COPYING"
install -m 644 "$G/src/ms-use/COPYING" "$STAGE/system/share/licenses/harfbuzz/COPYING-ms-use"
# Preserve existing interface, version, and declared dependency metadata.
cp "$F/lib/pkgconfig/harfbuzz.pc" "$STAGE/system/lib/pkgconfig/harfbuzz.pc"
