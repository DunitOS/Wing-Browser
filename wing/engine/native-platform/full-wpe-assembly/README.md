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
