# Native WPE private packet creation and GSocket inline transport
The actual upstream WPE WebKit 2.54.5 IPCUtilitiesUnix.cpp function
createPlatformConnection takes the explicit Dunit profile of both private
SOCK_CLOEXEC|SOCK_NONBLOCK endpoints. The same genuine GLib 2.90.3 GSocket
implementation adopts them, validates local socket type/family, sends a
single scatter/gather packet, receives it exactly and observes the second
packet boundary. A GSocket source signals readiness. Unsupported ancillary
transmission returns EOPNOTSUPP with no queued packet; closure returns EOF.
The raw syscall witness checks current local descriptor-only metadata and I/O
on DunitOS, including nonlocal descriptor denial, bounded packet, readiness and
peer lifecycle. Both apps passed ordinary native QEMU at 256 MiB with no NIC.
This is the actual WPE connection creation function and genuine GSocket
inline transport; not full ConnectionGLib, message decoder, attachments,
shared-memory out-of-line bodies, or full browser.

Place these files in an established Dunit native workspace beside
webkit-native-work. Copy the exact src/network/ files from musl master
ecf96b8b191b2ce741bdaa476242c57d4c31b1b2 to the libc/ directory:
socketpair.c, getsockopt.c, getsockname.c, getpeername.c, sendmsg.c,
recvmsg.c, sendto.c, recvfrom.c and dunit_local_packet.h. The build script
links those individual target objects with genuine native archives instead
of modifying the shared sysroot. The only isolated upstream patch sets the
private flags; it requires direct explicit child launch rather than an
ambient platform provider. Run both resulting binaries in a native terminal
fixture with DunitOS 974695f10c6c6fce748b58ec7d8cd9cfe09cb0c1 using markers.json.
