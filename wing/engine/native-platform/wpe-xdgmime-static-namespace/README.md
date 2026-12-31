# WPE XDGMIME private namespace, selected static native link proof

**Bounded native source/link qualification, not WebKit guest or page proof.**

The first real selected static WPE WebKit 2.54.5 NetworkProcess link reached
LLD after the full native object graph, then failed on exactly two strong
cross-archive symbol collisions: `_caches` and `_xdg_binary_or_text_fallback`.
Both are real symbols in the two different XDGMIME implementations that this
link legitimately includes. The native GLib 2.90.3 GIO archive and the WebKit
bundled third-party archive must retain independent MIME cache state and
fallback functions, not accidentally share one mutable global or one API.

## Exact fix

WebKit's bundled XDGMIME CMake target already defines `XDG_PREFIX=_wk_xdg`;
GLib upstream `gio/xdgmime/meson.build` independently defines
`XDG_PREFIX=_gio_xdg`. Both vendored versions already use the public and
reserved-entry prefix macros for most functions. However, the two names above
are omitted from the bundled WebKit private header prefix mappings. Actual
WebKit MIMETypeRegistryXdg.cpp defines `_wk_xdg` and calls the genuine bundled
MIME API; actual GIO `gcontenttype-fdo.c.o` imports the `_gio_xdg` MIME API.

The included **two-line upstream source patch** completes the existing private
WebKit prefix mappings:

- `xdgmimecache.h`: `_caches` via `XDG_RESERVED_ENTRY(caches)`.
- `xdgmimeint.h`: `_xdg_binary_or_text_fallback` via
  `XDG_RESERVED_ENTRY(binary_or_text_fallback)`.

Both additions are guarded by the already existing `XDG_PREFIX` conditional.
No code logic/public API/library choice/ABI or GLib archive changes, no weak
symbol workaround, duplicate-symbol masking or stub. Actual definitions and
all references use those headers. See exact pre/postimage manifests and
`webkit-xdgmime-private-namespace.patch` (zero-context representation, apply
only after checking the exact preimages, then verify exact postimages);
source producer is official pinned
WPE WebKit 2.54.5 archive SHA `f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c`
and actual GLib2.90.3 archive SHA
`03210c169b2e5f122fd7e12070c7423f4fbf9139cecdeb9c6a11ef4d46773574`.

## Actual independent native link control

- Eight genuine bundled XDGMIME C sources compiled using the actual selected
  native WPE CMake compile commands; copies only adapt source/include/output
  paths. No host dependency search, fake header or engine object reuse.
- Actual corrected archive strong symbol set count 77 vs actual GIO count
  2839 has **zero intersection** (old two collisions), with separate
  `__wk_xdg_caches` and `__wk_xdg_binary_or_text_fallback` names and no old
  unprefixed exports in the corrected bundled archive.
- The small native `two-real-mime-consumers.c` uses the real bundled
  `xdg_mime_get_mime_type_for_data` and real GIO `g_content_type_guess` in one
  static ET_EXEC. Actual target LLD link completed, original unchanged Dunit
  ELF profile checker PASS (4 LOAD, 15232 symbols). Exact ELF SHA
  `8c1953953c3a120cc29bb5a2dabaaf2cd0bac6ca41710ab2c07fbc3e41c4c6ac`,
  4,082,600 bytes. Actual linked symbol table/map shows both distinct caches,
  fallback functions and caller APIs. Hidden symbols localize in final ELF;
  use full `nm`, not `nm -g` on final image. No guest execution of this witness.
- Separate clean `build-control.sh` replay produced byte-identical actual
  corrected archive (`b01bec60c008422270d66b1c452e0a820bbe4c5aa01a5777e2b0887bcc688585`)
  and actual static witness ELF. Receipts and exact upstream/dependency/object
  hashes are in `proof.json`; host-only path prefixes/display whitespace are
  normalized in tracked text logs and original hashes are recorded.

## Reproduction

Use the previously configured and pinned real native WPE graph and target-only
selected prefix. The script validates exact original or corrected source headers,
creates an independent scratch copy, compiles the eight actual bundled C TUs
and links both actual native library consumers. It does not modify the source
or build graph, does not execute target binaries on host, and does not avoid
any genuine dependency.

```sh
bash build-control.sh "$SDK_ROOT" "$WPE_SOURCE" "$WPE_BUILD" \
    "$SELECTED_NATIVE_PREFIX" "$SDK_ROOT/xdgmime-native-fresh"
python3 "$DUNIT_OS_ROOT/tools/check_userspace_elf.py" \
    "$SDK_ROOT/xdgmime-native-fresh/two-real-mime-consumers"
```

This qualification addresses the two genuine duplicate-symbol errors in the
selected static link. The actual complete WebKit role links, native guest
execution, MIME configuration/real page resource handling, and public browser
navigation remain separate gates. It does not demonstrate a WebKit page or
MIME database discovery. Do not remove either real dependency or introduce
`--allow-multiple-definition`.
