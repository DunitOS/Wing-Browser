# Native GIO process launcher: actual Dunit compatibility blocker

WebKit's upstream GLib ProcessLauncher uses GSubprocessLauncher, with the
existing POSIX-spawn-friendly launch profile. This source-only diagnostic
checks the actual native GLib/GIO archives and Dunit musl, without modifying
kernel policy, network permissions, process rights or libc.

* The ordinary GIO capture-flags test fails because fork is unavailable.
* The WebKit launch-flags profile (local fixture, no network grant or extra
  descriptors) reaches the spawn path but fails with ENOSYS, rather than
  falling back to an emulated fork.
* The direct native posix_spawn test proves the ordinary child launch and
  wait are supported. A request to reset SIGPIPE through
  POSIX_SPAWN_SETSIGDEF is explicitly rejected with ENOSYS before a child
  is created, matching the native musl source's nonzero-attribute guard.

Do not remove the guard or silently discard the POSIX attributes: the
caller expects signal semantics. The next platform work is a genuine,
bounded child signal-state contract for posix_spawn, with validation of
default dispositions and signal masks; existing permissions must remain
unchanged. This does not claim that WebKit IPC or process launching works.
The separate Unix IPC socket/attachment transport still requires review.

To replay, provide the same native Dunit wrapper and GLib/GIO target
dependency prefix as the previous witnesses. Compile with build.sh.
Use the pinned native terminal fixture, one launcher executable and
gio-child as ordinary /app files, then use the corresponding markers
with QEMU at 256 MiB. Prefer NIC disabled; the first diagnostic had
default NIC configuration but performed no network operations. Subsequent
two used -nic none. A harness success for a blocked lane only confirms
the diagnostic completed, not successful GIO launch.
