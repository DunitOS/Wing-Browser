#!/usr/bin/env bash
set -euo pipefail
if [ "$#" != 2 ]; then echo "Usage: $0 DUNIT_RESUME OUTPUT_DIR" >&2; exit 2; fi
R=$(realpath "$1"); W="$R/webkit-native-work"; D=$(realpath "$2"); here=$(cd "$(dirname "$0")"&&pwd)
source "$R/env.sh"
python3 "$R/root-test/make_test_iso.py" --kernel "$R/self-memory-work/kernel-release.elf" --stock "$W/memory-telemetry-witness/wtf-memory.tree/boot/root-archive.bin" --template "$W/jsc-witness/jsc-native.tree" --output "$D/jsc-glib-native.iso" "$D/jsc-glib-native"
python3 "$R/self-memory-work/os/tools/qemu_test.py" --mem 256M --iso "$D/jsc-glib-native.iso" --markers-file "$here/markers.json" --workdir "$D/qemu-native" --qmp-transport stdio --qemu-arg=-L --qemu-arg="$DUNIT_QEMU_DATA" --qemu-arg=-nic --qemu-arg=none --json
