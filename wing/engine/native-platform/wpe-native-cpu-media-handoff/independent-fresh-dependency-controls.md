# Independent fresh native CPU media dependency candidate, 2027-01-02

This is a new, separately named build profile, not a reconstruction of missing historical bytes or a change to the historical manifest. Native Dunit x86-64 musl ecf96b8; exact pinned SDK libc.a eb29b923…; LLVM23.1.5, GCC14.2.0, Meson1.10.2, Ninja1.12.1, original GLib2.90.3 code generators. Wing source 9cd9e71242f8e938cfe2121e379b48c07b1cdd77, Dunit-PB cf58ffbecd3b6bd914c2831d42112bf146d9369e, both observed branch heads before work. Historical 1406/1412 input capsule was independently verified against original Git manifest unchanged, including exact byte hashes and six omissions.

## Genuine native producer outputs

The new selected profile has exactly 1412 actual regular files, 129342327 bytes, with six different from the frozen historical manifest. The six old hashes are *not* edited or represented as reproduced. Actual archives have independent per-file and native ET_REL member receipts.

- OpenSSL 3.5.10: original PB check-summed official release, exact two Dunit patches and build settings (no ASM/engine/async/DSO; native trusted getrandom), explicit PIC. Genuine independently built and installed BOTH libssl.a and libcrypto.a as a coherent pair. All 150 installed files independently verified; 1083 x86-64 objects. Actual libssl SHA 6f1edbce395d1a2d2ee8756879c70d25093dbf59bfbe385e3a57500b92f9365b matches old despite being freshly built. New libcrypto 9918118B, d0db526710efbe26c372373d2dc78df55c80213cd08f8844648f3582ba0e23c6, U getrandom present. No new trusted roots or fallback entropy.
- libsoup 3.8.2: official exact source, same original feature selection with separately declared native release/PIC optimization. Original recipe's tls_check=false is its documented cross-target configure switch, not runtime trust bypass. 86/86 Ninja steps; installed 46 actual files and 81 actual x86-64 objects. New libsoup 1848706B SHA 230f5c03720954c54427a944cafea42871495241b3c0b8b8dcbbeec523417b27. 45 other headers/metadata match old.
- PCM: original three C source translation units, prior exact GStreamer headers, PIC and target compiler's pinned stdatomic header. 4 files, 3 x86-64 ET_REL members. New libwing-pcm-sink SHA a231277441fee1c72b09c1ba2b3a7d246dd60bca0b6c08b79cac4c5bdbf1992c. All three header bytes match previous. No change to endpoint lease or contract.
- GStreamer Bad 1.28.10: original official release and exact original PB core/base port patches. Four real native library prerequisites controller/net/SDP/RTSP built for actual Meson dependency resolution only. They are NOT in selected Wing candidate. 47/47 actual selected parser build. No GPU or ORC, no fake .pc, no upstream parser modification. 24 installed files and 44 native objects. Three new archive hashes follow. All other installed headers/metadata match the earlier producer receipt.

The complete candidate archive (42,317,069B SHA 9c5eb7f88a98137eab2e27e9bf38e3b74538ad3a00b7bd0c86465affd1c2c069) contains all 1,412 actual staged files plus ACTUAL-SELECTION.json identifying each original/fresh provenance and hash. Entire archive independently streamed back matching byte-for-byte; never run the old exact historical hash gate on this successor and call a mismatch success. The fresh source/compiler and role ABI still need separate full Wing qualification.

## Real offline native run

Stock 3fcf27712e1bea2e9cd3b64008d3fde3da907226 Minimal kernel and four ordinary utilities reused by independently extracting original exact previously booted stock Minimal playbin ISO. Pinned stock OS and Limine aad3edd370955449717a334f0289dee10e2c5f01 packer generated a *new* ISO, then independent original on-disc verification of kernel, boot config and all 15 initrd entries. No recompiled/newest OS claim.

QEMU 10.0.13 TCG BIOS q35, 2 vCPUs, 1 GiB RAM, QMP stdio, real virtio entropy, explicit -nic none. Kernel 6cf78bfa0f1eb304c086d42cec1bffa83654685dc5934ea66adf5a8363895182, ISO 64d2916b807e39a90322c867d39634fb0fe9b7afbec6cead8958de638dc5cab4 (103815168B), initrd 7967ac08ae6d92196053c69d275b409e7044371f28b8d33cc4406c10120c2b40. Original stock official qemu_test.py passed all 20 required / 9 forbidden, independent real process exit and VFS checks. Raw serial bd30687797571eb45e4a2d6dc700f3e7276943c03686fa475847a51a11f50410.

| Witness | Actual evidence |
| --- | --- |
| OpenSSL original PB witness | PID2 exit0; known SHA256, strict native entropy, TLS1.3 memory BIO with local generated CA/hostname accepted, wrong hostname and no CA rejected, actual application message. |
| Soup original PB private accepted-stream witness | PID3 exit0; genuine static GIO OpenSSL backend, newly built Soup, coherent fresh SSL+crypto pair; TLS1.3 local CA/hostname, exact HTTP200 body 18 bytes over private owned pipes, not outbound SoupSession or packet socket. |
| Explicit new GStreamer VP9+Opus parser witness | PID9 exit0; actual vp9parse emitted 8, opusparse 51 encoded buffers; selected true software decoders each exactly once, actual eight frames and every 147456 I420 bytes match independent reference, 48000 mono S16 samples; squared error 12 vs energy 1075319489895, peak sample difference 1, genuine EOS. |
| Fresh PCM client endpointless negative branch | PID15 exit0; actual sink reports GST_RESOURCE_ERROR_OPEN_WRITE when no endpoint. No service interaction or audio output; private lease/HDA not exercised. |

All four ELFs passed stock userspace checker and independent ELF64 ET_EXEC/no PT_INTERP/no dynamic segment/no relocations. Actual native map includes selected 2/12/33/17 target archives respectively. LLD's only local hidden undefined symbol in the two static TLS witnesses is _DYNAMIC, no relocations or global undefined runtime references. First GNU parser/PCM map (before guest) revealed accidental host GCC libgcc input and temporary object path. That link was rejected/retained; native compiler-rt pinned 510e2761… and explicit real ET_REL input relink resolved both. No guest booted with rejected binaries.

Unsupported syscall diagnostics remain in the serial (8×1145307140, 2×1145307186, 2×1145307217, 2×1145307219, 2×1145307222, 2×1145307223, 12×1145307272), not suppressed. Every process returned actual code0 and clean VFS. Local-only generated fixture TLS material explicitly disposable and invalid on public Internet; no production credential, private CA root, or actual project key used. No key material in source handoff. No copyright media, only independent synthetic VP9/Opus and technical tone.

## Remaining work

- **Historical** strict source/role/pack acceptance still needs six missing byte-exact archive originals and the true packed prior media roles. The new dependency candidate does not satisfy those legacy pins.
- **Fresh** full production successor: preserve the historical gate; add a separate named source/config/role/pack receipt for the distinct actually selected native SDK, then genuine all-four WPE role compile/link and controlled actual direct/muxed/split MSE playback. No GPU, JIT, ambient IP or private audio authority added. Real DWM pixels, HDA and private process retirement remain mandatory gates; host or in-memory decoder outputs cannot replace them.
- Outbound SoupSession/TLS ordinary network integration, public DNS/HTTPS, YouTube, modern web interaction, and stable browser/screenshot remain unqualified. Scoped WebProcess swap and owner retirement remain root work. No Git push in this worker.

## Actual differences, never historical repins

| File | New bytes | New SHA-256 | Old required SHA-256 |
| --- | ---: | --- | --- |
| `system/lib/gstreamer-1.0/libgstopusparse.a` | 24334 | `5596b3e97719626e4745fc0dd2ce7d268dfe548f54d1e9d62e6693a616bada31` | `35edfd737b185ab4a06efb48370040cdfa257eff7cebc58b4de39f2615450514` |
| `system/lib/gstreamer-1.0/libgstvideoparsersbad.a` | 852674 | `8fd955974cc5778ca7407600f82b734ab622721292cc2b88a8c37aebd903eb94` | `b11a018574b7ec80de100632675f8f989cdfb05146a18284300499758be7fb4b` |
| `system/lib/libcrypto.a` | 9918118 | `d0db526710efbe26c372373d2dc78df55c80213cd08f8844648f3582ba0e23c6` | `499bcfa87433d2e5752ecc8b480d30069a77e8eb4c8d802916e45965665af134` |
| `system/lib/libgstcodecparsers-1.0.a` | 2092988 | `42a1d43a87c80632d79ee8e64b56b4201f5ae47ed76cab520fbb8188ce16171f` | `7bd79c842506011c5f8bdbcda3b4311766ea44a55cd06bfb97bafe72245cf05e` |
| `system/lib/libsoup-3.0.a` | 1848706 | `230f5c03720954c54427a944cafea42871495241b3c0b8b8dcbbeec523417b27` | `42e524b07ba058ef79acdc7c7df155ae39456f5765cdd43057b8f20abd175581` |
| `system/lib/libwing-pcm-sink.a` | 29090 | `a231277441fee1c72b09c1ba2b3a7d246dd60bca0b6c08b79cac4c5bdbf1992c` | `bb4cc5a975ead439814322162291a20ad09a2a1dc51cf8fc044c98a5d4fa0280` |
