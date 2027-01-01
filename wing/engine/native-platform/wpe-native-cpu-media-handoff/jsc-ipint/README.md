# x86-64 native JSCOnly / IPInt

**Standalone bounds-checked interpreter: six controls passed in a real
offline DunitOS guest. Wing integration and shared-memory refusal are not
qualified.** This does not change the default CPU-media/browser build.

## Reproduce the standalone link

Start from the independent WPE 2.54.5 visual lineage, with the JSC/IPInt and
ELF inline-assembly adapters in this directory already applied. The resulting
39,135-entry canonical tree must be
`675182b506439ddf281441b2c7389ea6dbf2f867f64724ba8bfa7256be6d3c5c`.
Do not reuse C-loop or Wasm-disabled build objects. In the previous build,
thin index `97fe0547…` alone was not a complete link.

The first complete native link here had one undefined symbol:
`WTF::MemoryPressureHandler::holdOffTimerFired()`. Select the existing
Unix pressure handler for Dunit, matching the WPE port, without replacing
it or changing OS contracts. From the directory holding this README:

```sh
f="$WPE_SOURCE/Source/WTF/wtf/PlatformJSCOnly.cmake"
set -eu
echo "b12832bc3368bf59afca5fff7d776d760c149e72bdebb27afccb105c8a1f862f  $f" | sha256sum -c -
patch -d "$WPE_SOURCE" --batch --forward --fuzz=0 -p1 < jsc-only-dunit-native-pressure.patch
echo "3190c22ab377bf75fc273840bd80869165e4a4465e33e04290834e2d21f2d495  $f" | sha256sum -c -
```

The corrected full tree is
`2e6affccc509433cafe9a676c140fe6838f1f06c22d4aad527c9a24c7b49a545`.
Use the independent Dunit native toolchain, explicit ICU/native prefix,
`PORT=JSCOnly`, static JSC, generic event loop, `ENABLE_C_LOOP=OFF`,
`ENABLE_WEBASSEMBLY=ON`, and all JIT/DFG/FTL/BBQ/OMG tiers off. After
configuration, build `JavaScriptCore` and `JavaScriptCoreJIT` in the same
fresh tree. The latter target provides 53 distinct upstream objects even
with JIT disabled. Run the unmodified `./link-witness.sh` with the selected
target drivers and prefix. It checks the generated `bin/jsc` link closure.
Do not link against a stale thin index, host library, or manually chosen
substitute object.

## Guest acceptance and limits

Pack the resulting standalone static ELF in the stock Minimal initrd as
`/app/jsc-ipint-witness`. Audit both ISO and ESP copies of kernel and initrd.
Use the official `tools/qemu_test.py` with `ordinary-guest-markers.json`,
TCG, 1 GiB RAM, 2 vCPUs, no NIC and trusted entropy. The options dump must
show IPInt enabled; JIT, all its tiers, fast memory and fault-signal handling
disabled. The recorded run passed ordinary JS, valid/invalid Wasm validation,
import/arithmetic, checked bounds trap, memory growth, and recovery. Guest
exit 0; VFS clean. The serial still reports three unsupported syscall
diagnostics (see receipt); this is not a clean general-purpose platform audit.

A separate guest using the same engine and a different ELF **failed** the
stricter shared-constructor control. With
`new WebAssembly.Memory({initial:1, maximum:2, shared:true})`, it returned
an ordinary ArrayBuffer instead of throwing TypeError. The nonshared
control passed; the witness exited 3 before recovery; VFS was clean.
Sharing was not enabled. The pinned WebKit constructor skips the shared
member when fault handling is off. The
[threads JS API](https://webassembly.github.io/threads/js-api/#dom-memory-memory)
requires TypeError for a missing maximum, not for this descriptor with a
maximum. Explicit refusal remains an open product-contract question. Do
not mark the refusal test passed, or present the standalone results as Wing,
YouTube, threads or full Wasm conformance.

`native-bounds-proof.json` records the source, ELF, strict option dump,
image, ordered markers and serial hashes for independent checks. A future
opt-in CPU-media WPE + IPInt profile must regenerate all role objects and
test ordinary Wasm in the real WebProcess with genuine frame presentation.
