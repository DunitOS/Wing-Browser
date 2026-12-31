# Dunit Skia portable UNIX platform selection

The actual native WPE graph compiled Skia until `SkSemaphore.cpp:13` tried
including Apple `<dispatch/dispatch.h>`. This was a real compiler fatal,
not missing native dispatch: upstream `SkFeatures.h` classified the unknown
Dunit compiler target as `SK_BUILD_FOR_MAC` via its default fall-through.
The exact native macro probe still had `__DUNIT__=1`, not Apple or Linux.

The narrow existing-source correction adds `defined(__DUNIT__)` to Skia's
existing portable `SK_BUILD_FOR_UNIX` feature-category branch. It does not
change target identity or define `__linux__`, `__unix__`, `__APPLE__`, Mac or
iOS. This is consistent with the earlier native Skia CPU recipe's explicit
package-local `SK_BUILD_FOR_UNIX` option. Native target preprocessing after
the patch shows UNIX category, no Mac/iOS/Apple/Linux identity. Actual
`SkSemaphore.cpp.o` compiles as x86-64 ET_REL with genuine sem_init,
sem_wait, sem_post, sem_destroy imports and no Apple dispatch imports.
The other direct UNIX-category users are actual native malloc headers and
Vulkan code excluded from this selected graph. No GPU/hardware claim.

Dunit musl sem_init/post update actual atomic state; sem_wait goes through
sem_timedwait and native Dunit futex wait/wake, and the unchanged upstream
sem_destroy needs no kernel object destruction for its userspace state.
No semaphore or dispatch stubs were introduced. Actual Ninja dependency
records showed all 211 previously built Skia objects depend on the corrected
header; all 211 are scheduled to recompile in the 839 compile / 1 archive
Skia dry-run. At a later actual build inventory checkpoint none of the
existing Skia object files predated the corrected feature header. Do not
retain incorrectly Mac-classified object bytes as an accepted native
package. Whole Skia/WPE compilation is not complete at this cutoff.

## Exact target object and bounded semaphore witness

Use the previously configured genuine modern visual candidate source/build
and target-only environment from its README. Before applying the patch:

```sh
(cd "$SOURCE"; printf '%s\n' \
 'd20d246f13400fe5a0e9f335611d825f936fa469e043e967849db673476196d1  Source/ThirdParty/skia/include/private/SkFeatures.h' | sha256sum -c -)
patch -d "$SOURCE" -p1 --fuzz=0 --batch --forward < "$P/skia-dunit-unix-selection.patch"
ninja -C "$BUILD" -j1 Source/ThirdParty/skia/CMakeFiles/Skia.dir/src/core/SkSemaphore.cpp.o
# Rebuild the actual dependent graph; do not keep wrong-Mac objects.
ninja -C "$BUILD" -j3 Skia
```

The real bounded witness uses the actual patched target object and same
configured CMake compile flags, two native pthread workers, zero-count
SkSemaphore gate, real signal(2), try_wait and both joins. The strict native
linker correctly rejected the actual object outside the declared isolated
witness input root; stage a byte-verified regular copy instead of weakening
that guard. The native PIE needs the canonical Dunit loader and current
qualified shared C++ DSOs + native libc. Its exact bytes and six-file guest
overlay were independently reproduced in a second fresh native witness
build root; all six ELF host validation checks passed. Actual separate native
QEMU guest acceptance also passed (below). Replay:

```sh
source "$SDK/env.sh"
python3 "$P/replay-skia-native-semaphore-witness.py" "$R" "$BUILD" \
  "$SDK/skia-native-semaphore-witness-replay"
```

The replay uses the genuine `compile_commands.json` entry, replacing only
source/output/dependency-file paths. It refuses differing actual object/
ELF identities, copies genuine current loader/runtime DSOs into the isolated
overlay, and executes the official host-side dynamic ELF checker. It never
runs the target on the host. For a guest test use that exact overlay and
`skia-native-semaphore-markers.json` with the official Dunit native QEMU
harness. Required result includes exact SKIA_SEMAPHORE_NATIVE_PASS marker,
guest exit 0 and clean handles/no panic or fault. The actual native QEMU
fixture passed on the stock terminal image: two real worker TIDs 3/4
ready, both exit 0 and joined kind=0 code=0, exact marker
`SKIA_SEMAPHORE_NATIVE_PASS trywait=count workers=2 wakes=2 joined=2`,
program exit0, clean VFS, no missing/forbidden markers. Trusted VirtIO
entropy; NIC none. All six embedded native overlay files and stock
kernel were independently byte-matched. The actual serial retains two
unsupported `__NR_brk=1145307140` diagnostics and one unsupported
`__NR_membarrier=1145307437` diagnostic; neither syscall is claimed
supported and no kernel ABI change/fake success was made. This is native
semaphore/pthread runtime evidence only, not a graphics, process cohort,
full WPE or real website screenshot qualification.

Actual harness shape (the receipt records raw command/log, kernel,
initrd, ISO and artifact digests):

```sh
python3 tools/qemu_test.py --build --image-profile minimal \
  --config limine_sdk_terminal.conf --initrd-overlay "$OVERLAY" \
  --markers-file "$MARKERS" --accel tcg --cpus 2 --mem 1G \
  --qmp-transport stdio --qemu-arg=-L --qemu-arg="$FIRMWARE" \
  --qemu-arg=-cpu --qemu-arg=max --qemu-arg=-nic --qemu-arg=none \
  --boot-timeout 180 --timeout 360 --cmd-timeout 120 \
  --post-boot-delay 3 --settle 4 --workdir "$HARNESS_WORKDIR"
```

Larger actual native Skia/WebKit prerequisite compilation continues; no
engine linkage is claimed.
