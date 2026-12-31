# Native Dunit WPE CPU frame transport — source candidate, not runtime proof

## Scope and pins

Actual WPE WebKit 2.54.5 source release SHA-256
`f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c`.
Current Dunit native SDK with musl `ecf96b8b191b2ce741bdaa476242c57d4c31b1b2`,
Clang/LLD 23.1.5, shared/PIC profile, original target-only dependency prefix
`prefix-modern-candidate-tasn1`. No kernel, syscall, permission, libc or shared
SDK contract changes. No host dependency fallback. No fake raster, WPE buffer,
IPC decoder, generated header or positive result.

The original full-index source-only 16-path candidate serialization, 70,865 bytes,
SHA-256 `a4104ccb942fc367e65d6fa65724b55669ab7356b2b4b7d1ee8746360e7e5031`.
Exact full-index patch preimages and postimages were checked in an independent
scratch Git baseline; `git apply --check --whitespace=error-all`, apply,
`git diff --check`, byte comparison against actual overlay, and reverse check
passed. The stored nested patch is a whitespace-clean equivalent serialization:
70,809 bytes, SHA-256 `a2fe7f57a975554188ed255f44b09c8ddca3e47a9587fcf9b17ecd35cc100994`.
Only 56 empty unified-diff context prefixes (single-space lines) were removed
from the original 70,865-byte patch. The normalized patch independently passed
exact fresh baseline apply/check/whitespace/reverse-check and byte comparison
of all 16 source postimages against both isolated work and compiled overlay.
No actual source bytes differ. Base was the actual supervisor source snapshot with prior established
Dunit adapters and GIO static-init, then existing `wpe-inline-frames` patch and
its two actual headers applied. Pin the prior inline inputs:

| Input | SHA-256 |
|---|---|
| `inline-frame-integration.patch` | `552cafbfa2d71ac466e5398871c8c954dcd457343d440c8e599aef121aeeb455` |
| `patched/MessageInfo.h` | `2bd01023f797195eb77013b1197dfc15478a3a8bee5911159b6b57e16299c664` |
| `patched/DunitInlineMessage.h` | `fbedf4ad200a591ce7cd2396ae28a46f39edbadc2e0a0c9268470bcff22d4a75` |

Later supervisor launch changes are a separate integration/rebuild gate. In
particular its later WebProcessProxy `didFinishLaunching` correction changes
that preimage (see below); this patch adds the role hook in `connectionWillOpen`,
a nonoverlapping hunk. The proof here is of the exact snapshot and patch, not an
uncompiled merger of this and subsequently modified supervisor files. Reject
unexpected preimages; merge intentional nonoverlapping changes then recompile.

This isolated compile used pre-correction Skia `SkFeatures.h` SHA-256
`d20d246f13400fe5a0e9f335611d825f936fa469e043e967849db673476196d1`. The
separate real graph found upstream Skia misclassifying Dunit as Mac and
corrected only Skia's portable UNIX feature category (`skia-dunit-unix-selection.patch`
SHA-256 `4712db83e740e0d5f33e008c9daf53f1f40c39b5960a98514514a33fa5253242`;
corrected header `0ae53d869416593407db5b321ecbdae1db21d61caf2985fce0fb8e2f4c75ef84`).
These old selected object bytes are **not** accepted engine artifacts. The
separately qualified correction is now published in Wing `a608572de3208031ebc7b0ef394170cb31558f22`
under `full-wpe-assembly/modern-visual-candidate/skia-dunit-unix-selection.patch`.
Its genuine merged selected TU recompile is recorded separately below. All
other dependent engine/Skia objects still require rebuild. No target identity
emulation and no Apple dispatch stub.

## Actual implementation and boundaries

- Opt-in `ENABLE_DUNIT_CPU_FRAME_TRANSPORT`, default OFF; selected native
  nonlegacy WPEPlatform profile only. Actual generated WebPreferences and
  WebCore Settings select noncomposited/CPU, and WPE's normally forced GPU
  preferences explicitly remain false in this profile. Unsupported composited,
  GL, reusable mutable ShareableBitmap and generic FD paths fail closed rather
  than fake a picture. No-DRM snapshot path explicitly cannot use the DRM format.
- Actual `NonCompositedFrameRenderer` paints into the locally owned
  `SkSurfaces::Raster` CPU target. The real `AcceleratedSurface` reads pixels
  after rendering (`SkSurface::readPixels` checked), premultiplied BGRA, exact
  `stride = width*4`, dimensions <= 2048, total <= 8 MiB. At most one bounded
  frame transfer in flight, immutable chunks <= 65,536 bytes, no shared writable
  alias. No `ShareableBitmap::allocate` substitute.
- Genuine generated `DunitSHMChunk` with body surface/id/generation/geometry/
  offset/length and exactly one typed sealed attachment. Existing WebProcess
  and UI WebProcessProxy assign explicit producer/client and consumer/server
  roles before opening the same ConnectionGLib. Select exactly one surface per
  authenticated process/Connection before registering the MessageReceiverMap;
  active duplicate numeric IDs (including equal ID) do not replace the real
  owner. UI dispatch checks actual Connection identity and selected surface.
- Only this message may use existing native sealed op3/op4. Ordinary op2
  `EOPNOTSUPP` leaves attachment in the same socket; single Connection worker
  validates selected role/destination, generated message header/body, descriptor
  and logical size. Attachmentless DunitSHMChunk and unrelated attachment types
  reject. No second reader, general FD passing or network-connection loophole.
- Dedicated locked receiver credit reserves admission before op4; untrusted
  extra attached packets reject while the admitted Decoder owns a descriptor.
  Credit is retained through UI map/copy/unmap/close and until exact matching
  ACK is successfully sent by the same worker, not merely enqueued. ACK check,
  nonblocking wire send and release are atomic relative to selection; EAGAIN
  retains credit. Geometry, generation and contiguous offsets are verified.
  A retired surface ID is never reused on the same connection. Retirement with
  pending admission or an admitted descriptor makes frame selection terminal
  for that connection so old queued FD ownership cannot accumulate over new
  surfaces. Between-frame retirement after wire ACK remains reusable.
- Full owned UI buffer becomes immutable GBytes, actual `wpe_buffer_shm_new`
  and real `wpe_view_render_buffer` call. Actual WPE buffer-rendered callback
  yields `DunitSHMPresented`, real release yields `DunitSHMReleased`, and failure
  explicit `DunitSHMRejected` (never fabricated success or legacy FrameDone).
  No remote ResetBuffers abandoning partial generations. Lifecycle/resize is
  UI-owner controlled, existing buffers remain owned until actual release.
  Generic headless rendered signals are not proof that the real Wing SDK sink
  presented a frame. The actual SDK sink.present must still be witnessed.
- Scope is selected surface/connection/generation and geometry, not content
  freshness across same-size navigation or A→B→A resize without owner viewport
  epoch. Do not claim a new navigation's content from stale same-size pixels.

## Evidence: genuine upstream selected configuration and objects

Fresh `PORT=WPE` configure exit 0, real `build.ninja`, upstream genuine
`ENABLE_DUNIT_CPU_FRAME_TRANSPORT=1` in `cmakeconfig.h`, no forced try_compile
answers, no changed static SDK gate. Existing no-media modern WPE visual lane
with genuine bundled SysProf, real GLib, GIO TLS, Tasn1, ICU and dependencies;
explicit no legacy, GStreamer, video/audio, WebGL or GPU. Exact fresh invocation
is the original `configure-modern-wpe-visual-bundled-sysprof.sh` command with
isolated candidate source, fresh build directory and only added feature switch
`-DENABLE_DUNIT_CPU_FRAME_TRANSPORT=ON` relative to the selected configuration.
CMake configure transcript SHA-256 `ac5ae742989a28af06be01e1b1385a11dbb5a0e9aaba173819f427fcc0ea36c6`;
CMakeConfigureLog.yaml SHA-256 `651a3f38343913152fa0c7347f7fd4c739929a7a6ba1509e70957c4a55106005`.

Actual upstream message generator was replayed from its real CMake Ninja custom
command (same complete source input list, isolated source/output). Upstream
Ninja actual header-only prerequisites ran: 5,382 private + 373 public; actual
`webkitwpe-forwarding-headers` and `WPEPlatformGeneratedEnumTypesHeader`
produced needed headers; real upstream generators produced the serialization,
logging, automation and preference headers. No fabricated forwarding/header
contents. Final generated headers (SHA-256):

| File | SHA-256 |
|---|---|
| `MessageNames.h` | `8f09a92eaf678532ba8cacd374022269a98d3a3a6e95d8e35770ef03e7d63183` |
| `AcceleratedBackingStoreMessages.h` | `8ba69ab522615c31474498674e8b36699716bb5e712e2cd419bdb0b5b23684b2` |
| `AcceleratedSurfaceMessages.h` | `139c5b0ef8c2f4ea35c1bb184f8128c1018a2511703fca8ff7f12c3bdcd841a7` |
| `GeneratedSerializers.h` | `a1e13c770ae07de104dbc790691c87871cfd1fc48338b88d781b00bc0e2ba85f` |
| `WebKitLogDefinitions.h` | `3422586fcdcf42c7cf8edaa985db0a1a417334b48d0d5961792109f5971da5ac` |
| `AutomationBackendDispatchers.h` | `7fe3aede4b292520d792e63199f0d2d15abd9f921f6360ad1569be679b67cdc4` |
| `WPEEnumTypes.h` | `b5cf15a69fb5c3b459af1f8922c3a4c01a13d6113c8d56a19f6666d147fedaf0` |
| `WebPreferencesDefinitions.h` | `5db11753b9811701b8deb2b28242e534b0b2fcc625c98626cf707730c78ed3f1` |
| `Settings.cpp` | `0a7596b12acec8b2920a2f50e52af74f2449ccf99bb65a1fd5f4f54644c461b7` |

Bounded actual selected translation-unit compile: `compile_commands.json`
from this real configured graph, actual `target-cxx --target=x86_64-unknown-dunit`,
all upstream includes, defines, actual text `cmake_pch.hxx` forced include and
warning flags. Replace only original unified TU input with the corresponding
actual source/generated receiver, and select isolated output. Remove only the
binary-PCH load because full shared PCH unavailable; keep the exact generated
textual prefix. This is not a full unified graph build. Delete prior object
before compiling, check return code, do not use stale earlier objects. The
exact configured origins and TU replacements (relative to Source/WebKit, `@`
means actual generated DerivedSources/WebKit) were:

| Configured command source | Actual source compiled |
|---|---|
| `UnifiedSource-Platform-4.cpp` | `Platform/IPC/glib/ConnectionGLib.cpp` |
| `UnifiedSource-WebProcess-40.cpp` | `WebProcess/WebPage/CoordinatedGraphics/AcceleratedSurface.cpp` |
| `UnifiedSource-WebProcess-40.cpp` | `WebProcess/WebPage/CoordinatedGraphics/DrawingAreaCoordinatedGraphicsGLib.cpp` |
| `NonCompositedFrameRenderer.cpp` | `WebProcess/WebPage/CoordinatedGraphics/NonCompositedFrameRenderer.cpp` |
| `UnifiedSource-UIProcess-43.cpp` | `UIProcess/wpe/AcceleratedBackingStore.cpp` |
| `UnifiedSource-UIProcess-43.cpp` | `@UIProcess/glib/AcceleratedBackingStoreMessageReceiver.cpp` |
| `UnifiedSource-WebProcess-41.cpp` | `@WebProcess/WebPage/CoordinatedGraphics/AcceleratedSurfaceMessageReceiver.cpp` |
| `UnifiedSource-UIProcess-11.cpp` | `UIProcess/WebProcessProxy.cpp` |
| `UnifiedSource-UIProcess-44.cpp` | `UIProcess/wpe/WebPreferencesWPE.cpp` |
| `UnifiedSource-WebProcess-1.cpp` | `WebProcess/WebProcess.cpp` |

Replay in a fresh actual configured target-only build: select the corresponding
`compile_commands.json` entry from its WebKit target (not another same-named
unified source), use `shlex.split(command)`, replace exact arguments after
`-c` and `-o`, and if `-include-pch` exists remove its four-token
`-Xclang -include-pch -Xclang <binary-pch>` tuple. Keep the actual separate
`-Xclang -include -Xclang <cmake_pch.hxx>` tuple. Execute from the original
command directory with the actual native SDK environment, explicit native
prefix/build/runtime roots, and cleared host include/library search env.
Retain actual compiler error, if any; don't fabricate absent generated files.


### Historical exact selected object results (pre-correction)

All ten final target compiler invocations returned 0. No earlier objects reused.

| Actual selected TU | SHA-256 of target object |
|---|---|
| `ConnectionGLib.cpp` | `7d5f668581d58791ba2c7dcb0194feaf5fee240544855e538f7a44ae67ca0c35` |
| `AcceleratedSurface.cpp` | `85efc667df1eb27cef8da751ba8e3ccb0774c4c25c5f629ab10e7a34ea65506d` |
| `AcceleratedBackingStore.cpp` | `d3a9e3c2a2fb3c1286c241e43f6535ac0c904d7e7311d398501b4951085e90d0` |
| `AcceleratedBackingStoreMessageReceiver.cpp` | `595931a3e9a56ecae028dae23fe53a21aa79fc37982e344e3a4968048810f59e` |
| `AcceleratedSurfaceMessageReceiver.cpp` | `92f5223e67be07e93c9bdb9a5a1cb8f1d5ee45171680529458fd88d05d5587ae` |
| `NonCompositedFrameRenderer.cpp` | `20c2d79ecf5c108e1f5aab49346a464bb973b32a6db68c2de84884668d89493a` |
| `DrawingAreaCoordinatedGraphicsGLib.cpp` | `cc87a2ff3aee07b35f0418878273435513cac6fbda4a49d69bfdc2c083bb0176` |
| `WebPreferencesWPE.cpp` | `f7712557488a94eacc212a719bdd83808b26f15a18529319704d1621760bcc4e` |
| `WebProcess.cpp` | `ef0351d5060e837b4bd0d195b92c11b928648ba8256f4d234d84291a998f739b` |
| `WebProcessProxy.cpp` | `2e45ad20ba10068b5bb260a3ccbeb9fb83a1bc09f7b0175977de23bb95e50e23` |

Using actual SDK `ld.lld -r` (not a final link), the first five transport
objects combine to ELF64 x86-64 ET_REL SHA-256
`bee0c47588370cfa0837c59b1eb0270eeae27618e1b7cb0150e465e5d82413b4`,
202 unresolved general engine externals. Add the actual NonCompositedFrameRenderer
to obtain six-object relocatable SHA-256
`49fd7ccdb5eb98725fb5c897c24ff3918e1b89a8e440f7f07b03fbe1b0d393ea`,
246 general externals. Final all ten combine (in the first five order above,
then renderer, DrawingArea, preferences, WebProcess, WebProcessProxy) as
ELF64 x86-64 ET_REL SHA-256
`b33f312e627059f1f46f4b2539e54b8351f1cde3039e2a9c9c77f8fad1720972`,
750 general externals. `nm -uC` finds none of the new selected transport
methods under `AcceleratedBackingStore::dunit*`, `AcceleratedSurface::dunit*`,
`Connection::{set,select,retire}Dunit*`. Actual unresolved interfaces include
`SkSurfaces::Raster`, `SkSurface::readPixels`, `wpe_buffer_shm_new`,
`wpe_view_render_buffer` and `syscall`, not a substitute renderer.
The remaining undefined engine symbols are explicit: this is only native
selected-source compile and relocatable IPC method closure, not executable,
DSO, final engine link or runtime qualification. These are historical, before
the merged correction and supervisor check below.

## Exact patch preimages

| Relative source path | SHA-256 (before patch) |
|---|---|
| `Source/WTF/Scripts/Preferences/UnifiedWebPreferences.yaml` | `a69f7e0f7aa70a09a63ff8f3dc6df2fd51ebb7dd4059152dc85fa290b9972a30` |
| `Source/WebKit/Platform/IPC/Connection.h` | `752e3a25607443330cc201d1c706b54dce41d040f7827d5fcfd32e52dc49f44f` |
| `Source/WebKit/Platform/IPC/glib/ConnectionGLib.cpp` | `ec6f9154eefe4e029b9eb84a044e5fa7a5d25fa66490fca2017d62af7ce4e15d` |
| `Source/WebKit/Platform/IPC/glib/DunitFrameGeometry.h` | new file |
| `Source/WebKit/UIProcess/WebProcessProxy.cpp` | `4155b695cee071bbcb70d6d61db2d869650769545047134d4952f48abcba7a29` |
| `Source/WebKit/UIProcess/glib/AcceleratedBackingStore.messages.in` | `8f8601f5bf7d4e55e07edf203041c1c220aa078b2c8db593ae0fd3f05515e5ef` |
| `Source/WebKit/UIProcess/wpe/AcceleratedBackingStore.cpp` | `6fe9e196ced414057fe9fa7f5ee939c07bf9a93f8cdc79f1707ca7f1c068eea6` |
| `Source/WebKit/UIProcess/wpe/AcceleratedBackingStore.h` | `1e018e21159d36ed42da9dfbeae2cf4db31f206497feee00a23981d68cae35d4` |
| `Source/WebKit/UIProcess/wpe/WebPreferencesWPE.cpp` | `d298cf7385a9334e9b6e92a12305b7b28413baf3e2769c144a019d52dd43caae` |
| `Source/WebKit/WebProcess/WebPage/CoordinatedGraphics/AcceleratedSurface.cpp` | `fce07dae5243115848df30fae005bef00fa9e148bca68bed48c0d70eb9a01b26` |
| `Source/WebKit/WebProcess/WebPage/CoordinatedGraphics/AcceleratedSurface.h` | `e2a23936a309b81c1fe78280a3c2849ee8f2ece3c71a74935d7390af0280700e` |
| `Source/WebKit/WebProcess/WebPage/CoordinatedGraphics/AcceleratedSurface.messages.in` | `738e780e694bf09085133f18d0644259268485b30202d4f0261c92e879ce518d` |
| `Source/WebKit/WebProcess/WebPage/CoordinatedGraphics/DrawingAreaCoordinatedGraphicsGLib.cpp` | `a648b026cb3bcb4c553e6869d583e9438e0d3797de220e61b3f24b8db2669f03` |
| `Source/WebKit/WebProcess/WebPage/CoordinatedGraphics/NonCompositedFrameRenderer.cpp` | `b06182613a6933448278e64d26421e5d3004dae3d8fd69ef01a5a1b47f7c10b2` |
| `Source/WebKit/WebProcess/WebProcess.cpp` | `958a6def9820f59ac4bdc95d08abca3d9759a22dda13b71450007ac1f56640e5` |
| `Source/cmake/OptionsWPE.cmake` | `ca6eb46eb5d634bd2839752050d2bdf36eb356318e6f78b88f9f1998b74675a3` |

Later supervisor WebProcessProxy preimage `1f3654b97276db7bf2aeb6e678adcb6f4cf732715b8078f62227c3ab1c012efa` includes additional launch termination check, not included in this compile receipt.

## Independent controls and limitations

`frame-layout-check.cpp` uses the exact candidate `DunitFrameGeometry.h`, not a
mock implementation. Host `c++ -std=c++20 -Wall -Wextra -Werror -pedantic
-I<WPE>/Source/WebKit/Platform/IPC/glib frame-layout-check.cpp -o check` and
`./check` exit 0. `EXACT_GEOMETRY_AND_RECEIVER_CREDIT_STATE_CONTROL_PASS`.
Test covers 24 chunks of a 960×400 1,536,000-byte frame, malformed/overflow/
noncontiguous geometry, same-ID active refusal, pre-op4 reservation,
one admitted Decoder, wrong tuple/offset/generation, exact wire release,
stale retire/cancel/ACK, monotonically nonreused surface, terminal retirement
with admission or queued descriptor, and closed state. Host test source
SHA-256 `556a0e4eb844200a182f85833180baa1ab90d0cd62513b1de13812a99fe3f133`;
result SHA-256 `ed6d423b25ce84586e4ba9b0f0491b5c5889e554e91cce1a5f6111cef0cfea6a`.

Separate existing native Dunit fixture qualified two complete 960×400 sealed
frames, real 8 packets queued, ninth EAGAIN, actual native poll, ownership and
exact contents, exit 0 and clean VFS under official QEMU harness. See dunit-os
`2aaad54`, `docs/verification/native-large-frame-transport.md`, and prior
`FRAME-TRANSPORT.md`. Fixture ELF `2175cff519c253b682fc9bba83387e6be58ebea65e6651356a6b414ca7a7c7a7`,
ISO `938d4cb2142b5ba225743501de9055f1db9bfe7cd95148267ca3c2715c0a7470`,
full serial `63e36f492888cd27ecf0ee040cf09c99e2125646b6dae01d21457c58e394b279`.
This native fixture is not the new WebKit source running under QEMU.

No final full WebKit link, no actual WebKit process run, page load, actual
SDK sink.present, screenshot, YouTube, TLS/media runtime or viewport-epoch
freshness claim. The selected profile explicitly excludes media; actual
YouTube playback requires separate genuine media qualification. Resolve any
ordinary over-4KiB startup or generic/null FD packets outside the selected
inline adapter separately; do not broaden typed frame admission or change the
kernel ABI as a workaround. Next: merge with latest supervisor and selected
static NetworkProcess graph, repeat exact target compile/link, launch real
PID1 supervised roles, verify committed URL/title plus actual DOM paint and
real pixel content via WPE/SDK sink.present on local HTML/CSS/JS first,
then genuine real HTTPS and requested page with native networking. Preserve
failure/termination/geometry/credit gates and explicitly test malformed traffic,
resize, teardown, input, and stale navigation before accepting visual output.

## Corrected merged source selected recompile

Preserved historical objects and exact prior changed-source images; then isolated
local copies of only the two additional corrected source files were prepared.
The real Skia patch was verified and applied zero fuzz to original header SHA,
then matched actual produced corrected header and the published Wing patch
above. Latest supervisor WebProcessProxy base SHA `1f3654b97276db7bf2aeb6e678adcb6f4cf732715b8078f62227c3ab1c012efa`
was checked; exact original role-hook hunk applied zero fuzz. Merged
`WebProcessProxy.cpp` SHA-256 `8d072ce2f9d1a229753069c329b27ddc66089a812c75aabf4e57ffb7a9f22b0c`.
Compared with historical frame postimage, the only extra hunk is the genuine
supervisor `didFinishLaunching` callback's `isDunitSelectedCohortProxy()` and
`!hasConnection()` check. All other frame patch postimages byte-identical.

Actual target-cxx `--target=x86_64-unknown-dunit -dM -E -x c++` with exact
corrected SkFeatures header preincluded: `__DUNIT__=1`, `SK_BUILD_FOR_UNIX`,
no `__APPLE__`, `__linux__`, `__unix__`, `SK_BUILD_FOR_MAC` or
`SK_BUILD_FOR_IOS`. Macro output SHA-256
`70db9589847ddfabe852307f79e764aefb7e77e7f4fb4ed734820bee9d1dc1c3`.
Same actual CMake graph, genuine generated message/schema headers unchanged;
all ten selected TUs were independently recompiled from empty object outputs, with
corrected header and merged source rather than historical bytes. All ten
actual target compiler exit codes are 0. No previous object reused. This is a
selected TU recompilation, not full fresh configure or whole engine build.
Host geometry/credit control repeated against exact merged helper header SHA
`37ad978729332098391e23891d48252599b8d4cabe31c8b5daf846e0212d1b16`, exit 0.

| Corrected merged actual selected TU | SHA-256 target object | Comparison to historical independently rebuilt object |
|---|---|---|
| `ConnectionGLib.cpp` | `7d5f668581d58791ba2c7dcb0194feaf5fee240544855e538f7a44ae67ca0c35` | byte-identical |
| `AcceleratedSurface.cpp` | `85efc667df1eb27cef8da751ba8e3ccb0774c4c25c5f629ab10e7a34ea65506d` | byte-identical |
| `AcceleratedBackingStore.cpp` | `d3a9e3c2a2fb3c1286c241e43f6535ac0c904d7e7311d398501b4951085e90d0` | byte-identical |
| `AcceleratedBackingStoreMessageReceiver.cpp` | `595931a3e9a56ecae028dae23fe53a21aa79fc37982e344e3a4968048810f59e` | byte-identical |
| `AcceleratedSurfaceMessageReceiver.cpp` | `92f5223e67be07e93c9bdb9a5a1cb8f1d5ee45171680529458fd88d05d5587ae` | byte-identical |
| `NonCompositedFrameRenderer.cpp` | `20c2d79ecf5c108e1f5aab49346a464bb973b32a6db68c2de84884668d89493a` | byte-identical |
| `DrawingAreaCoordinatedGraphicsGLib.cpp` | `cc87a2ff3aee07b35f0418878273435513cac6fbda4a49d69bfdc2c083bb0176` | byte-identical |
| `WebPreferencesWPE.cpp` | `f7712557488a94eacc212a719bdd83808b26f15a18529319704d1621760bcc4e` | byte-identical |
| `WebProcess.cpp` | `ef0351d5060e837b4bd0d195b92c11b928648ba8256f4d234d84291a998f739b` | byte-identical |
| `WebProcessProxy.cpp` | `0cae0aae7d98d5023d01762ce9eefcbbcf53ec8a90593578250e1295e24eda6e` | changed as expected |

Actual corrected six transport/renderer object `ld.lld -r` is byte-identical
`49fd7ccdb5eb98725fb5c897c24ff3918e1b89a8e440f7f07b03fbe1b0d393ea`,
246 unresolved general engine externals. Actual corrected all-ten native
`ld.lld -r` SHA-256 `ffc10a4013db9342e830a6a9700b00e6f367d3732b455560bc9bc90471f9d8b5`,
ELF64 x86-64 ET_REL, 750 general unresolved engine symbols. Zero unresolved
new selected `AcceleratedBackingStore::dunit*`, `AcceleratedSurface::dunit*`,
`Connection::{set,select,retire}Dunit*`. Real engine references remain,
including `SkSurfaces::Raster`, `SkSurface::readPixels`, `wpe_buffer_shm_new`,
`wpe_view_render_buffer` and native `syscall`. Source patch unchanged; the
corrected Skia and supervisor source inputs were intentionally merged then
recompiled. No actual final WebKit link, process, real browser frame, page,
SDK presentation, website screenshot, visual readiness or YouTube claim.
This publication stores only source candidate, exact host test and handoff;
no automatic activation, binaries or raw logs. Preserve all earlier no-stub,
no-host-fallback and unchanged kernel/ABI constraints during actual integration.
