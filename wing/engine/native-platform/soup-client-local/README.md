# Native libsoup local HTTP session witness (blocked)

This source-only fixture exercises the actual native libsoup 3.8.2
SoupServer and intended SoupSession public APIs using an isolated guest
with no network interface. It creates a single IPv4 loopback listener
on a kernel-selected port, then would issue one asynchronous HTTP GET
with ordinary GIO and check a known local HTML body, HTTP 200, content
type, and exactly one server invocation. No external URL, network
permission change, TLS setting, alternate transport, or kernel/ABI
change is introduced.

The native executable built and passed static x86-64 ELF verification.
On DunitOS kernel SHA256 727a66de290257591fc9731113889fb308255731cc53627df7d97ab53ab779cd,
QEMU at 256 MiB with NIC disabled, it entered main, but the normal
libsoup local-listener setup failed before any client connection:

    SOUP_LOCAL_LISTEN_ERROR domain=g-io-error-quark code=15 reason=
    Unable to create socket: Function not implemented

The guest recorded unsupported syscall 1145307165, which the pinned
Dunit musl defines as its compatibility sentinel for socket().
The process exited code 2 and cleaned all VFS handles. The harness
passed only the observation markers, not the HTTP functionality.
No client request was sent. No public networking, TLS, WPE or WebCore
capability is qualified. This is an observed limited-contract blocker,
not evidence that libsoup fails in a future separately qualified
network configuration. No alternate means were attempted.

## Reproduce the local build

Use already-qualified target libraries and existing target compiler
wrappers. No source download or new privileges are required. The
script links only the target static libraries. It does not execute
them; use an ordinary, isolated QEMU app fixture as above if permitted
by the applicable environment.
