# GIO native private packet pair
DunitOS ABI 121 creates an unnamed private pair of nonblocking sequenced
packet descriptors. This witness calls the native musl socketpair adapter
with exactly AF_UNIX, SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK and protocol 0,
then launches an ordinary child through the genuine GLib GSubprocessLauncher
with the same INHERIT_FDS and take_fd(source,source) pattern used by WebKit
ProcessLauncherGLib. The child verifies two unselected descriptors are not
inherited and reads/writes one exact private packet; the parent verifies
readiness, payload, EOF, child exit and clean descriptor cleanup.
This does not qualify GSocket adoption, sendmsg/recvmsg, SCM_RIGHTS, shared
memory transfers, or full WebKit IPC. No ambient peer PID or network access.

Reproduce in the established native build workspace, with the exact source
files from dunit-musl master cc0df27dd31116d032ea85ba985156f83cda8694
(src/network/socketpair.c and src/process/posix_spawn.c) placed beside
build-object.py and build-integration.sh. The latter builds the two target
objects using the configured native musl build flags (no shared sysroot
modifications) and links the genuine native target GLib and GIO. Use kernel
DunitOS ff6c1908a5ad69076616ced9347ddf322cc22382 and the normal isolated
terminal fixture with 256 MiB QEMU, NIC disabled, markers.json.
