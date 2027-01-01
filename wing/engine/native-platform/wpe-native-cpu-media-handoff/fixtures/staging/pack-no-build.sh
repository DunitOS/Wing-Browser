#!/usr/bin/env bash
# This script is NOT invoked by staging or by any host test. The root must
# explicitly coordinate the one shared packing/VM lane after actual media link.
set -euo pipefail
[[ $# == 3 && $1 == --coordinated-pack ]] || { echo 'Usage: pack-no-build.sh --coordinated-pack EXACT_STAGE NEW_PACKED_RECEIPT' >&2; exit 2; }
R=$(cd "$(dirname "$0")/.." && pwd); BASE=$(dirname "$R"); OS=$BASE/work/dunit-os
STAGE=$(realpath "$2"); RECEIPT=$(realpath -m "$3"); test ! -e "$RECEIPT"; test ! -e "$RECEIPT.pack.log"; test -d "$(dirname "$RECEIPT")"
python3 -B "$R/tools/stage-media.py" verify-stage --out "$STAGE"
python3 -B "$R/tools/verify-packed.py" check-base
# Require enough space for the actual root archive, matching FAT installer
# image, verified ISO and temporary installer readback. Role stage is already
# a checked hardlink. Do not silently remove any previous output.
python3 - "$STAGE/receipt.json" "$OS/build" <<'PY'
import json,shutil,sys
from pathlib import Path
r=json.load(open(sys.argv[1]));size=sum(x['bytes'] for x in r['files'].values())
need=5*size+256*1024**2+3*1024**3
assert shutil.disk_usage(sys.argv[2]).free>=need,("insufficient packing headroom",need)
PY
export PATH="$BASE/wing-tcg/bin:$PATH"
cd "$OS"
# Exact existing Minimal paired recipe: reuse independently verified measured
# kernel and four stock apps; no Rust/kernel/userspace/engine rebuild.
for p in build/initrd.img build/installer-esp.img build/installer-bios.bin build/installed-limine.conf build/iso build/microkernel.iso; do
  [[ ! -e $p && ! -L $p ]] || { echo "Refusing to overwrite previous generated payload: $p" >&2; exit 1; }
done
test -d build && test ! -L build && test "$(realpath build)" = "$OS/build"
{
  python3 tools/install_disk.py build/installer-esp.img --esp-image-only --no-build --config limine_dwm.conf --profile minimal --initrd-overlay "$STAGE/overlay" --yes-i-know-this-erases-the-disk
  mkdir -p build/iso/boot/limine build/iso/EFI/BOOT
  cp build/kernel.elf build/iso/boot/
  # Same bytes as Makefile's cp, but no redundant giant payload copies.
  # Do not edit either staged hardlink after this point.
  ln build/initrd.img build/iso/boot/root-archive.bin
  ln build/installer-esp.img build/iso/boot/installer-esp.img
  cp build/installer-bios.bin build/iso/boot/
  sed '/^[[:space:]]*module_path:/s@boot():/boot/initrd\.img$@boot():/boot/root-archive.bin@' limine_dwm.conf > build/iso/boot/limine/limine.conf
  cp limine/limine-bios.sys limine/limine-bios-cd.bin limine/limine-uefi-cd.bin build/iso/boot/limine/
  cp limine/BOOTX64.EFI build/iso/EFI/BOOT/
  xorriso -as mkisofs -b boot/limine/limine-bios-cd.bin -no-emul-boot -boot-load-size 4 -boot-info-table --efi-boot boot/limine/limine-uefi-cd.bin -efi-boot-part --efi-boot-image --protective-msdos-label build/iso -o build/microkernel.iso 2>/dev/null || \
    xorriso -as mkisofs -b boot/limine/limine-bios-cd.bin -no-emul-boot -boot-load-size 4 -boot-info-table --efi-boot boot/limine/limine-uefi-cd.bin -efi-boot-part --efi-boot-image --protective-msdos-label "$OS/build/iso" -o "$OS/build/microkernel.iso"
  ./limine/limine bios-install build/microkernel.iso
  python3 -B "$R/tools/verify-packed.py" verify --iso "$OS/build/microkernel.iso" --stage "$STAGE" --out "$RECEIPT"
} 2>&1 | tee "$RECEIPT.pack.log"
