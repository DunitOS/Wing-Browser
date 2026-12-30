# Native Skia text witness

This is a bounded qualification of text rasterization using the bundled Skia
from WPE WebKit 2.54.5, the same native CPU-only archive as the existing
`skia-cpu` witness, and target FreeType. It is not a WebCore, WPE page, GPU,
international text shaping, font discovery, or network qualification.

Build the existing `skia-cpu` profile and place these files in its
`text-native/` subdirectory. With the same toolchain environment and pinned
native dependencies, run `bash text-native/link-text.sh` from the CPU profile.
The script checks the exact DejaVu Sans Mono font SHA-256 from the local standard
font package; the font is not distributed in this repository. DejaVu is
distributed under the Bitstream Vera/DejaVu font license. The pinned font bytes
are embedded only in the test executable.

The witness maps A, A, B and Greek capital omega through the actual Skia
FreeType scanner and verifies glyph IDs. It draws four glyphs with
`SkCanvas::drawSimpleText`, explicit monochrome edging and full hinting. A
separate direct FreeType path generates expected monochrome masks. The entire
160 x 40 canvas is compared, including every background pixel.

The existing native terminal fixture boots the exact release kernel noted in
`proof.json`, with 256 MiB QEMU RAM, and runs the ordinary test application.
The result must satisfy `markers.json` and exit zero. The first runner attempt
used a relative ISO path and did not boot; the absolute-path retry completed.
Compatibility-only AT_RANDOM and unsupported legacy syscall probes were
observed; no trusted entropy or additional system features are claimed.
