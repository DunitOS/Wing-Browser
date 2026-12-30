# Native GIO WebKit-style child launch integration

The DunitOS kernel and musl now implement the explicitly opted-in,
child-only POSIX signal defaults and mask contract. These witnesses exercise
the new implementation using the real target GIO archive and the actual
updated musl posix_spawn object. The first pair checks signal dispositions
and calling-thread masks across the native kernel/libc boundary. The
subprocess launcher uses the existing upstream WebKit-style launch flag
and waits for an ordinary child to exit. The third pair uses the real
GSubprocessLauncher take_fd API to pass a single owned pipe write endpoint,
with the other endpoint marked close-on-exec. The child confirms that the
read end is absent, writes a fixed local message and exits; the parent
reads the exact message and EOF.

No new permission, descriptor policy, network grant or external traffic
is introduced, and no existing unsupported spawn attribute is ignored.
The guest tests use BIOS QEMU 256 MiB with NIC disabled. All three native
lanes completed with exit zero and clean VFS. The GIO child-watch path still
emits a compatibility syscall probe, and AT_RANDOM is compatibility-only.
These tests do not qualify Unix socketpair/SCM_RIGHTS, shared-memory
attachments, actual WebKit WebProcess or NetworkProcess, WebCore, HTTPS
or any webpage.

Use the published updated DunitOS kernel and matching musl source; build
the exact changed posix_spawn object as described in the companion
spawn-signal-libc witness. Use build.sh with existing native target
dependency archives, then ordinary local terminal fixtures with the
respective pair of executable files, the marker profiles and NIC disabled.
