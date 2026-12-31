# Dunit WTF platform selection after real compile failure

The separate modern visual profile has a real upstream WPE build graph
(`receipt.json`). In that graph the first portable SysProf header error was
fixed at an actual native object gate. The next genuine Ninja failure was
Linux-only `CurrentProcessMemoryStatus.cpp` (unavailable `ProcessMemoryStatus`)
and `HighPriorityThreads.cpp` (Linux-only Thread private interface / `id`).
The actual selected `CMAKE_SYSTEM_NAME` is `Dunit`; making the target pretend
Linux, exposing an invented thread API or adding fake priority success is
not a correction.

`wtf-dunit-os-selection.patch` has four exact upstream source preimages.
It selects only on CMake Dunit: the existing real generic
`MemoryFootprintGeneric.cpp` delegates to already native-patched
`WTF::memoryStatus()`, and the real Unix memory pressure handler is retained
with its actual holdoff/release logic and ordinary POSIX threads. Linux-only
WTF memory/priority sources and public headers are not selected here; all
actual HighPriorityThreads callers are `OS(LINUX)`-guarded. Other platform
branches remain unchanged. Actual periodic monitor is enabled; no fake
pressure notification is produced. The Dunit private holdoff timer is
initialized through the existing timer constructor. The original supported
OS set keeps its notification entry point and Dunit does not advertise it.

The native before/after footprint is conservative caller-owned + borrowed
resident leaf-mapping bytes from existing ProcessMemoryStats v1, not Linux
private RSS, unique resident physical pages or swap. The optional RSS/res+swap
logger honestly reports unavailable under its existing interface rather
than inventing duplicate/zero numbers. No memory policy thresholds or kernel
ABI change. Ordinary POSIX scheduling is unchanged; no RealTimeKit boost or
Dunit scheduler priority capability is claimed.

**Actual gate:** incremental CMake regenerates successfully in the same
build graph, now 2,491 compilation commands. Five affected real x86-64
ET_REL objects compile. A true `ld.lld -r` partial closure of the five
objects defines native footprint/status, pressure-handler response and
thread scheduling methods without unresolved selected footprint or Linux
priority/memory-status symbols (other WTF dependencies remain). Whole
`WTF` OBJECT target completes exit 0, actual final 8/8 compilation actions.
This is not a final WebKit/WPE shared link, process, memory-notification or
runtime proof. Refer to `wtf-dunit-os-selection-proof.json` for exact SHA
and observed failures/commands. Existing `../../memory-telemetry` proof
qualifies its earlier native telemetry fixture only.

Replay in the actual modern visual candidate source and existing configured
build root, retaining the target-only environment specified in its README:

```sh
# SOURCE and BUILD are the previously documented native visual paths.
# P is the modern-visual-candidate source-only receipt directory.
(cd "$SOURCE"; printf '%s\n' \
 '232f27e40950eb87176a34127b20531e7de1043230e1e4bba5e1cb3b62bf7fa5  Source/WTF/wtf/PlatformWPE.cmake' \
 'efe74437c965be8cde2e79ff1f3d017a9b1d8a260c94fab1989feaa75ab86e62  Source/WTF/wtf/MemoryPressureHandler.h' \
 '611e6cd3ad44d02090e39271839243d4c42e5b405c61d253c91beb559cfccd50  Source/WTF/wtf/MemoryPressureHandler.cpp' \
 '16bbd64fdd909a5a0ea1e8e61f34ea2e48672d0d65b127bb388cf4685ae1c8e8  Source/WTF/wtf/unix/MemoryPressureHandlerUnix.cpp' | sha256sum -c -)
patch -d "$SOURCE" -p1 --fuzz=0 --batch --forward < "$P/wtf-dunit-os-selection.patch"
O=Source/WTF/wtf/CMakeFiles/WTF.dir
ninja -C "$BUILD" -j2 \
 "$O/generic/MemoryFootprintGeneric.cpp.o" \
 "$O/unix/MemoryPressureHandlerUnix.cpp.o" \
 "$O/MemoryPressureHandler.cpp.o" "$O/AvailableMemory.cpp.o" \
 "$O/posix/ThreadingPOSIX.cpp.o"
ninja -C "$BUILD" -j3 WTF
```

Continue actual generated prerequisites and the native WebKit/WPE targets
with bounded parallelism. Do not treat the whole WTF object gate or component
telemetry witness as full engine or native Google/YouTube page acceptance.
