# Native selected visual font profile and main-stack note

**Bounded standalone proof; not an installed browser or a WebKit runtime claim.**

## Why the profile is needed

The genuine selected native Fontconfig 2.19.0 archive was previously qualified
only for explicit local font selection. Its staged package intentionally omits
system default XML, cache and directory-scanning policy. The actual Dunit QEMU
stock-default probe in this lane returns `FcInit() == 1` with **no config file,
zero system fonts and zero application fonts**. Calling `FcInit` successfully
alone is not evidence that a browser has usable text.

`dunit-wing-fonts.c` is a small explicit, process-local selected visual candidate:

- Uses the two genuine DejaVu Sans and DejaVu Sans Mono assets already tracked in
  DunitOS, with their original license. The separate developer overlay includes
  exact bytes at `/system/boot-services/wing-fonts/`, protected by the existing
  archive-backed sealed boot-services namespace. No new system policy or ABI.
- Validates both real files' type, size and SHA-256 using actual native GLib
  before allowing Fontconfig/FreeType to parse them; validates the exact faces,
  file paths, charset and bytes again. Missing/changed input is terminal.
- Creates real upstream Fontconfig state, parses the explicit generic-family
  alias rules in memory, adds both actual app fonts through `FcConfigAppFontAddFile`,
  and installs that state with `FcConfigSetCurrent`. No broad home/system XML,
  directory scan, font cache or host font fallback; no ambient font environment.
- Intended for the authenticated selected UI/WebProcess before WebKit/Skia font
  initialization. Calling the helper is not a process-identity proof. This
  standalone lane does not install or activate any Wing/WebKit role.

This is deliberately a limited font inventory for first native visual
qualification, not complete desktop typography, arbitrary user fonts, emoji,
all world scripts, persistent font caches, or media support. No dependency or
font is a stub. A separate integrated source/runtime gate is required for actual
WebKit and the selected Skia FontMgr to consume these faces.

## Actual native QEMU qualification

The exact same native x86-64 static ELF (2,626,808 bytes, SHA-256
`aaee84d92a10e1c3a8d6773a51dc270d997bc5fbc64c4e7faa94a6d4fa71e7e1`)
was embedded and verified from each developer ISO. Official DunitOS
`tools/qemu_test.py` in Minimal BIOS/TCG, 2 CPUs, 1 GiB, NIC disabled and trusted
VirtIO entropy ran the following strict controls:

| Control | Actual result |
| --- | --- |
| Stock default, separate command | exit 0; `result=1 config=missing system=0 app=0`; VFS clean |
| Exact sealed fonts | exit 0; actual default `FcFontMatch` finds both expected real files, FreeType renders Latin `A` and Cyrillic `Ж`; Sans 245 nonzero pixels / FNV `27f81be142074274`, Mono 211 / `b3bc2d3a4147f965`; VFS clean |
| Same-size one-byte changed Mono | exact changed bytes verified in ISO; `WING_FONT_PROFILE_REJECT`; exit 0, VFS clean; no match or positive marker |
| Mono absent | ISO verifies genuinely absent font; `WING_FONT_PROFILE_REJECT`; exit 0, VFS clean; no match or positive marker |

All three harness runs exited zero, with no missing/forbidden markers. See
`proof.json`, the three marker manifests and `receipts/font-*.txt` for actual
ISO/archive/kernel/full serial SHA-256, exact embedded file receipts and observed
output. Known unsupported native musl `brk` (`0x44440004`) and `readlink`
(`0x44440044`) sentinel diagnostics are retained, not repaired or suppressed.
The ordinary fontconfig port does not thereby gain complete default config/cache
or scan qualification.

## Existing executable-only main-stack note

The existing Dunit x86-64 ABI defaults to 64 KiB and supports a unique explicit
v1 request from 64 KiB through 1 MiB. `dunit-selected-main-stack.cpp` is a
standalone native selected executable TU using the real SDK
`DUNIT_REQUEST_MAIN_STACK_BYTES(DUNIT_MAIN_STACK_MAX)`. This is not a new ABI,
not an executable-stack permission or worker-stack change, and must never be
included in a reusable common library or shared DSO. An unselected compilation
is rejected. The candidate note uses the existing permitted maximum; no actual
browser stack overflow or sufficiency has yet been established.

Actual Clang/LLD native ET_REL object and native static ET_EXEC link were
verified. The linked positive witness contains exactly one DUNIT v1 note in
PT_NOTE, name size 6, descriptor size 16, type `0x4453544b`, version 1,
reserved 0 and requested usable size 1,048,576 bytes; GNU_STACK is RW, not
executable. The official ELF profile checker passed. The independent verifier
also rejects genuine native link controls with zero and two notes. The
included auxv witness source has **not** been run as a guest in this lane.
For each eventual real selected role, run the stock ELF checker and
`verify-selected-main-stack.py` on its final linked executable, then separately
qualify actual native startup; metadata alone is not runtime.

## Reproduction

Use the existing pinned native WPE shared/PIC toolchain and exact target-only
selected prefix, with actual DunitOS checkout (font and ABI-header pins are
checked). No host libraries or default font discovery are accepted.

```sh
bash build-probes.sh "$SDK_ROOT" "$SELECTED_NATIVE_PREFIX" "$DUNIT_OS_ROOT" \
    "$SDK_ROOT/wing-font-stack-fresh"
```

This command was replayed in a separate clean output and reproduced the exact
native font ELF, stack note object, positive/zero/duplicate stack ELF hashes,
and all three overlay manifests. The script checks real archive and asset
SHA-256, builds actual executable links, validates notes/ELFs, and creates the
three separate developer image overlays; it does not execute target binaries
on the host or modify stock images. Host-only paths in supporting compiler/command logs are normalized to
`OUT/` or `SDK_ROOT/`; trailing display whitespace is trimmed. Original raw
log hashes are retained in `proof.json`.

The official guest harness commands for the three staged overlays are recorded
in `receipts/font-*-command.txt` with host-only path variables `OUT` and
`QEMU_FIRMWARE` substituted. Run them from DunitOS after the usual native cloud
build activation, with the corresponding staged overlay and JSON marker file.
The font files and their original license are reused from the DunitOS
`assets/fonts` tree, not vendored a second time here.

**Next port gate:** integrate these opt-in sources into the actual selected
native role graph with real startup/owner checks; verify final C++/Rust/engine
links and one note per final executable, then real selected WebKit guest local
page/SDK window, controlled network and public sites, without relaxing any
system or TLS contract. Do not describe this standalone proof as that gate.
