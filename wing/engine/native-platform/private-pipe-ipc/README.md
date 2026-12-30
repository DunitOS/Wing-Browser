# Private bidirectional packet transport witness

A small local Dunit transport component over two caller-owned anonymous pipes. It is not a POSIX socket emulator or a WebKit `Connection` backend. It models only bounded in-line packet framing, with a blocking single reader and writer per directional pipe. The caller must serialize writes, own/close the endpoints, and arrange its usual SIGPIPE policy. A failed operation requires closing the channel rather than attempting to resynchronize. `packet_receive` needs a full 4096-byte destination and reports 0 only for EOF at the frame boundary.

The native witness launches an explicit ordinary child using `posix_spawn` and uses `dup2` actions to give it only two needed pipe endpoints. It exchanges six deterministic messages in each direction (1, 255, 256, 257, 4096, 17 bytes), verifies complete content, polls before receipt, detects clean EOF on both sides, rejects zero-length packets locally, and checks child exit. No network interface, no descriptor transfer to unrelated processes, no privileges or ABI changes.

## Why it is not WebKit IPC yet

WPE WebKit 2.54.5 `Source/WebKit/Platform/IPC/unix/IPCUtilitiesUnix.cpp` uses `socketpair(AF_UNIX, ...)` to create the connection. `ConnectionUnix.cpp` selects SOCK_SEQPACKET where defined or SOCK_DGRAM, with maximum inline message size 4096 bytes, up to 254 attachment slots, and `sendmsg`/`recvmsg` with SCM_RIGHTS; `UnixMessage.h` uses a shared-memory handle for out-of-line bodies. Dunit's existing source-level ABI provides PID-directed IPC and descriptor transfer with 256 byte payload and 8 descriptors per message; owner-bound Packet, NetSocket and NetService descriptors are excluded. This does not provide equivalent private channel identity or packet/attachment atomicity. The demonstrated pipe transport does not transfer attachments or create a kernel socket.

Design review is required before implementing a production adapter: the contract must preserve private endpoint membership, no ambient addressee or PID-derived authority, explicit ownership and lifetime, bounded resource accounting, packet/attachment atomicity, poll and close behavior, and existing owner-bound descriptor prohibitions. No increase to kernel transfer or memory limits is inferred from this witness.

## Reproduction

Use the existing pinned Dunit x86-64 native target wrapper and an ordinary local fixture ISO. No Linux-host runtime is linked.

```
source ../env.sh
../webkit-native-work/target-cc -O2 -Wall -Wextra -Werror witness.c local_packet.c -o private-pipe-ipc
```

Run the native executable `/app/private-pipe-ipc` in the ordinary isolated terminal fixture, QEMU 256 MiB with no NIC, and check `markers.json`. The fixture pin and marker results are in `proof.json`.
