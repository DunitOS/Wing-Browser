# Native Wing text stack: ICU, HarfBuzz, Skia and FreeType

A bounded local DunitOS qualification using the WPE WebKit 2.54.5 bundled
Skia CPU profile, native HarfBuzz 15.2.0 with the ICU Unicode bridge, native ICU
79.1 with the previously qualified reduced witness data archive, and native
FreeType. No WebCore or WPE page, native font discovery, full multilingual
layout, GPU, or network readiness is claimed.

The fixture uses the ordinary mixed-direction UTF-16 line `A سلام B`. ICU's
bidirectional engine must identify the three visual runs (LTR length 2, RTL
length 4, LTR length 2). The native HarfBuzz shaper uses ICU Unicode functions
to shape just the middle Arabic RTL run at a 20px font scale. In the pinned font,
four Arabic code points yield three contextual glyphs, IDs 1142, 3255 and 3182;
the UTF-16 clusters are 5, 3 and 2, and the total advance is 2313 (26.6 fixed
point). Skia renders these actual glyphs at rounded integer positions. A
separate direct FreeType monochrome mask is compared with every pixel of the
Skia canvas (128 x 48). The font package is the local DejaVu Sans Mono,
Bitstream Vera/DejaVu license, pinned SHA-256; it is not redistributed here.

## Reproduce

From the same Dunit toolchain work root used by the existing `skia-cpu`
profile, create an isolated sibling directory `wing-render-stack-work`,
copy the Skia CPU profile build files there, and build the unchanged
`libSkiaCPU.a` with that profile's pinned target compiler and flags. Copy
these files into its `witness/` subdirectory. The link script expects the
previous native GTK/Skia deps and WebKit staged archives at their original
sibling directories; all linked libraries are explicit target archives.

```sh
cd wing-render-stack-work
source ../env.sh
ninja -j5 libSkiaCPU.a
bash witness/link.sh
cd ..
P="$PWD/wing-render-stack-work/witness"
python root-test/make_test_iso.py --kernel self-memory-work/kernel-release.elf \
  --stock webkit-native-work/memory-telemetry-witness/wtf-memory.tree/boot/root-archive.bin \
  --template webkit-native-work/jsc-witness/jsc-native.tree \
  --output "$P/shape.iso" "$P/shape-witness"
python source/dunit-os/tools/qemu_test.py --mem 256M --iso "$P/shape.iso" \
  --markers-file "$P/markers.json" --workdir "$P/qemu" --qmp-transport stdio \
  --qemu-arg=-L --qemu-arg="$DUNIT_QEMU_DATA" --qemu-arg=-nic --qemu-arg=none --json
```

Actual native result: 6144 pixels compared, 141 black, zero mismatch, exit zero,
clean VFS handles and zero missing/forbidden markers. Compatibility-only stack
entropy and unsupported legacy syscall probes were observed; this witness
does not qualify those system facilities.
