# Independent native CPU media controls

These tests use DunitOS `3fcf27712e1bea2e9cd3b64008d3fde3da907226`, Dunit-PB `cf58ffbecd3b6bd914c2831d42112bf146d9369e`, and the selected Wing input inventory from `9cd9e71242f8e938cfe2121e379b48c07b1cdd77`. They do not update the earlier frozen Wing role or ISO pins. No host-rendered frames, site traffic, GPU or new permissions are involved.

## Native results

Both tests used the stock Minimal kernel, the official OS QEMU harness, q35 BIOS x86-64 TCG, two virtual CPUs, 1 GiB RAM, QMP stdio, virtio entropy and explicitly no NIC. The actual packed kernel and all 13/12 root-archive members respectively were verified against original inputs. The kernel SHA-256 was `6cf78bfa0f1eb304c086d42cec1bffa83654685dc5934ea66adf5a8363895182`.

| Control | Actual guest result | ISO / raw serial SHA-256 |
| --- | --- | --- |
| Native libvpx 1.17.0, libopus 1.6.1 | VP8 and VP9 profile 0 in one/two decoder-thread configurations: 8 frames and all 147,456 visible I420 bytes per case equal independent FFmpeg output. Original and Wing-PIC Opus: mono/stereo roundtrip and zero-output silence. Three distinct PIDs exited 0; VFS clean. | `d4b7c86d6bdd816304b83f8e08f3eac082b756dae31c373e39f9df9a0edfcb0a` / `45df2223de7191c01593e2f9cafac9cc01bc149dfd29e2706af81bb2a96476b9` |
| Native GStreamer 1.28.10 playbin3 automatic software decoding | Each VP8+Opus / VP9+Opus WebM selected one expected video and one Opus decoder, reached EOS and output 8 frames (147,456 exact I420 bytes) and 48,000 mono S16 samples to **appsinks**. Both had peak sample difference 1 and squared error 12 against independent reference. PID 2 exited 0, VFS clean, all 11 required and 8 forbidden checks satisfied. | `316bf228d86e73422ca33caabe5cb2a796fd69c959045337228ba4d02f91cf5b` / `0cbc36e4dae9d005f50212251a3822fcfbf20540e0a0024a4a8c3adf690fe0d1` |

playbin3 ELF `4b01a71ca0c037ab63815371076d7b1748ff811429e34caac59655bcc44b2109` used 29 manifest-matching target archives including eleven static plugins. Source and acceptance were the original Dunit-PB `gstreamer-core/experiments/wpe-media-components/playbin.c` and `play-markers.json`. All five generated WebM, YUV and PCM fixtures matched `experiments/webm-av/proof.json`. Only generated diagnostic tones and silence were used. This is native playback to memory, not browser MSE, HDA output, real-time performance, public YouTube, or a full media SDK. Keep the unsupported syscall diagnostics in raw evidence; the first attempt to use a Unix-domain host QMP socket failed before boot.

## Input identity, not a complete prefix

`media_prefix_coverage.py` compares a known producer inventory against explicitly supplied read-only candidate roots. No discovery, mutation or hash substitution. It reports exact, absent and nonmatching files and refuses symlink entries. A union only locates candidate inputs: it does **not** certify one complete assembled tree, link roles or run the guest. Keep the authoritative `configure-media.sh`, role graph and image/owner gates unchanged.

```sh
python3 media_prefix_coverage.py media-prefix-inventory.json \
  visual=/path/to/old/visual-prefix native=/path/to/rebuilt/native-prefix \
  --json /new/path/coverage.json
python3 -m unittest -v test_media_prefix_coverage
```

The check returns 2 for incomplete input identity. 1,406 of 1,412 actual files matched (114,576,417 bytes). The following six were **not** available byte-identically, and no mismatched candidate was staged. The older visual prefix is not interchangeable. Real upstream Bad parser archives were built twice with the two intended CPU plugins, target C/C++ and four real auxiliary libraries needed by Meson. Matching size is not matching bytes, and the unknown historical object contents cannot be inferred.

| Still needed | Original size | Original SHA-256 |
| --- | ---: | --- |
| `system/lib/gstreamer-1.0/libgstopusparse.a` | 24334 | `35edfd737b185ab4a06efb48370040cdfa257eff7cebc58b4de39f2615450514` |
| `system/lib/gstreamer-1.0/libgstvideoparsersbad.a` | 852626 | `b11a018574b7ec80de100632675f8f989cdfb05146a18284300499758be7fb4b` |
| `system/lib/libcrypto.a` | 9918102 | `499bcfa87433d2e5752ecc8b480d30069a77e8eb4c8d802916e45965665af134` |
| `system/lib/libgstcodecparsers-1.0.a` | 2092860 | `7bd79c842506011c5f8bdbcda3b4311766ea44a55cd06bfb97bafe72245cf05e` |
| `system/lib/libsoup-3.0.a` | 3785274 | `42e524b07ba058ef79acdc7c7df155ae39456f5765cdd43057b8f20abd175581` |
| `system/lib/libwing-pcm-sink.a` | 29026 | `bb4cc5a975ead439814322162291a20ad09a2a1dc51cf8fc044c98a5d4fa0280` |

**Next gate:** obtain these six exact originals plus the actual media ISO and complete role/owner/pack receipts, or create a clearly separate reproducible production build and requalify all four role links. Then run the controlled split video/audio SourceBuffer and VP9 tests with genuine per-track delivery, observed browser decode, independent pixels, HDA, seek/EOS and clean separate process waits. Do not equate either new standalone test with website playback.
