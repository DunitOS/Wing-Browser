# Current selected native PIC POSIX socket facade

This is an additive source-only dependency and native runtime proof for the
selected Wing candidate, not an installed browser or a system-wide socket
provider. It uses the **unmodified** DunitOS facade at
`663c1db663d4b955c4b7c6363ceff49fb2a1f8bf` and the private local packet helper
from its exact musl gitlink `ecf96b8b191b2ce741bdaa476242c57d4c31b1b2`.
The producer checks actual source/header/library/compiler identities. Two
independent clean LLVM 23.1.5 target builds (`-fPIC`, explicit target-only
includes) give byte-identical ordinary archives, one x86-64 ET_REL member
`socket.o`, no R_X86_64_32/R_X86_64_32S relocations, no source changes:

- `libdunit_posix_sockets.a` (31554 bytes), SHA-256
  `d084a83b287e9150adede7ef4a42ea5063c04cdd9c07194d5adccaaf2a6155a5`;
- actual public `dunit/posix-sockets.h`, SHA-256
  `470170ca7882cb31eb63775994136c231009fb01a3b01a3427a16245487fb938`.

The archive is selected before musl in the native link maps and defines the
actual `dunit_socket_use_grant`, `socket`, `getaddrinfo`, `sendmsg` and
`recvmsg`. `selected-role-posix-sockets.cmake` is an explicit opt-in import
helper for the separately qualified `system` prefix. It refuses missing,
redirected-outside-prefix or mismatched inputs and performs no host lookup.
Its metadata-only CMake configure passed; a modified real header was
rejected. For a strict selected role driver with an existing build-root
allowlist, copy only this exact pair (recheck hashes) into its separate
selected build root and reference the archive explicitly. Do not copy it
into the permanent sysroot, historical primary dependency prefix, normal
application link profile, or any unrelated role. Link maps of actual role
DSOs and static executables must verify real archive selection independently.

## Native results

On the exact current OS, official `tools/qemu_test.py` in isolated developer
Minimal images, TCG:

1. NIC disabled: unmodified stock coexistence C witness, scoped static
   probe, and actual qualified dynamic PIE plus real facade-containing DSO
   all executed, each exit 0 and clean VFS handles. All original required
   markers, no forbidden hits. IPv4/IPv6 creation without grant fails
   EACCES; real local packet scatter/gather frame is delivered exactly.
   The stock musl loader and link-time libc DSO are identical.
2. Separate authorized controlled E1000 `--net-socket` peer: the unchanged
   stock `net_socket_posix.c` compiled/link-selected the same Clang PIC
   archive, genuine PID1 grant and child exit 0. Original stock marker
   manifest unchanged. Peer `ok=true`, `errors=[]`, all nine wire stages,
   36 packets, 29 replies, 5000 TCP bytes. UDP gather/scatter/truncation,
   ancillary refusal, TCP partial I/O/EOF and scalar/revocation behaviors
   passed. This focused developer Minimal plus smoke-GUI composition
   deliberately omits unrelated smoke apps; seven pre-init [FAIL] messages
   remain in the full serial and are **not** release/Full qualification.
   The stock DWM release ISO was unchanged.

Both earlier dynamic build problems are retained in the proof. Supplying an
absolute `libc.so` link input first emitted scratch-path DT_NEEDED because
stock musl lacks a SONAME; explicit target-only `-l:libc.so` corrected this.
The first real ET_EXEC shared-app launch then failed: 8 ELF program headers
at 56 bytes each, but PT_PHDR declared 504 instead of the true 448 bytes.
Raw and static probes really passed; the strict local aggregate did not.
No marker or kernel checks were removed. The corrected link uses the existing
native shared SDK profile (`Scrt1.o`, `-pie`, `-z separate-loadable-segments`,
`--eh-frame-hdr`, RELRO/NOW/W^X), with genuinely initialized, inspected and
updated state in `shared-main.c`, not ELF byte surgery. The final PIE has
PT_PHDR=560=10*56 and the DSO 504=9*56, both with four LOAD segments.
The original strict local markers are byte-identical, only PIE/DSO bytes
changed. The existing native SDK PHDR preflight and shared-image metadata
checks, in addition to the generic ELF checker, now pass for the correct
images; shared dependencies are actual local `libc.so` and the intended
probe DSO only, no TEXTREL, RPATH or RUNPATH.

The raw serial retains two `1145307140` diagnostics in the corrected local
run and two in the authorized run (current musl `__NR_brk` unsupported
sentinel returning ENOSYS; allocator fallback). AT_RANDOM is explicitly
compatibility-only in all three boots. This is not a trusted entropy/crypto,
TLS, public network, whole WPE, privileged dynamic role, or browser proof.
It neither creates a new grant nor gives the UI/WebProcess IP authority.
The existing bounded 64 KiB aggregate vector profile and unsupported IP
ancillary behavior are unchanged. Extra zero/no-MSG_TRUNC edge gates are
not claimed. Do not activate production selected roles from this witness.

## Replay

Prepare the pinned native stock musl SDK and LLVM23.1.5 host tools using the
existing DunitOS SDK workflow. `inputs.json` includes all exact source and
artifact hashes; the compiler-rt builtins must be actual target archive.
Set absolute paths, and use a **new** isolated output directory:

```sh
export DUNIT_OS=/path/to/dunit-os
export DUNIT_SYSROOT=/path/to/exact-stock-native-sysroot
export DUNIT_LLVM_BIN=/path/to/LLVM-23.1.5-Linux-X64/bin
export DUNIT_BUILTINS=/path/to/libclang_rt.builtins-x86_64.a
export OUT_DIR=/path/to/new-pic-facade-proof
# Optional: verified earlier focused authorized stock smoke-GUI overlay.
# If supplied, its complete file/hash map must match inputs.json. The
# producer changes only /system/libexec/net_socket_posix, no fake peer.
export DUNIT_AUTH_BASE_OVERLAY=/path/to/focused-stock-vector-overlay
bash build.sh
```

The local replay does not require the optional focused overlay. The final
source producer was replayed in a separate clean output directory with that
optional base: all exact pinned outputs and both complete overlay hash maps
matched the actual guest-tested inputs. The earlier focused network fixture
composition is a prerequisite for the byte-exact authorized replay, not an
assertion that a new Full release build was qualified. See the stock
`dunit-os/docs/verification/posix-socket-vectors-2026-12-31.json` and the
original `tools/net_socket_posix_markers.json` for the network contract.

Use the official harness from the exact DunitOS checkout with the established
QEMU firmware/tool paths (this is a developer image, not release packaging):

```sh
cd "$DUNIT_OS"
python3 tools/qemu_test.py --build --image-profile minimal \
  --config limine_minimal.conf --initrd-overlay "$OUT_DIR/local-overlay" \
  --markers-file "$OUT_DIR/local-markers.json" --accel tcg --cpus 2 --mem 1G \
  --qmp-transport stdio --qemu-arg=-L --qemu-arg="$QEMU_FIRMWARE" \
  --qemu-arg=-nic --qemu-arg=none --boot-timeout 180 --timeout 420 \
  --cmd-timeout 120 --post-boot-delay 3 --settle 4 \
  --workdir "$OUT_DIR/qemu-local"
python3 tools/qemu_test.py --build --image-profile minimal \
  --config limine_test_gui.conf --initrd-overlay "$OUT_DIR/authorized-overlay" \
  --markers-file "$OUT_DIR/authorized-markers.json" --net-socket \
  --accel tcg --cpus 2 --mem 1G --qmp-transport stdio \
  --qemu-arg=-L --qemu-arg="$QEMU_FIRMWARE" --boot-timeout 240 --timeout 420 \
  --post-boot-delay 1 --settle 4 --workdir "$OUT_DIR/qemu-authorized"
```

`proof.json` identifies the actual ISO/kernel/initrd/serial/overlay/marker
bytes, former failure, final positive gates and producer identities. Native
archive and guest executable/ISO binaries are intentionally not committed.
