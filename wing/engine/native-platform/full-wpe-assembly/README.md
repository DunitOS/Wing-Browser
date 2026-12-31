# Full native WPE assembly preparation

The aim is the actual complete WPE WebKit 2.54.5 / Wing SDK browser, not
an isolated DOM/link witness or a host bridge. This directory establishes
an isolated native dependency stage using already qualified Dunit packages;
no full upstream WPE build is claimed here.

The initial stage has 52 native archives and 1,133 files. 25 static pkg-config
modules resolve exclusively within that stage. WebP mux was restored
byte-identically to the previously qualified source recipe; native libwpe and
libxslt/libexslt are included. The actual upstream configuration still
requires the missing Tasn1 package; the stage makes no substitution for
that dependency and does not change mandatory checks. No full configuration
or build graph was produced.

The old target compiler produced static executables and many absolute
32-bit relocations. The new shared toolchain uses the native Dunit loader,
actual direct LLVM lld and shared C++ runtime. A CMake-generated C++ DSO/PIE
link verified actual ELF metadata. The `shared-toolchain` subdirectory
contains its sources, replay and proof, not binaries.

The PIC dependency stage is constructed by explicit archive replacements,
using authentic source builds. `pic-replacements.json` reports 21
replacement archives with fingerprints and metadata checks. There are no
new individual guest tests, and compile-only PIC results are not runtime
qualification. The existing native C++ shared runtime package has been
staged separately (`guest-runtime-manifest.json`). The core WPE PIC
inventory still requires completion of the native ICU archives; actual
HTTPS also requires the authentic TLS provider/runtime dependency assembly.

The complete browser build is prioritized before further component
runtime tests. The stage and configuration manifests record the remaining
requirements without claiming Google, whole-engine linkage, or a runnable
browser. See `manifest.json`, `pkgconfig-proof.json`, `pic-inventory.json`,
`pic-closure.json` and the associated source recipes for exact provenance.

## Final independent assembly and whole configure boundary

The full independent stage now contains 25 PIC replacement archives, including
ICU common/i18n and OpenSSL; the complete upstream ICU data is unchanged.
Native shared WOFF2/Brotli decoder libraries and the actual existing PIC
GIO OpenSSL backend are staged, with source-only registration integration
prepared separately. See `pic-replacements-final.json`, `own-pic-proof.json`
and `woff2-overlay.json`. Metadata finds no remaining selected absolute32
relocations among the known core archive candidates (the shared C++ runtime
is the actual replacement for the three old static C++ archives). This does
not certify every possible shared link or target runtime.

Fresh actual upstream WPE CMake configuration with the corrected shared
compiler driver detects native libc++, libatomic-backed atomics and standard
filesystem, then finds authentic GLib, HarfBuzz, ICU, JPEG, Epoxy, LibGcrypt
and Soup3. It ends at the mandatory Tasn1_LIBRARY requirement; no Ninja build
graph was generated. See `full-configure-proof.json`. No feature probe was
forced and no mandatory package substituted.

## Add the qualified Tasn1 package to a selected prefix

The historical stage and PIC replacement scripts deliberately refused Tasn1
while it was unqualified. Keep that evidence immutable. The existing
Dunit-PB `libtasn1` 4.21.0 recipe and native receipt (`c8207c8`) now provide
an exact qualified archive, header, pkg-config metadata and license set. The
current musl `ecf96b8` rebuild produced those same five file identities.

Use the separate extension on a selected native prefix that does not contain
Tasn1. The declared resume root must contain both input stages and the new
output's parent. It copies selected files, including valid internal per-file
links, to a new regular-file prefix; it checks all five package digests and
refuses outside-root links, extra package artifacts, duplicate Tasn1 or an
existing output. The original prefix and historical receipts stay unchanged.

```sh
python3 add-qualified-tasn1.py "$RESUME_ROOT" "$BASE_PREFIX" \
  "$TASN1_STAGE" "$FRESH_PREFIX"
python3 test-add-qualified-tasn1.py "$RESUME_ROOT" "$BASE_PREFIX" "$TASN1_STAGE"
```

A fresh 2026-12-31 bounded replay used an authentic native zlib-only base
and the rebuilt receipt-matching Tasn1 stage, not the unavailable historical
full dependency prefix. The extension's exact identities, repeat, duplicate,
tamper, root escape and overwrite gates passed. The existing
`../tasn1-integration/replay.sh` then passed its real target-only original
WPE finder, both static link routes and whole-archive PIC link against the
extended prefix (assembly log SHA256
`7984acc269d49f53bd21ef8b3b2c3408675886fc63c2a886178092b82edc7d7b`, finder log
SHA256 `5d47d67a7569e2d96331ff014bc9e02d013cc87ad65f7f0396ccf8f6d3f20058`).
This qualifies the extension and the selected dependency;
it does **not** establish a complete WPE dependency prefix, top-level build,
shared runtime or browser page. Apply the same separate extension to the
fully reconstructed PIC dependency stage before retrying the full configure.
