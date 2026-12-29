# Native WPE/JSC memory telemetry adapter (x86-64)

This isolated source patch targets actual official WPE WebKit 2.54.5, release
archive SHA256 `f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c`.
It is applied to the genuine native Dunit JSCOnly port tree, which defines
`OS(DUNIT)` and uses the native x86-64 Clang/C++23, localized libc++ and Dunit musl.
The patch adds real native memory observation to upstream WTF, no fake
`memoryStatus`, Linux procfs, guessed memory, or disabled memory-pressure checks.
Current kernel contract: [DunitOS 734d401](https://github.com/DunitOS/dunit-os/commit/734d401529847a450d260bd95e20eb71a627680f).
The ABI observes only the process's actual own resident user leaf mappings;
borrowed aliases counted per mapping, inaccessible is a subset. Existing
GetSystemStats supplies actual usable PMM bytes, not a Linux identity claim.

For target compilation include the exact published `dunit/syscall.h` and
`dunit/process_memory.h` from that kernel commit in a private SDK include
prefix before the older target headers. Do not mix host headers or modify
shared SDK artifacts. Apply `wpe-2.54.5-dunit-memory-telemetry.patch` and build
actual `AvailableMemory.cpp` and `generic/MemoryFootprintGeneric.cpp` using the
native WPE/JSC CMake target with the prior Dunit configuration. The actual
native object build completed without warnings. Link `witness.cpp` and those
two objects against the existing qualified Dunit native localized libc++/musl
runtime and run `/app/wtf-memory-native` with the production kernel and the
provided markers. No other WTF functions are emulated.

## Native proof

Actual upstream WTF objects were compiled, linked and run as a native ELF in
QEMU. The true upstream `WTF::availableMemory` equals the actual native system
PMM total, and `WTF::memoryFootprint` increases exactly 8192 after touching two
allocated pages, then returns to baseline after unmap. Guest exited 0, VFS
handles clean, all markers PASS. No kernel changes beyond the already qualified
memory stats contract, no foreign runtime, no JSC expression/webpage claim.

Full JSC and WPE builds remain in progress. This validates only the telemetry
component needed by the engine; it does not qualify its entire memory pressure
policy, JIT, WebCore, HTTPS navigation, or ARM.
