# JavaScriptCore 2.54.5: native interpreter witness

Actual upstream JavaScriptCore, built for `x86_64-unknown-dunit` using clang 23.1.5, the Dunit musl SDK and the localized native C++ runtime. The build used the upstream `JSCOnly` port and its C-loop interpreter (JIT, DFG, FTL and WebAssembly off). The upstream source tarball SHA-256 and exact native artifacts are recorded in `proof.json`. The port-selector, entropy and stdio patches are included here; apply the sibling `memory-telemetry/wpe-2.54.5-dunit-memory-telemetry.patch` as well. No kernel changes were needed for this witness.

## Build and qualification

- Configure with `configure-profile.txt` and the real Dunit target SDK. The native dependencies are ICU 79.1 common/i18n and genuine compiler-rt libatomic; see [Dunit-PB](https://github.com/DunitOS/Dunit-PB/commit/f5370129a31d59c7894e5ee008ac82d5daaaa822). Supply host Perl, Python and Ruby generators, not host target libraries.
- Build the CMake `JavaScriptCore` and `JavaScriptCoreJIT` targets. The latter is an upstream object-library name; its 53 object files are required by the configured **interpreter**, not a claim that JIT is enabled. `ninja` reported no remaining work on these two targets.
- Compile `witness.c` against the generated JavaScriptCore public C API headers. Link the witness with the 53 upstream object files, `libJavaScriptCore.a`, `libWTF.a`, `libbmalloc.a`, native ICU i18n/common, the reduced test-only ICU data archive, native libatomic, libc++/libc++abi/libunwind, musl CRT/libc and compiler builtins. The final native static executable used `--gc-sections --icf=safe --strip-all`; no host target archives or fake JavaScript implementation.
- Boot the original Dunit release kernel from commit `734d401529847a450d260bd95e20eb71a627680f` in ordinary terminal mode with the witness installed as `/app/jsc-witness-size`. Run `exec /app/jsc-witness-size` using the existing QEMU harness and `markers.json` (trusted VirtIO entropy fixture). Both 512 MiB and 256 MiB guest RAM runs passed all four JavaScript checks, process return 0 and clean VFS, with no forbidden markers.

The 19,424,984-byte ELF was accepted by the **existing ordinary application launch path**. The kernel's separate in-place exec and RAM-backed file growth constraints remain unchanged. This test does not qualify those paths or imply that arbitrarily large allocations are safe. The 256 MiB result is for this interpreter witness, not a minimum requirement for a full browser or all of DunitOS.

## Scope

This qualifies arithmetic, array mapping/JSON, regular expression and closure execution through actual native JavaScriptCore C API. The reduced ICU data is only a local test fixture; it is not complete browser locale data. There is no native WebCore/WPE page rendering, public HTTPS, JIT, WebAssembly, GPU or media qualification. At the time of this witness, full WPE configuration stopped at mandatory libtasn1 discovery. The separate [Tasn1 integration witness](../tasn1-integration/README.md) now qualifies target-only finder and linkage; full WPE configuration and execution remain unqualified. Wing's existing host-engine bridge has not been removed or presented as native.

## Local replay entry point

`replay.sh` consumes local source and SDK artifacts; it never downloads or installs a dependency. The four stages can be run separately, including linking against a previously built JSC tree. Run it with Bash from any directory. The supplied toolchain must be the native Dunit x86-64 C/C++ toolchain (strict musl CRT/sysroot, localized libc++, compiler builtins and native ABI headers from the qualified kernel); a generic Linux CMake toolchain is not equivalent.

```sh
# Point these variables at the local, pinned source and native SDK.
export JSC_WORK=/path/to/new-build-workspace
export JSC_TARBALL=/path/to/wpewebkit-2.54.5.tar.xz
export JSC_TOOLCHAIN=/path/to/dunit-target.cmake
export JSC_ICU_PREFIX=/path/to/native/icu/prefix
export JSC_ATOMIC=/path/to/native/libatomic.a
export JSC_RUBY=/path/to/host/ruby    # optional if Ruby is on PATH
bash replay.sh configure
export JSC_BUILD="$JSC_WORK/build"
JSC_JOBS=4 bash replay.sh build

export JSC_OUTPUT=/path/to/new-output
export JSC_TARGET_CC=/path/to/dunit-target-cc
export JSC_TARGET_CXX=/path/to/dunit-target-cxx
export JSC_REDUCED_ICU=/path/to/native/test-only/libicudata.a
export JSC_MUSL_LIB=/path/to/dunit-musl/lib
bash replay.sh link

# Use the ordinary local Dunit terminal fixture and its existing harness.
export JSC_KERNEL=/path/to/verified/kernel.elf
export JSC_STOCK=/path/to/local/root-archive.bin
export JSC_TEMPLATE=/path/to/local/limine-iso-template
export JSC_ISO_BUILDER=/path/to/local/make_test_iso.py
export JSC_QEMU_HARNESS=/path/to/dunit-os/tools/qemu_test.py
export JSC_QEMU_DATA=/path/to/local/qemu-data
JSC_RAM_MIB=256 bash replay.sh qemu
JSC_RAM_MIB=512 bash replay.sh qemu
```

The configure stage checks the upstream tarball digest, applies the four source patches without fuzz, and verifies the effective feature profile and target metadata. The link stage explicitly compiles the witness with `-O2`, selects exactly 53 existing interpreter objects in sorted order, and checks the resulting x86-64 static ELF. The documented output directories must be new, and QEMU runs do not overwrite existing test runs. A replay may use an existing build tree; that only validates relinking and execution, not independent source recompilation. No package is declared fully installed or browser-ready by this script.

Replay qualification is recorded in `replay-proof.json`: fresh source extraction, exact patch application, CMake generation, effective configuration checks and a byte-identical link from existing native objects succeeded. The existing build targets had no remaining work. One 256 MiB QEMU native run passed all required markers; a second run timed out before the arithmetic marker while parallel work was running. The cleanly configured tree was not fully rebuilt, so independent clean compilation is not claimed.
