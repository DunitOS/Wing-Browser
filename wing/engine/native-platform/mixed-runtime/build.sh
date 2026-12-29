#!/bin/sh
# Native C++ CRT + sealed Rust SDK proof, source only.
set -eu
: "${DUNIT_OS:?DunitOS SDK checkout}"
: "${DUNIT_RUNTIME_CC:?qualified strict Dunit C compiler}"
: "${DUNIT_RUNTIME_CXX:?qualified strict Dunit C++ compile/link driver}"
: "${DUNIT_LLVM_BIN:?pinned LLVM bin directory}"
: "${OUT_DIR:?build output directory}"
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DUNIT_OS=$(realpath "$DUNIT_OS")
OUT_DIR=$(realpath -m "$OUT_DIR")
# Use the production content blitter from the existing Wing native module.
BLIT_SOURCE=${BLIT_SOURCE:-$here/../blit.c}
BLIT_HEADER=${BLIT_HEADER:-$here/../blit.h}
verify(){ printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
verify 40776ec5f16e6a5d0fb7b38a7fa0600cb4b1f57a0357373fb2060f9d617eb955 "$BLIT_SOURCE"
verify 41fc4fe4f1724261b9447cac796cf11f680d1f21b0a88603a9fea966cff9352f "$BLIT_HEADER"
verify 99016bcfce389d6ce03df774a1cd0e453604d305e60f450766a3a4b6848fa0d2 "$DUNIT_OS/userspace/x86_64-unknown-none.json"
stage="$DUNIT_OS/build/wing-mixed-sdk-witness"
mkdir -p "$stage/src"
cp "$here/Cargo.toml" "$here/Cargo.lock" "$stage/"
cp "$here/src/lib.rs" "$stage/src/"
CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-$stage/target}
export CARGO_TARGET_DIR
CARGO_TARGET_DIR=$(realpath -m "$CARGO_TARGET_DIR")
(
 cd "$stage"
 cargo build --locked --lib --release --target "$DUNIT_OS/userspace/x86_64-unknown-none.json" \
      -Z build-std=core,alloc -Z build-std-features=compiler-builtins-mem -Z json-target-spec
)
archive="$CARGO_TARGET_DIR/x86_64-unknown-none/release/libwing_mixed_sdk_witness.a"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
cp "$here/tests/main.cpp" "$work/"
cp "$BLIT_SOURCE" "$work/blit.c"
cp "$BLIT_HEADER" "$work/blit.h"
cd "$work"
"$DUNIT_LLVM_BIN/ld.lld" -r --gc-sections -T "$here/staticlib.ld" \
   --undefined=wing_sdk_witness_run "$archive" -o wing-sdk.o
objcopy --remove-section=.llvmbc --remove-section=.llvmcmd --strip-debug \
    --keep-global-symbol=wing_sdk_witness_run --strip-unneeded wing-sdk.o
# Exactly one exported Rust callback root, and no unresolved Rust symbols.
exports=$("$DUNIT_LLVM_BIN/llvm-nm" --defined-only --extern-only wing-sdk.o | awk '{print $NF}')
[ "$exports" = wing_sdk_witness_run ]
[ -z "$("$DUNIT_LLVM_BIN/llvm-nm" --undefined-only wing-sdk.o)" ]
"$DUNIT_LLVM_BIN/llvm-ar" rcsD libwing-sdk-sealed.a wing-sdk.o
"$DUNIT_RUNTIME_CC" -std=c17 -O2 -Wall -Werror -I. -c blit.c -o blit.o
"$DUNIT_RUNTIME_CXX" -std=c++20 -O2 -Wall -Werror -I. -c main.cpp -o main.o
"$DUNIT_RUNTIME_CXX" main.o blit.o libwing-sdk-sealed.a -o wing_mixed_witness
python3 "$DUNIT_OS/tools/check_userspace_elf.py" wing_mixed_witness
install -d "$OUT_DIR"
install -m 755 wing_mixed_witness "$OUT_DIR/"
install -m 644 libwing-sdk-sealed.a "$OUT_DIR/"
