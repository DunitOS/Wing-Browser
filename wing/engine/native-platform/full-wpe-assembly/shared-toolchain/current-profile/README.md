# Explicit current localized native runtime profile

This opt-in lane binds Dunit OS `11dba33a` and its stock musl submodule
`ecf96b8`. It preserves the earlier shared-toolchain proof, strict SDK
profiles and ABI. The standalone-clone musl build is a different byte
lineage (its `version.lo` differs); do not mix libc or the interpreter.
The stock `libc.a` pin is `eb29b923…`; `libc.so` and the loader are identical
`bfdebe88…`. `proof.json` records exact complete target/header/tool pins.

## Why a new candidate

The exact upstream `cxa_guard.cpp.o` rebuilt with this native SDK is
`9f6cd2a5…`, identical to the earlier Wing shared `proof.json` object.
It imports raw `syscall`, not native `gettid`. Dunit's raw Linux-number
`SYS_gettid` remains unsupported (`1145307301`). An earlier kernel/SDK
qualification already demonstrated false recursive-initialization aborts
from that path; current compile-only negative evidence is not a new guest
failure. The earlier unadapted TLS object also rebuilt byte-identically as
`a87c2d14…` and has neither the native destructor provider import nor the
exported TLS wrapper.

Use the existing pinned Dunit OS source adapters: native strong TCB
`gettid()` and actual `__cxa_thread_atexit_impl` forwarding. The producer
checks exact original/adapted source bytes, unchanged provider source,
strong static/dynamic providers and the native stock pair. It privately
copies the historical Wing producer, enabling TLS and companion static
objects for the original dual-mode fixtures. The historical localized
`__config_site` is required by its exact prior SHA, not a copied
self-comparison. No Linux compatibility macros, stub or kernel syscall
changes. Existing global static/shared SDK producer pin gates are not
modified. Both new shared and static archive outputs are separate.

## Reproduction

Prepare verified LLVM 23.1.5 Linux-X64 host tools, official source archive,
CMake 3.31.6, Ninja 1.12.1, Python 3.12, Dunit OS and Dunit-PB checkouts,
the exact stock native SDK built from the pinned submodule, and a new
resume root. Inputs are never downloaded or installed by these scripts.

```sh
python3 current-profile/replay.py "$DUNIT_OS" "$DUNIT_PB" \
  "$STOCK_SYSROOT" "$LLVM_BIN" "$LLVM_SOURCE_ARCHIVE" "$RESUME_ROOT" --check-only
python3 current-profile/replay.py "$DUNIT_OS" "$DUNIT_PB" \
  "$STOCK_SYSROOT" "$LLVM_BIN" "$LLVM_SOURCE_ARCHIVE" "$RESUME_ROOT"
python3 current-profile/verify.py "$DUNIT_OS" "$RESUME_ROOT"
python3 current-profile/prior-objects.py "$DUNIT_OS" "$RESUME_ROOT"
bash current-profile/fixtures.sh "$DUNIT_OS" "$RESUME_ROOT"
```

The producer and verifier reject changed hashes rather than assign any
unmatched input the measured qualification. `fixtures.sh` builds actual
existing Dunit guard, TLS and cross-DSO exception sources and native
CMake real executable ABI/DSO/PIE metadata checks. In a separate developer
Minimal terminal-mode image, stage its exact `current-fixtures/overlay`
including the matched loader and runtime DSOs. Use the existing OS
`tools/qemu_test.py` exclusively. Run each **unchanged** manifest in a fresh
boot of the same image, with the original required and forbidden markers:

- `tools/cpp20_native_guard_markers.json`, followed by
  `tools/verify_cpp20_native_guard_guest.py --manifest ... --result ... --serial ...`;
- `tools/cpp20_native_tls_markers.json`;
- `tools/cpp20_libcxxabi_shared_markers.json`.

The actual observed run in `proof.json` used TCG, BIOS, one vCPU, 1 GiB,
no network, and verified the packed image contains the exact five fixture
executables and seven runtime/fixture libraries. All three original
manifest boots passed; the guard raw oracle confirms distinct live worker
IDs, one initialization and exactly two reads in both static and PIE,
plus the intended isolated recursive-entry SIGABRT. Real thread-local
destructor teardown passed in static and resident DSO modes, and genuine
PIE/DSO cross-boundary exception/RTTI/cleanup/rethrow passed. Each ordinary
parent exited zero and left clean VFS handles. Internal guard contention
wait, general `dlclose` unload, full stock SDK, physical hardware and a
native rendered WPE page remain outside this evidence. Do not describe a
successful configuration or an isolated fixture as browser qualification.
