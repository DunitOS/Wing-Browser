# JavaScriptCore 2.54.5: native interpreter witness

Actual upstream JavaScriptCore, built for `x86_64-unknown-dunit` using clang 23.1.5, the Dunit musl SDK and the localized native C++ runtime. The build used the upstream `JSCOnly` port and its C-loop interpreter (JIT, DFG, FTL and WebAssembly off). The upstream source tarball SHA-256 and exact native artifacts are recorded in `proof.json`. The port-selector, entropy and stdio patches are included here; apply the sibling `memory-telemetry/wpe-2.54.5-dunit-memory-telemetry.patch` as well. No kernel changes were needed for this witness.

## Build and qualification

- Configure with `configure-profile.txt` and the real Dunit target SDK. The native dependencies are ICU 79.1 common/i18n and genuine compiler-rt libatomic; see [Dunit-PB](https://github.com/DunitOS/Dunit-PB/commit/f5370129a31d59c7894e5ee008ac82d5daaaa822). Supply host Perl, Python and Ruby generators, not host target libraries.
- Build the CMake `JavaScriptCore` and `JavaScriptCoreJIT` targets. The latter is an upstream object-library name; its 53 object files are required by the configured **interpreter**, not a claim that JIT is enabled. `ninja` reported no remaining work on these two targets.
- Compile `witness.c` against the generated JavaScriptCore public C API headers. Link the witness with the 53 upstream object files, `libJavaScriptCore.a`, `libWTF.a`, `libbmalloc.a`, native ICU i18n/common, the reduced test-only ICU data archive, native libatomic, libc++/libc++abi/libunwind, musl CRT/libc and compiler builtins. The final native static executable used `--gc-sections --icf=safe --strip-all`; no host target archives or fake JavaScript implementation.
- Boot the original Dunit release kernel from commit `734d401529847a450d260bd95e20eb71a627680f` in ordinary terminal mode with the witness installed as `/app/jsc-witness-size`. Run `exec /app/jsc-witness-size` using the existing QEMU harness and `markers.json` (trusted VirtIO entropy fixture). Both 512 MiB and 256 MiB guest RAM runs passed all four JavaScript checks, process return 0 and clean VFS, with no forbidden markers.

The 19,424,984-byte ELF was accepted by the **existing ordinary application launch path**. The kernel's separate in-place exec and RAM-backed file growth constraints remain unchanged. This test does not qualify those paths or imply that arbitrarily large allocations are safe. The 256 MiB result is for this interpreter witness, not a minimum requirement for a full browser or all of DunitOS.

## Scope

This qualifies arithmetic, array mapping/JSON, regular expression and closure execution through actual native JavaScriptCore C API. The reduced ICU data is only a local test fixture; it is not complete browser locale data. There is no native WebCore/WPE page rendering, public HTTPS, JIT, WebAssembly, GPU or media qualification. Full WPE configuration remains blocked by its mandatory libtasn1 dependency. Wing's existing host-engine bridge has not been removed or presented as native.
