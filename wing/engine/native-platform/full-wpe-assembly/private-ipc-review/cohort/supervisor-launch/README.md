# Selected PID1-supervised launcher candidate (WPE 2.54.5)

Source-only successor to the five existing, independently pinned private
cohort deltas. The owner has authorized the fixed PID1-supervised UI/Web/
Network profile, with TCP/DNS scope only for the actual NetworkProcess.
No public ABI, rights transfer, general descriptor registry, TLS or host
renderer change. This delta is not automatically applied or activated.

## Concrete changes

- Keep the real selected WebProcessProxy/NetworkProcessProxy and their
  existing one-shot guard. Selection requires an explicit supervisor owner
  from trusted UI startup, never a payload, environment lookup, or global
  descriptor registry. When that future startup takes the three fixed
  inherited UI ends (20 = PID1, 21 = real Web, 22 = real Network), the
  client validates actual local sequenced-packet type/family, preserves
  close-on-exec and can prepare only the two actual distinct core IDs.
  Merely validating a descriptor type is **not** authentication; authority
  is the actual sealed PID1 launch. Do not call this from an ordinary UI
  launch with arbitrary existing descriptors.
- The selected launch options carry the same internal owner into the
  genuine ProcessLauncherGLib path. Both actual proxy connect/begin attempts
  are needed before exactly one SELECT (40-byte LE WNGC v1). The canonical
  protocol from the scoped supervisor implementation is copied unchanged
  into the upstream patch. Requests contain core IDs only, no PID, path,
  descriptor, grant, scope or environment authority.
- On the genuine UI main loop, defer completion until the actual proxy has
  stored its actual ProcessLauncher. Poll bounded nonblocking messages with
  a 30-second monotonic limit; require exact STARTED, selected core IDs,
  valid distinct PID1-reported child PIDs, zero status/reserved. Give each
  ordinary launcher callback only that role's initial owned endpoint.
  PID1 STARTED itself is permitted only after both real children are
  spawned and the real NetworkProcess grant ACK is validated by PID1.
- Selected launch failure/cancel/EOF/malformed/duplicate closes the exact
  already-inherited supervisor control and remaining untaken UI ends.
  PID1 owns termination and reaping of its own direct children; the UI
  does not fabricate a GSubprocess for a non-child or invoke kill on a
  received PID. Existing selected proxy retirement defers ordinary
  counterpart cleanup. A selected-but-expired weak observation retains
  sticky selection and cannot silently fall back to ordinary direct spawn.
  Invalid/late ordinary callbacks fail before opening an IPC connection or
  draining queued messages. Nonselected launch remains the original route.
- The selected launcher also refuses unqualified alternate/test/security
  modes (development process prefix, testing JSC/spawn, nonvalid
  injected code, inspector/prewarm/service-worker, lockdown/enhanced
  requests, independently configured bubblewrap, injected-bundle path
  override and external profiling FD). It does not silently drop a
  requested alternate launch policy. Ordinary native policy is not
  widened, and no new process/file authority is added. Both actual
  selected derived Web/Network didFinishLaunching callbacks now
  check whether the base really admitted a connection before treating
  a nonempty identifier as success, so late guard refusal cannot
  advance normal success notifications.
- The UI client does not infer a successful reap from control closure:
  an eventual RETIRED report is auxiliary-child reap only, while the
  receiver UI is still alive. The actual supervisor must separately reap
  the UI. On EOF no positive retirement receipt is assumed.
- Once the launch callbacks have consumed both role endpoints, ordinary
  real control-connection closure and the supervisor's kill/reap policy
  are the authoritative death path; the launch-poll loop is not a second
  process reaper or a general post-launch control dispatcher.

## Reproduction and bounded evidence

From the exact WPE 2.54.5 release, verify/apply all five earlier cohort
patch layers in their documented order, then:

    sha256sum -c <this directory>/launch-base.sha256
    patch --dry-run --fuzz=0 -p1 < <this directory>/pid1-supervisor-launch.patch
    patch --fuzz=0 -p1 < <this directory>/pid1-supervisor-launch.patch

Eight preimages independently checked, all ten paths (eight changes,
two new headers) dry-applied and applied with no fuzz; resulting files
compared identical to the isolated postimages.

The actual new client header is compiled with the existing target native
C++20 driver, warnings as errors. Host test uses real AF_UNIX SOCK_SEQPACKET
pairs, exactly one SELECT, both orders, actual own-FD transfer, two distinct
messages over the exact role ends, failed duplicate take retaining already
transferred ownership, 12 malformed/duplicate STARTED traffic variants,
cancellation, EOF, duplicate begin, and rejected sentinel ID. The fixture
emulates supervisor *protocol replies only* within a unit test; it does not
claim authentic PID1 process creation or network grants. Native socketpair
uses the actual required SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK profile.

    c++ -std=c++20 -O2 -Wall -Wextra -Werror \
      -I<WPE>/Source/WebKit/UIProcess supervisor-client-check.cpp \
      -o supervisor-client-check
    ./supervisor-client-check
    <target-cxx> -std=c++20 -Wall -Wextra -Werror -fsyntax-only \
      -I<WPE>/Source/WebKit/UIProcess supervisor-client-check.cpp
    <target-cxx> -std=c++20 -O2 -Wall -Wextra -Werror -static \
      -I<WPE>/Source/WebKit/UIProcess supervisor-client-check.cpp \
      -o supervisor-client-check.dunit
    python3 <DunitOS>/tools/check_userspace_elf.py supervisor-client-check.dunit

Observed host marker:
WING_SUPERVISOR_CLIENT_PASS: exact select, both orders, actual private pair ownership, malformed/duplicate/EOF/cancel rejected

Earlier v2 native target compile, static link and ELF check passed (4 LOAD, 1646
symbols). Earlier fixture ELF SHA-256:
67d64dfc1ad9963af211e98bad4eb0a6d4272d0f9c05f0822871b566652dd576.
Canonical protocol header SHA-256:
2650de0989586ea73819d0efe0f0f2561f733d763a6cb50a757b567e9e18cbc2.
Earlier v2 native Dunit QEMU Minimal dev overlay, kernel source 18ceff5a:
frozen exact ELF exited 0 with the same full PASS marker, next
[PROCESS-RUN] VFS handles clean; official harness exit 0.
ISO SHA-256 ae74991e3c2e88f64e3a48808acf25b3e7f5e92bf8c3d7a582fe73376b9933a6.
Kernel SHA-256 77d4868ee278825228198bf43b0bd8a1735fb07f1a959fcb6c2a580bd9ebd3af.
Embedded initrd SHA-256 9382c1d5b005efc0f8db06897bc53908125cf37053cc8c5be638c94e57accd61,
extracted actual fixture ELF 427720 bytes exact SHA above.
Full serial SHA-256 604e9738aba95cb486ebe9609302ce4da4478aa5e7459029a2ef1f970e1dc701.
This is the actual native standalone UI client protocol/ownership unit,
not authentic PID1 launch or real WPE.

The final v3 uses fixed std::array packet buffers and compile-time offset
bounds instead of raw pointer arithmetic. Actual Dunit target C++23
new client header passes -Wall -Wextra -Werror -Wunsafe-buffer-usage
and -Wunsafe-buffer-usage-in-libc-call with no suppression.
Host real socketpair fixture passes; actual Dunit target static
fixture ELF 4 LOAD/1647 symbols, SHA-256:
3b6e9bd40724d6af1fe835c8aadeae316246c1de60aac91a4490190a41b366a4.
Exact v3 ELF independently executed in ordinary native QEMU Minimal
developer overlay with full same marker, guest exit 0 and clean VFS.
ISO SHA-256 cadb7a7205532c8535cfb62a1f84d7ab22e3fafa50dccf47e1efa5bc1815532d;
full serial SHA-256 87e91485fcbefdb1f5784f2bc8495ee16d45a15b771962519b15c30a53d6e549.
Not actual PID1 supervisor launch or WPE.

## Blocking integration still required

Actual isolated six-layer upstream WPE CMake configuration succeeded
with the same modern visual-only no-media profile and actual selected
native prefix as the normal graph (CMakeConfigureLog SHA-256
f73e16fae17d1db3d31bacf3f86ec562b2d6b5d02ad182babc2863f4eee50c7a).
Genuine configured cmakeconfig.h SHA-256
cb89477e103096ed406188d04ddd3dffb73e6fe390e9c96aa4bf158d7d59696f;
real upstream generated MessageNames.h SHA-256
23e800ef14adf927f73a7d232912c88dccfb52dfe0d2c4d1b9943bcc1da4ede4.
Actual configured CMake target flags C++23, native target, warnings and
real headers, with only unity/PCH performance layer removed for the
individual ProcessLauncherGLib.cpp source. Actual syntax check and
real native ET_REL object compiled exit0, no final warnings, size
28680, SHA-256 96d463a72f0ff69d0536b0556346669be53b3de653c62b11b3e8e606a279c0a8.
The object defines real launchProcess, finishDunitSelectedLaunch,
cancelDunitSelectedChild, terminateProcess and platformInvalidate.
All four actual modified upstream launch/callback TUs now pass individual
native C++23 syntax and x86-64 ET_REL object compilation (exit 0):

| Actual source | Object bytes | SHA-256 |
|---|---:|---|
| ProcessLauncherGLib.cpp | 28680 | `96d463a72f0ff69d0536b0556346669be53b3de653c62b11b3e8e606a279c0a8` |
| AuxiliaryProcessProxy.cpp | 141768 | `1dd016cd12759794175ec3d9b5e64f9d2ccadce87cf049d7b4a59b1003bad0dc` |
| WebProcessProxy.cpp | 538912 | `958840260d09a8eefc492c6fc11ccf907c2c87150aa8cab773443255ebb48ad5` |
| NetworkProcessProxy.cpp | 877680 | `f15df149a5dc1de239408b5b36d89383b1546f25dfc7dba8592ea85e7ba064ac` |

The other TUs use genuine configured headers and exact upstream CMake
custom generators; no fabricated generated headers. After the first pass,
apply the actual independent Skia Dunit Unix selector (patch SHA-256
`4712db83e740e0d5f33e008c9daf53f1f40c39b5960a98514514a33fa5253242`,
actual postimage `0ae53d869416593407db5b321ecbdae1db21d61caf2985fce0fb8e2f4c75ef84`)
and repeat all four actual TUs. All four syntax and object checks pass
again, byte-identical outputs to the table above. The previous Skia
`TARGET_IPHONE_SIMULATOR` warning is eliminated; only the unchanged stock
NetworkProxy `std::exchange` nodiscard warning remains. The current merged
WTF/renderer/selected startup graph must still compile and link.
Exact sources/config/generator/runner/raw-log digests: `launcher-tu-proof.json`.
No whole engine link, actual WebKit process launch or page runtime exists.

Production authority also requires the actual selected dynamic executable's
entire interpreter/DSO code integrity closure. A sealed /system/libexec
entry alone does not establish that a dynamic NetworkProcess cannot load
mutable /system/lib code before PID1 grants it. The bounded static fixture
does not qualify that production closure. No broad system seal or ABI
change is included or authorized by this source delta.

The trusted explicit native UI startup must obtain the initial owner
once from the fixed sealed PID1 boot entry and call the actual typed
selector. Bind the exact selected store's genuine NetworkProcessProxy
before any lazy network lookup. Actual WebsiteDataStore::setNetworkProcess
already exists, but must be paired with the ordinary addSession(..., Yes)
and propagateSettingUpdates, after NetworkProcessProxy's genuine creation
parameters; do not skip storage/session/cookie initialization. Preserve
WebProcessPool::initializeNewWebProcess and m_processes registration with
the actual selected WebProcess. Start both according to existing
creation/init queues; fail closed if an old worker/prewarmed/other proxy
exists. This candidate intentionally does not activate or add a new public
WebKit application API. Actual Web/Network child startup must validate its
already inherited slot 21 and preserve ordinary argv core identity and own
UI endpoint 20. The actual NetworkProcess must accept the authentic grant
and ACK before STARTED; no fake local ACK or GSubprocess. Complete the
status-only Web↔Network session registration messages using the genuine
existing ownership, cookie, storage and page checks. No generic FD
transfer or independent replacement process.

The real ConnectionGLib message path (including >4KiB ordinary initial
messages, typed sealed attachments, exact generated message schema,
lifecycle, bounds and decoder) and frame transport are further blockers.
The five earlier candidates and this sixth delta are not a complete
WebKit runtime. Full actual engine compilation, trusted PID1 real browser
cohort, native page-load+render/input/resize, strict public HTTPS and
YouTube remain separate mandatory qualifications.
