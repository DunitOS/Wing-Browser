#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
: "${DUNIT_SYSROOT:?set DUNIT_SYSROOT to verified native SDK}"
: "${DUNIT_LLVM_BIN:?set DUNIT_LLVM_BIN to LLVM23.1.5 bin directory}"
: "${DUNIT_BUILTINS:?set DUNIT_BUILTINS to matching runtime builtins archive}"
: "${DUNIT_CXX_PREFIX:?set DUNIT_CXX_PREFIX to qualified localized static libc++ runtime installation}"
: "${DESTDIR:?set DESTDIR}"
for v in DUNIT_SYSROOT DUNIT_LLVM_BIN DUNIT_BUILTINS DUNIT_CXX_PREFIX; do printf -v "$v" '%s' "$(realpath "${!v}")"; export "$v"; done
DESTDIR=$(realpath -m "$DESTDIR")
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH OBJC_INCLUDE_PATH LIBRARY_PATH PKG_CONFIG_PATH
(cd "$DUNIT_SYSROOT"; sha256sum -c - <<'LIBC'
4c018503f82c25b84898206260c2347ff4b5e54f61a284d550953e2e30b3a138  lib/libc.a
0bf7d10e84d9503a9790717c993f6b0a3da8e664c4b95afe1ac8b1c80288f9a1  lib/crt1.o
LIBC
)
(cd "$DUNIT_CXX_PREFIX"; sha256sum -c - <<'CXX'
ca76e4cb5d4fff73a29cc6b7776859c4034edeb70fdb8642a6d1d20118e03c39  lib/libc++.a
b7de1b64fb61bcf3f76b8ead6bd09a74daec4f5bb1e49adb67c3be5c83b1535b  lib/libc++abi.a
361229829a44ac343ec40897886161f3e1c52390cf02313841ab8172f24fb4d0  lib/libunwind.a
CXX
)
printf '%s  %s\n' 510e2761d5daef95e1471638cc59062e848461755715c26cb8be0c2113fb8030 "$DUNIT_BUILTINS" | sha256sum -c -
"$DUNIT_LLVM_BIN/clang" --version | grep -q '23.1.5'
work=$(realpath -m "${ICU_PIC_WORK:?set ICU_PIC_WORK to a new empty isolated build directory}"); mkdir -p "$work"; [[ -z $(ls -A "$work") ]] || { echo "Build directory must be empty" >&2; exit 1; }
cd "$work"
if [[ -n ${ICU_SRC:-} ]]; then cp "$ICU_SRC" source.tgz; else curl --proto '=https' -fL 'https://github.com/unicode-org/icu/releases/download/release-79.1/icu4c-79.1-sources.tgz' -o source.tgz; fi
printf '%s\n' '06fa63ecb521048f8082f12ad988f6b678d90cbd88aafce24cbc94902b191d99  source.tgz' | sha256sum -c -
tar xf source.tgz
python3 "$here/source/port.py"
install -m 755 "$here/source/target-driver" target-cc
install -m 755 "$here/source/target-driver" target-cxx
mkdir icu-host icu-target
flags=(--disable-tests --disable-samples --disable-extras --disable-icuio --disable-layout --disable-dyload --disable-shared --enable-static --with-data-packaging=static)
# ICU cross configuration requires generated host build metadata, not host library bytes.
(cd icu-host; ../icu/source/configure "${flags[@]}"; make config/icucross.mk config/icucross.inc)
(cd icu-target; CC="$work/target-cc" CXX="$work/target-cxx" AR="$DUNIT_LLVM_BIN/llvm-ar" RANLIB="$DUNIT_LLVM_BIN/llvm-ranlib" ../icu/source/configure --host=x86_64-unknown-dunit --build=x86_64-pc-linux-gnu --with-cross-build="$work/icu-host" "${flags[@]}" --disable-tools)
mkdir -p icu-target/lib
make -C icu-target/common -j"${JOBS:-2}"
make -C icu-target/i18n -j"${JOBS:-2}"
# Exact upstream bundled little-endian resource package as native ELF data.
# Full archive is SDK-only at this stage; it exceeds current 16MiB per-file/ELF bound.
printf '%s\n' '208a8392975e81a351fd9e3759f7a2c7a5659c97ef258c7a7435e2d9c31a61ce  icu/source/data/in/icudt79l.dat' | sha256sum -c -
cp "$here/source/icu-data.S" icu-data.S
./target-cc -c icu-data.S -o icu-data.o
"$DUNIT_LLVM_BIN/llvm-ar" csrD icu-target/lib/libicudata.a icu-data.o
objcopy --dump-section .rodata=icu-data.rodata icu-data.o
cmp icu-data.rodata icu/source/data/in/icudt79l.dat
install -d "$DESTDIR/system/lib/pkgconfig" "$DESTDIR/system/include/unicode" "$DESTDIR/system/share/licenses/icu"
(cd icu-target/lib; sha256sum -c - <<'ARTIFACTS'
0fb30f9583288c3e7bffd06e945f840fdfa3b3f41139bc6b8b2c0cac369beac9  libicudata.a
ARTIFACTS
)
install -m 644 icu-target/lib/libicuuc.a icu-target/lib/libicui18n.a icu-target/lib/libicudata.a "$DESTDIR/system/lib/"
install -m 644 icu/source/common/unicode/*.h icu/source/i18n/unicode/*.h "$DESTDIR/system/include/unicode/"
install -m 644 "$here/source/icu-uc.pc" "$here/source/icu-i18n.pc" "$DESTDIR/system/lib/pkgconfig/"
install -m 644 icu/LICENSE "$DESTDIR/system/share/licenses/icu/LICENSE"
# Explicit qualification resource subsets are optional, not default library data.
if [[ -n ${ICU_HOST_ICUPKG:-} ]]; then
  "$ICU_HOST_ICUPKG" -l icu/source/data/in/icudt79l.dat > full-list.txt
  install -d "$DESTDIR/system/share/icu/qualification"
  for profile in idna i18n; do
    grep -Fxv -f "$here/tests/$profile.keep" full-list.txt > remove.txt
    mkdir -p "$profile"
    "$ICU_HOST_ICUPKG" -r remove.txt icu/source/data/in/icudt79l.dat "$profile/icudt79l.dat"
    sed "s@icu/source/data/in/icudt79l.dat@$profile/icudt79l.dat@" icu-data.S > "$profile/icu-data.S"
    ./target-cc -c "$profile/icu-data.S" -o "$profile/icu-data.o"
    "$DUNIT_LLVM_BIN/llvm-ar" csrD "$profile/libicudata.a" "$profile/icu-data.o"
    case "$profile" in
      idna) digest=f5ae7c1088b158fe1215b73c1b80565ad10ec9432b7c04567ef7ad215e423dcf ;;
      i18n) digest=a31798d7615934d1f0ecbbd3b9a3c33d996266d6c728382f86002157a9aa4293 ;;
    esac
    printf '%s  %s\n' "$digest" "$profile/libicudata.a" | sha256sum -c -
    install -m 644 "$profile/libicudata.a" "$DESTDIR/system/share/icu/qualification/libicudata-$profile.a"
  done
fi
