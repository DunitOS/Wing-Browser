#!/usr/bin/env bash
# Package the existing DunitOS DWM build with a separate Live-only profile.
set -euo pipefail
src=$(cd "$(dirname "$0")"/.. && pwd)
cd "${DUNIT_OS:?Set DUNIT_OS to the dunit-os checkout}"
test -f build/kernel.elf || { echo "Run make iso-dwm in DUNIT_OS first" >&2; exit 1; }
"$src/tools/build.sh"
out=build/dusurf
tree=$out/cd
overlay=$out/overlay
mkdir -p "$tree/boot/limine" "$overlay/system/share/dwm" "$overlay/assets/dusurf"
cp "$src"/assets/{alpine.jpg,dusurf.svg} "$overlay/assets/dusurf/"
profile="$overlay/system/share/dwm/default.toml"
sed -e 's@/assets/wallpapers/iris-light.jpg@/assets/dusurf/alpine.jpg@' \
    -e 's/^blur = true/blur = false\nround_window_content = true/' \
    -e 's/^title_focused = .*/title_focused = "#DBEBFA"/' \
    -e 's/^border_focused = .*/border_focused = "#E8F7FF"/' \
    -e 's/^entries = \["gui_demo"/entries = ["dusurf", "gui_demo"/' \
    -e '/^\[startup\]/,+1s/^entries = \[\]/entries = ["dusurf"]/' \
    assets/dwm/light-desktop.toml > "$profile"
cat >> "$profile" <<'TOML'

[application.dusurf]
name = "dusurf"
label = "DS"
icon = "/assets/dusurf/dusurf.svg"

[rules.dusurf]
app = "dusurf"
x = 154
y = 116
width = 1132
height = 646
min_width = 580
min_height = 360
TOML
sed -e 's/1920x1080/1440x900/g' -e '/module_path: .*installer-/d' limine_dwm.conf > "$tree/boot/limine/limine.conf"
# Pack a separate archive. Neither the distribution ISO nor its boot config changes.
python3 tools/pack_initrd.py --out "$tree/boot/root-archive.bin" --profile dwm \
    --userspace-dir build/userspace --assets-dir assets --services-dir services \
    --config limine_dwm.conf --sysroot-dir build/dunit-sysroot \
    --tcc-dir toolchains/dunit-tcc --tcc-bin build/dunit-tcc \
    --lua-bin build/dunit-lua --luac-bin build/dunit-luac --lua-dir third_party/lua/src \
    --lua-config config/lua.h --lua-build-rsp build/lua-build.rsp \
    --exclude gui/boot_blur.bmp --overlay-dir "$overlay"
cp build/kernel.elf assets/boot/limine.png "$tree/boot/"
cp limine/limine-bios{.sys,-cd.bin} "$tree/boot/limine/"
xorriso -as mkisofs -b boot/limine/limine-bios-cd.bin -no-emul-boot \
    -boot-load-size 4 -boot-info-table -o "$out/dusurf.iso" "$tree"
limine/limine bios-install "$out/dusurf.iso"
