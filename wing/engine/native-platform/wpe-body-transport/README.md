# Selected native Dunit WebKit out-of-line encoded body transport

Source candidate and bounded transport witness, not a full engine/browser
runtime. Upstream WPE WebKit 2.54.5 source release SHA-256
`f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c`.
Genuine current x86-64 native Dunit musl SDK `ecf96b8b191b2ce741bdaa476242c57d4c31b1b2`,
Clang/LLD 23.1.5, selected real WPEPlatform CPU visual CMake graph, prior
verified inline and CPU frame candidate Wing `dc5db535eb3fd37698c66704ff314fff92412b5d`,
real portable Skia UNIX category Wing `a608572de3208031ebc7b0ef394170cb31558f22`.
No kernel, native ABI, rights, generic FD transfer or shared SDK changes.
No host fallback or stub shared memory. Not an engine link or page proof.

## Why a real body transport is necessary

Upstream `UnixMessage::setBodyOutOfLine()` creates writable shared memory,
then a read-only reusable handle and arbitrary ancillary descriptor. This is
not Dunit's existing sealed immutable snapshot/private LocalPacket ABI.
Prior inline code explicitly accepted canonical no-attachment `MessageInfo`
complete packets up to 4096 bytes; the real browser may have larger encoded
startup messages. Do not truncate, fake a startup reply, replace mutable
shared memory with an invalid sealed alias, broaden SCM_RIGHTS or weaken the
kernel. This candidate replaces **only the transport of the actual encoded
attachment-free body** of those selected WebKit connections. It preserves
original serialized message, flags, generated message name, sync semantics,
destination and body bytes. Non-body/null/generic attachments are still
unsupported outside the separately admitted CPU frame protocol. Actual
startup must measure such messages and fail explicitly if uncovered.

## Exact source inputs and policy

Original v1 full-index source patch, 34,872 bytes SHA-256
`fd72ff9e6b5a1e17e3a661a17e85a10f268259982f056b941cbd291e5a2ad0bf`.
Actual downstream no-PCH WebProcessMain compilation exposed a real missing
explicit `TZoneMallocInlines.h` include: prior core PCH indirectly supplied it.
V2 adds that genuine header and checks direct monotonic progress/absolute
state in each read iteration and pump, so continuous inline traffic cannot
starve the same RunLoop timers indefinitely. Exact v1→v2 delta SHA
`e3763679a12fb5fde016d26dff34339593464d8a5f9df4943ffc609e3d0f7fdc`.
Final raw v2 patch 37,180 bytes SHA
`d3cff59c12f488a8a69dda6578de6eb5f4df2b52d6cd6a879c8a912c9b8df5ec`.
Stored `native-body-source.patch` is the equivalent 37,173-byte v2 serialization,
SHA `557ca65bb5711630f39aabd36938c3de85105e84957045a8263114f1b9b66a30`.
Only seven single-space blank unified-diff context prefixes were removed for
nested patch whitespace cleanliness; no source bytes changed. Three paths
only. Fresh exact baseline Git apply --check --whitespace=error-all, apply,
diff--check, byte compare all three postimages to isolated compiled source,
reverse--check all passed.

| Relative WPE source path | Before SHA-256 | After SHA-256 |
|---|---|---|
| `Source/WebKit/Platform/IPC/Connection.h` | `9ff67b96422e2f094b4aed83a6dce3f14f30728d6fbc234078c1e35e1d9fe863` | `ed2e8fc1362f492bb312b49f0d100d331cf49993acd5b3d27bce829f5e29b7f1` |
| `Source/WebKit/Platform/IPC/glib/ConnectionGLib.cpp` | `4e006fbbc9ac455906653c60208e07b50ae6750daa3d010a780e137cf79b1d76` | `736d6c805744cec7108e31f736197f5c258c819b4819466066b4228a20e36623` |
| `Source/WebKit/Platform/IPC/glib/DunitBodyProtocol.h` | new | `4d4891bd11c9c73ab2cc3ee181db365ec03dbe8c3b6d9c7f741693ba7a37aaa4` |

Base is exact corrected CPU frame source (already incorporates existing inline
MessageInfo and frame-specific credit, with genuine Skia/source correction).
Actual `Connection.cpp` unmodified SHA-256
`e9f656c3f65569af895ca0959b2e9b6127df37a048315e9191eff7af275122ba`.
Selected PID1 launcher and bounded trust groundwork are recorded separately
in Wing `277a2e0` and `f8f453b`; they are not activated by this body layer.
**Connection layout changes:** every dependent object, including renderer IPC
owners and generated receivers, must be rebuilt from the merged candidate.
Never link old Connection-layout objects with these selected objects.

The `Connection::enableDunitBodyTransport()` API is opt-in before opening,
under `OS(DUNIT) && ENABLE(DUNIT_CPU_FRAME_TRANSPORT)`, not inferred from peer
traffic or frame role. This source layer does not activate that API on any
connection. The actual selected PID1 supervision/data owner must authorize
only its genuine UI/Web/Net control endpoints and its actual NetworkProcess
selected Web endpoint, and invoke exactly once before opening the respective
Connection. Restrict frame role hooks to selected owner separately; do not
activate on arbitrary process connections. Those owner hooks and their merged
actual compilation are a distinct integration gate. Old unselected inline
behavior stays bounded and the body sender fails closed on unauthorized OOL.

## Exact wire and ownership/credit invariants

- Raw transport magic `DUNBODY!`, a 48-byte canonical little-endian header
  disjoint from native inline `MessageInfo` bodySize. Explicit v1 and type
  Chunk(1)/Ack(2), sync bit, actual generated `MessageName` uint16 at offset
  12, per-direction nonzero serial uint64 at 16, actual destination uint64
  at 24, total/offset/length uint32 at 32/36/40. All reserved bytes zero.
  No bool/struct reinterpretation of untrusted header. Bounds, exact LE
  canonical bytes and reserved/version/type checked before allocation.
- Original ≤4072-body-byte canonical inline route unchanged. Larger
  attachment-free actual Encoder bodies ≤4MiB only, exact chunk length
  <=65,536, contiguous offset, one outstanding sealed copy in the sender.
  Strict serial starting 1, exact increment, no stale/duplicate/out-of-window
  ACK, terminal on wrap/close. No generic/null FD conversion. Private frame
  generated messages explicitly excluded from the raw body protocol.
- One actual ConnectionGLib worker and same read/write monitor. Ordinary
  op2 first; `EOPNOTSUPP` leaves typed immutable packet queued. Prior
  frame credit speculatively reserved before op4; raw-body classification
  cancels that reservation, allows just one temporary body descriptor even
  while a frame Decoder owns its genuinely separate admission. A frame FD
  cannot enter an app Decoder without frame-specific selected-role/credit
  checks. Conservative speculative frame reservation racing terminal UI
  retirement may fail closed for frame lane; no cross-selection authorization.
- Actual sealed descriptor FD_CLOEXEC and logical size queried through
  native SealedBuffer op1. Map real `PROT_READ` immutable bytes, copy into
  bounded local owned body, actual unmap+close checked **before** making
  matching chunk ACK pending. Attachmentless Chunk and attached Ack reject;
  malformed/oversize/stale/wrong identity/ordered offsets, EOF and unexpected
  ordinary app messages interleaved before complete inbound body reject/close.
- Actual Encoder byte identity, message and destination are not synthesized.
  First copied chunk's bounded 64-byte real Decoder prefix validates generated
  message/name/destination/sync. Full actual `Decoder::create` consumes the
  completed byte buffer with the real buffer-deallocator callback and no
  added attachments. Generated message name/destination/sync rechecked. Final
  ACK eligible only after actual `processIncomingMessage` submission, not
  fake readiness or dispatch completion. Sending waits each exact wire ACK,
  retains same FD and state on EAGAIN. Raw ACK bypasses ordinary app FIFO
  (same worker) to avoid full-duplex/nested-sync deadlock; other app messages
  preserve outgoing FIFO until final ACK. One pending raw ACK; release only
  on actual successful matching nonblocking wire-send. Existing pending
  UnixMessage monitor retry pumps raw body/ACK too, never a second writer.
- Aggregate encoded-buffer budget ≤8MiB or 8 live/assembling actual Decoder
  buffers **per selected Connection**. Charge before allocation; actual
  Vector capacity must equal charged size; transfer owned storage to actual
  Decoder and independent thread-safe refcounted budget lease, release only
  after buffer storage cleared. No Connection lifetime cycle or raw callback
  pointer. Receiver final ACK after dispatch submission allows nested sync
  reply progress, but the accumulated encoded storage remains bounded until
  actual deallocation. Excess admission fails closed. This is an encoded
  body-buffer budget only: decoded engine object allocations, ordinary inline
  queues and aggregate across all Connections are not qualified here.
- Independently bounded 30-second progress timeout and 120-second absolute
  per-direction transfer deadline from first begin/admission, not reset by
  successive chunks. Real Connection worker RunLoop timers; direct monotonic
  state checked before every read iteration, raw packet consumption/dispatch
  and pump so the stock continuously refilled inline drain cannot starve
  those callbacks indefinitely while the worker is executing. Not a claim
  about hard deadlines under OS scheduling/thread suspension. Stop timer and
  clear deadline on final wire ACK or close. Teardown timers, active owned
  body/FD, terminal serial states; already submitted Decoder ownership remains
  independently charged until actual storage destruction. No successful replay
  after close.

## Actual selected native source compilation

Real prior WPE configuration exit0, no forced feature/ABI try_compile answers;
actual same CMake graph `build-visual-frame-candidate-07` with corrected native
Skia category (`SkFeatures.h` SHA-256
`0ae53d869416593407db5b321ecbdae1db21d61caf2985fce0fb8e2f4c75ef84`).
No new generated message schema, raw body envelope only. Actual genuine prior
`MessageNames.h` SHA `8f09a92eaf678532ba8cacd374022269a98d3a3a6e95d8e35770ef03e7d63183`,
`AcceleratedBackingStoreMessages.h` SHA `8ba69ab522615c31474498674e8b36699716bb5e712e2cd419bdb0b5b23684b2`,
`AcceleratedSurfaceMessages.h` SHA `139c5b0ef8c2f4ea35c1bb184f8128c1018a2511703fca8ff7f12c3bdcd841a7`.

Exact actual `compile_commands.json` TU origins UnifiedSource-Platform-4.cpp
(ConnectionGLib.cpp) and UnifiedSource-Platform-2.cpp (Connection.cpp), real
`target-cxx --target=x86_64-unknown-dunit`, original actual flags/includes and
corrected source; create isolated full source overlay with only this patch.
Substitute isolated source path in original command, actual individual TU `-c`
and isolated object `-o`, remove only binary PCH argument as in prior selected
compile, retain actual CMake generated textual PCH path-only relocation from
original source to isolated source. Actual compiler depfiles (`-MD -MF`) verify
candidate Connection.h and DunitBodyProtocol.h consumed, old Connection.h
absent from deps. Initial overlay-only include-order attempt correctly failed
on duplicate original headers; full isolated source overlay fixed it. Actual
WebKit TZone allocation contract required real macro/public access, fixed--
no allocator stub. Original v1 two actual compiler return codes 0, preserved historical object
hashes below; then the explicit TZoneMallocInlines header and direct monotonic
deadline changes were merged into the isolated source and both exact actual
TUs independently recompiled from empty object outputs. Final v2 two actual
compiler return codes 0, no old object reused. Genuine complete depfiles
checked v2 source paths; existing inline helper legacy unsafe-buffer
warnings were unchanged.

| Actual TU | Exact target object SHA-256 | Depfile SHA-256 |
|---|---|---|
| `ConnectionGLib.cpp` | `4ef77e3146f6f52cbdc0bd95c547f0d7d07911854f06c1d2ae3ba31fb2155c4e` | `0d0c66b144f7ef9129a873c80939d092d17241ee6b127005ea344d7207c4b3c1` |
| `Connection.cpp` | `f50ccb40810ae44eec76dbb6f3793c78046f05405bba008d7b5a3a81b0ebb929` | `34d170ad0d4330884e59fc533fff7c95119513255b248b2f64fa4607eb9eafe5` |

Real SDK `ld.lld -r ConnectionGLib.cpp.o Connection.cpp.o` combined SHA-256
`c57ac6d0c48d2eee99a61826296a95fffc8eeed2ee23dfdb996b49956cf319ec`, ELF64
x86-64 ET_REL. 99 external general engine/interface symbols remain; no
unresolved new selected private Connection method. Actual unresolved
`IPC::Decoder::create` including the real owned BufferDeallocator overload,
`syscall`, `mmap`, `munmap`, `close`--not replaced. This is selected actual
source compilation+relocatable closure, not a link of complete WebKit or
native guest execution of its new Connection implementation. Historical v1
object SHA `eb8e924e0be5010453b18f8fb7914ab93e0037928d219cad4590c69d2c2298ce`
(ConnectionGLib) / `9b9f778233b775f309717703aae99449cae95dbc7a2af986d31912b60c8bf18c`
(Connection), partial closure `d1217115fa8cad1cb7f02602ae1faa148a129771aaaac5e340a6de5275cbd31a`
are historical only; use v2 corrected objects/inputs above, rebuild full
merged graph rather than reusing any selected partial objects.

Independent actual downstream header self-containment gate also passed: real
unmodified `Source/WebKit/WebProcess/wpe/WebProcessMainWPE.cpp` SHA
`73de755c695bb5b0e276bca8f5a41e3985598d164ad415da91c0443ad4753589`,
actual configured `UnifiedSource-WebProcess-42.cpp` command with individual
TU selection, both binary and textual PCH omitted specifically for the
no-PCH header gate. Real Dunit target object SHA
`442ecbc3fa0da4a3baecd4cd4c8c2d9c79f7372db31ac95948385c6a7a57a4b1`,
exit0, depfile SHA `c89caa0c124d1f8a5e471ccc95965c709d62c32cdac9f98eec221dd374f2d88f`
confirms actual v2 Connection.h, DunitBodyProtocol and genuine
TZoneMallocInlines.h (not the older header). This verifies downstream header
self-containment, not activation/compilation of the separate integrated
selected-owner hooks; their merged source receipt remains separate.

## Host protocol control

Actual shared pure header `DunitBodyProtocol.h`, strict host
`c++ -std=c++20 -Wall -Wextra -Werror -pedantic -I<WPE>/Source/WebKit/Platform/IPC/glib body-protocol-check.cpp -o check; ./check`.
Host exit 0 `NATIVE_BODY_PROTOCOL_HOST_CONTROL_PASS`; source SHA-256
`02ff735df374a77e411656042f3e5edcd2113004ef95325b547ed5f9694f98c5`;
result SHA-256 `f6469a4e9c1e3411e1012a367e92c4b2763ca174d112e5814d898271c500f955`.
Covers lower edge 4073, 64KiB, 64KiB+1, 4MiB, oversize refusal, malformed
reserved/version/type/sync/header length, duplicate/early/wrong ACK and serial,
chunk offsets, exact EAGAIN retention, 8MiB/8 encoded memory budget, terminal
close, bidirectional independent state. This is the actual helper host control,
not execution of WebKit worker or simulated page.

## Native transport witness preparation

`body-native-witness.cpp` SHA-256
`fe5169b8e787593f16b3c8ca1bf19d9dd54a01edd4fccdffc888a6f023e24227` uses the
exact pure protocol header and real existing native syscalls, not WebKit
Encoder/Decoder. Two native processes via real inherited AF_UNIX private pair,
full duplex four bodies sized 4MiB, 1000001, 100003, 4073; exact source-mutation
independent sealed bytes, per-chunk ACKs, forced queue-full EAGAIN and retained
same FD/serial before actual child spawn, malformed sealed wire/attachmentless
chunk/wrong ACK and EOF controls, native elapsed time printed.

Actual current native shared toolchain compiler in explicit static profile:
strict actual target `target-cxx --target=x86_64-unknown-dunit -std=c++20 -O2
-Wall -Wextra -Werror -pedantic -I<WPE>/Source/WebKit/Platform/IPC/glib
-c body-native-witness.cpp -o <declared-native-build-root>/body-native-witness.o`,
then `target-cxx --target=x86_64-unknown-dunit -static <declared-root>/body-native-witness.o -o <overlay>/app/body_transport`.
Use selected genuine SDK/runtime native root and no host search fallback.
The strict link driver correctly rejects `-pedantic` at link; keep it in actual
compile-only stage, not drop that compiler check. Actual object SHA
`bd302b387576bda2f17d01b4ab7e7a5ac319a914cf4bbfa64cc9a63c70ade194`,
ET_EXEC ELF SHA `cf0892cbf33205645a95bdfd0897323cb0b9fe01de1302f4e52fc8091874a8b6`;
independent repeated compile/link byte-identical actual object and ELF;
official `check_userspace_elf.py` passed 4 LOAD, 259 symbols. Frozen strict
`body-native-markers.json` SHA
`73c3bcd41ffbcf770bc4033770ba38b1010691226abfb08d9f8507ef709c3286`.
The sole official native QEMU harness owner tested this exact frozen overlay
and markers successfully; actual result below. Never run this target ELF on host.

## Remaining integration/runtime gates

Actual authorized selected endpoint hooks, combined supervisor and CPU frame
source plus all Connection-layout-dependent real TUs rebuild; full honest
native WebKit/WebCore link with genuine runtime libraries, actual PID1 selected
roles and networking, actual real encoded message sizes/attachments; no fake
startup, no broad handles. Full path must run actual body adapter with genuine
WebKit Encoder/Decoder in native engine and verify large startup request/reply
and malformed/teardown cases. Standalone native fixture only proves kernel
transport+exact shared helper, not actual engine dispatch. Real rendered local
HTML/CSS/JS + actual Wing SDK sink.present, committed URI/input/resize/lifecycle,
public HTTPS/network and media separate. No real WebKit process, browser page,
website, screenshot or YouTube playback is qualified by this candidate.

## Real native guest transport result (current DunitOS)

Official harness TCG, DunitOS `663c1db663d4b955c4b7c6363ceff49fb2a1f8bf`
with unchanged musl gitlink `ecf96b8b191b2ce741bdaa476242c57d4c31b1b2`:

```sh
python3 tools/qemu_test.py --build --image-profile minimal --config limine_minimal.conf \
  --initrd-overlay <frozen-overlay> --markers-file <body-native-markers.json> \
  --accel tcg --cpus 2 --mem 1G --qmp-transport stdio \
  --qemu-arg=-L --qemu-arg=<firmware> --qemu-arg=-nic --qemu-arg=none \
  --boot-timeout 180 --timeout 420 --cmd-timeout 240 \
  --post-boot-delay 3 --settle 4 --workdir <isolated-workdir>
```

Actual ISO SHA-256 `b398d02b9ab88660a854533dafea0a898ced762960b94ce590bc83f1c993b2e0`,
embedded initrd 237223 bytes SHA-256 `a127b3a76941b2ecb1a6b308330a8d2bb89c9675947dfbfd3c8ad378fe30f237`,
extracted `/app/body_transport` EXACT 64656 bytes SHA-256
`cf0892cbf33205645a95bdfd0897323cb0b9fe01de1302f4e52fc8091874a8b6`, extracted
kernel EXACT 4997728 bytes SHA-256
`77d4868ee278825228198bf43b0bd8a1735fb07f1a959fcb6c2a580bd9ebd3af`.
Full serial SHA-256 `bd88b2be16132a0a2000f5b5e48a17dcd79dcb4ef5babe84061d1a84fd217da2`.
Harness exit 0; all required markers, missing=[] forbidden=[]; actual child
and parent process exit0; `[PROCESS-RUN] VFS handles clean`. Stock DWM image
unchanged SHA `18799a20cf87580ba322dedbac5983f1682c7de04353a139a8184231040dc4ba`.
Actual serial markers:

```text
BODY_NATIVE_EAGAIN_PASS full queue retained exact sealed chunk and serial
BODY_NATIVE_DIRECTION_PASS side=0 chunks=18 retries=2 elapsed_ms=397
BODY_NATIVE_DIRECTION_PASS side=1 chunks=65 retries=0 elapsed_ms=390
BODY_NATIVE_CHILD_PASS exact bidirectional immutable body protocol
BODY_NATIVE_MALFORMED_EOF_PASS actual malformed sealed header wrong ACK attachmentless chunk and EOF
BODY_NATIVE_PASS full duplex four bodies max4MiB exact contents and per-chunk ACKs
```

Actual elapsed times support the conservative independent 30s-progress/120s
absolute selected body limits under this small TCG transport fixture; they
are not browser performance, hard scheduling or actual WebKit timer runtime
proof. Four existing unsupported brk syscall-sentinel diagnostics
`1145307140` retained; no faults/panic. The unchanged exact protocol helper
used by both v1 and v2 was the one actually built/run in this standalone native
witness. V2 Connection header/deadline implementation has real target compile
proof above; not executed in this native witness. The publication stores
only source candidate, actual shared helper test source, native fixture source,
strict marker manifest and handoff, not binaries/raw logs/automatic activation.
