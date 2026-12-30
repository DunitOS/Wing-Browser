# Native libsoup / GIO opt-in Dunit socket facade

This source-only witness addresses the earlier local SoupServer failure
`Unable to create socket: Function not implemented` (strict-musl socket
sentinel). Instead of adding new socket syscalls or changing network policy,
it statically links the existing, unmodified
`dunit-os/runtime/dunit-posix-sockets/socket.c` facade as
`libdunit_posix_sockets.a` together with the existing native libsoup 3.8.2
and GIO archives. The link map identifies the actual facade object defining
`socket`, `bind`, `listen`, and the documented grant-selection API. The
witness intentionally passes zero to clear the process-local selection.
It never requests, receives, discovers or selects a network grant.

With no NIC or peer, the routine calls the ordinary IPv4 and IPv6 socket
APIs and verifies EACCES, uses the genuine GIO GSocket constructor and
verifies G_IO_ERROR_PERMISSION_DENIED, and asks the genuine libsoup server to
listen locally, verifying the same denial before any bind or request.
The guest exits zero with all markers and clean VFS state.

To reproduce, use the exact native target compile/link wrappers and archive
tool already used for the native WebKit dependency proofs. Set
`SOCKET_SOURCE` to the pinned existing Dunit runtime source directory,
`SOUP_PREFIX` and `DEPS_PREFIX` to the prepared native system prefixes,
and `OUT_DIR` to an isolated build destination. Run `bash build.sh`.
Use the already verified terminal fixture image template and pinned kernel,
including this built executable as `/app/soup-adapter-no-grant`, then
run the native QEMU test with the markers in `markers.json` and NIC disabled.
The exact kernel, source hashes and observed result are in `proof.json`.

This is a native **link integration and fail-closed proof**, not an authorized
HTTP client, external site or WebKit NetworkProcess test. No network rights,
ABI, kernel, socket facade source, musl runtime or system permission was
changed. The genuine platform still requires an appropriate scoped and
supervised application network contract before making requests. No successful
connection, positive HTTP, DNS, TLS or real webpage is claimed.
