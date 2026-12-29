#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")"/.. && pwd)
cd "${DUNIT_OS:?Set DUNIT_OS to the dunit-os checkout}"
root=$PWD
out=$root/build/dusurf
mkdir -p "$out/src" "$out/assets" "$out/overlay/app"
cp "$src"/src/*.rs "$out/src/"
cp "$src/Cargo.toml" "$out/"
cp "$src"/assets/*.{svg,toml} "$out/assets/"
if test -f "$src/Cargo.lock"; then cp "$src/Cargo.lock" "$out/"; fi
cd "$out"
cargo build --release --target "$root/userspace/x86_64-unknown-none.json" \
    -Z build-std=core,alloc -Z build-std-features=compiler-builtins-mem -Z json-target-spec
strip --strip-all -o overlay/app/dusurf "${CARGO_TARGET_DIR:-target}"/x86_64-unknown-none/release/dusurf
python3 "$root/tools/check_userspace_elf.py" overlay/app/dusurf
