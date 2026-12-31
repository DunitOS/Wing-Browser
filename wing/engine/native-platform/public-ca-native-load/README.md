# Native production-pin public CA load/refusal

This bounded developer-only fixture exercises the exact default (public
Mozilla production pin) trust-helper object from the adjacent
`network-trust-controlled` source. Neither test defines the Dunit test-CA
macro. It uses the actual official curl CA extract file dated December 3,
2026: 113 Mozilla roots, 189475 bytes, exact SHA256
`e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12`.
The actual upstream sidecar matched at acquisition, and the previous
non-activating candidate stage script verified the exact size/count/hash
and host PEM parse. No global trust store or production role is activated.

The actual ordinary private-role launcher first demonstrates inherited
poison environment, invalid peer rejection and exact role replacement
environment. The Network-shaped ordinary child receives **no** actual
network grant: IPv4 and IPv6 socket creation must return permission
denied before and after the trust operation. The exact genuine production
trust code verifies its fixed sealed archive file hash, no mutable config,
fixed nonexistent module path and exact built-in TLS backend. It loads the
actual GIO file database and parses all 113 certificates as genuine
GTlsCertificateOpenssl objects. Its actual global default database and a
real SoupSession's explicit database must be the same object. A separate
same-size changed-byte sealed bundle must be refused by the very same
production-pin trust object before backend/session initialization. No
network grant, certificate exception, test root, public connection,
public TLS handshake or hostname verification is used here.

[Exact receipt](proof.json): the standalone CA action in the final
positive combined native boot met every original CA marker, and the
additional independent selected-data-endpoint owner fixture also passed
its original mandatory markers; entire harness exit 0. The separate
tamper-only native boot passed the original tamper markers. The first
combined run failed only because that independent owner fixture requested
unsupported SOCK_SEQPACKET type without the required CLOEXEC/NONBLOCK
flags. Its CA action already met every original marker, but the failed
whole gate is retained and not relabeled. The final combined manifest
was unchanged; only the independent owner ELF was corrected.

## Reproduce the bounded CA controls

Set the exact native SDK, target staged libraries, normalized Soup/GIO
backend archives, native C++ archive and builtins variables used by the
adjacent `soup-https-controlled` or `network-trust-controlled` fixture.
In addition:

- `DUNIT_OS`, `DUNIT_PB`: the actual Dunit checkouts containing the
  separately verified private selected peer-core source and boot helper.
- `DUNIT_PEER_ENV_PROBE`: exact native peer-aware ordinary probe launcher
  from that DunitOS fixture; `DUNIT_ENV_PROBE_SOURCE` optionally identifies
  its exact source directory (default DunitOS fixture path).
- `DUNIT_TRUST_SOURCE`: optionally identify the exact published trust
  helper/source folder (default adjacent `network-trust-controlled`).
- `DUNIT_WING_CA_SOURCE`: the exact genuine official PEM described above,
  from [curl CA Extract](https://curl.se/docs/caextract.html), not an
  arbitrary host bundle or test CA.
- `OUT_DIR`: fresh isolated output.

Run `bash build.sh`. The real target compiler recreates the exact
production-pin object, both native ordinary role ELFs, and the three CA
fixture files in each overlay. All native target archive and output bytes
are checked. The producer independently reconstructed all CA-owned actual
positive/negative ISO overlay inputs byte-for-byte; it does not produce
the independent C++ endpoint-owner fixture or an entire identical ISO.

```sh
cd "$DUNIT_OS"
for mode in positive tamper; do
  python3 tools/qemu_test.py --build --image-profile minimal \
    --config limine_minimal.conf --initrd-overlay "$OUT_DIR/$mode-overlay" \
    --markers-file "$OUT_DIR/$mode-markers.json" \
    --accel tcg --qmp-transport stdio --qemu-arg=-cpu --qemu-arg=max \
    --qemu-arg=-nic --qemu-arg=none \
    --boot-timeout 180 --timeout 360 --cmd-timeout 120 \
    --workdir "$OUT_DIR/$mode-run"
done
```

The original standalone CA marker files above were preserved prior to
combining the positive action with the independent endpoint-owner test.
To replay that entire actual positive combined gate, also stage the
corresponding separately verified endpoint-owner ELF at
`/app/wing_selected_data_endpoint` and use the exact
`positive-combined-markers.json`. Do not substitute or silently drop its
requirements. The negative run needs no extra program.

**Not a native public HTTPS or browser proof.** A real selected static WPE
NetworkProcess still requires actual early-constructor/config/provider
closure, authenticated selected-process startup, strict per-session and
IPC TLS policy, plus real public DNS/TCP/TLS/HTTP, actual page load and
rendering. Native public CA parsing alone does not establish a successful
public certificate chain/hostname handshake. No new ABI, public grant,
dynamic privilege, TLS bypass, host proxy or secret key is included.
