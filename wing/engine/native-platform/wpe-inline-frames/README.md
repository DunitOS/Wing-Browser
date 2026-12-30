# Native upstream MessageInfo inline framing over GSocket
The MessageInfo class is extracted unchanged from WPE WebKit 2.54.5
UnixMessage.h. The restricted inline helper actually sends and receives
its native header and one packet body over genuine GLib GSocket backed by
Dunit ABI121/122. It compares an incoming header to a canonical upstream
MessageInfo before the caller can interpret fields. The trusted local
witness checks two separate exact packets including 4096 bytes total,
nonblocking empty, attachment refusal without enqueuing, and EOF.

The included integration patch is a SOURCE CANDIDATE for ConnectionGLib.cpp:
for Dunit it would select this helper and reject out-of-line or attached
messages, leaving the other platforms unchanged. The full ConnectionGLib
unit was not compiled; generated MessageNames/GeneratedSerializers and
full WebCore were not available. No complete decoder, dispatch, shared
memory transfer, or browser page is qualified by this fixture.
To apply the candidate later, MessageInfo.h belongs in Platform/IPC/unix
and DunitInlineMessage.h in Platform/IPC/glib, then build the full genuine
upstream target. The test only builds the two headers and witness.

Place the fixture beside webkit-native-work. Copy the exact nine
src/network/ files from musl master ecf96b8b191b2ce741bdaa476242c57d4c31b1b2
into libc/: socketpair.c, getsockopt.c, getsockname.c, getpeername.c,
sendmsg.c, recvmsg.c, sendto.c, recvfrom.c, dunit_local_packet.h.
Run build-native.sh using the pinned native GLib/WTF archives, then
inline-frame-witness in an ordinary native QEMU terminal fixture with
DunitOS 083a64a2ab6be2a2fb428a10d27e84cacd823de5, 256 MiB, NIC disabled,
markers.json. Exact hashes and serial results in proof.json.
