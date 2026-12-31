# WPE WebKit private-channel integration review (2.54.5)

Source review only. No patch applied, binary built, guest run, or authority
changed. The existing approved capability contract is not sufficient for
unmodified WebKit's full process topology. The local packet and sealed-memory
components remain useful; they are not a full browser transport.

## Verified existing components

Wing main:
- `wing/engine/native-platform/wpe-gsocket-inline/README.md`: actual GSocket
  inline scatter/gather, packet boundaries, readiness/EOF; ancillary data
  intentionally returns EOPNOTSUPP with no message enqueued (prior native test).
- `wing/engine/native-platform/gio-private-packet/README.md`: explicit
  GSubprocessLauncher inheritance of selected private pair endpoints at spawn;
  does not support transfer of additional descriptors afterwards.
- `wing/engine/native-platform/webcore-sealed-sharedmemory/sealed-sharedmemory.patch`
  (Git blob 021598e005abfa308f70c47799097d3177342fd5):
  actual `SharedMemoryHandle::createCopy(ReadOnly)` accepts nonempty <=64 KiB;
  map validates the true kernel logical size, rejects mutable and copy-on-write.
- `private-pipe-ipc` is an earlier two-pipe witness, not a compatible replacement.
- Approved ABI122 permits a private packet with at most one immutable sealed-buffer
  attachment only. Neither arbitrary FDs nor local packet endpoints may be passed.

## Upstream source review

Paths relative to Source/WebKit in exact WPE 2.54.5 tree:

1. `Platform/IPC/glib/ConnectionGLib.cpp:85-108`: adopts a real GSocket and
   reserves packet buffers; `readyReadHandler` (283 onward) drives them using
   GLib readiness; `platformOpen` (342 onward) monitors socket events.
   Existing inline adapter is suitable for the already-inherited private pair.
2. `Platform/IPC/unix/UnixMessage.h:151-164`: stock OOL creates writable
   memory, obtains a read-only handle, then copies the body. The Dunit-specific
   sealed-copy API is the appropriate immutable OOL primitive. It imposes a
   64 KiB maximum, not arbitrarily large body support.
3. `Platform/IPC/glib/ConnectionGLib.cpp:110-244, 249-277, 394-511`: stock
   generic UnixFileDescriptor attachment semantics permit multiple descriptors,
   and decode separately from the OOL body attachment. The strict Dunit contract
   permits only one sealed buffer, not arbitrary descriptor payloads.
   A fail-closed OOL adapter can only be an isolated subset, not a complete
   implementation of this interface.
4. `Shared/AuxiliaryProcess.cpp:140-150` and
   `UIProcess/Launcher/glib/ProcessLauncherGLib.cpp:269-306`: credentials
   exchange is guarded by Linux Flatpak/bubblewrap branches. The ordinary
   native direct-child launch uses the actual GSubprocess PID; no imitation
   credential exchange is necessary. Existing Linux branches should remain intact.

## Mandatory incompatible process flow (not optional GPU/inspector)

- `WebProcess/WebProcess.cpp:1368-1404`: web process synchronously obtains a
  network process connection using WebProcessProxy::GetNetworkProcessConnection.
- `UIProcess/WebProcessProxy.messages.in:36` and
  `UIProcess/WebProcessProxy.cpp:1232-1240`: UI receives the request.
- `UIProcess/Network/NetworkProcessProxy.cpp:348-367`: UI asks network
  process for a freshly constructed connection and replies with it.
- `NetworkProcess/NetworkProcess.messages.in:31`: reply contains
  `optional<IPC::ConnectionHandle>`, not serialized plain bytes.
- `NetworkProcess/NetworkProcess.cpp:406-431`: network process creates pair,
  retains server endpoint, returns client endpoint to UI.
- `Platform/IPC/ConnectionHandle.serialization.in:25-34`:
  Unix transport serializes a `UnixFileDescriptor m_handle`; attachment
  type is declared in `Platform/IPC/Attachment.h:43-58`.
- `WebProcess/Network/NetworkProcessConnectionInfo.serialization.in:24`:
  UI response contains the same handle. In consequence this core connection
  requires endpoint handoff across two already-running processes at least
  once, not just explicit inheritance at initial spawn.

This is why rejecting unsupported generic FDs is necessary but cannot deliver
an actual browser on its own. A sealed byte buffer cannot represent or confer
ownership of a private endpoint. A full integration requires a separately
reviewed, narrowly designed process/bootstrap topology that retains endpoint
ownership and isolation without violating the approved contract. No generic
FD transfer, PID-routing, network grant, fake credentials, or security
configuration change is proposed here. Leave the existing fail-closed
implementation unchanged until that separate design is reviewed. This is a
real runtime prerequisite independent of successful compilation or shared link.

Future design review constraint: if a trusted supervisor is introduced, it
must issue only an already scoped private pair to the exact authorized
participating child, preserve explicit ownership, bounded lifecycle and
revocation, and confer no network authority or generic descriptor transfer.
The supervisor's role must be reviewed before implementation; neither a PID
nor a serialized token alone is authority. Authentication remains grounded
in genuine launch provenance, not fabricated peer credentials.
