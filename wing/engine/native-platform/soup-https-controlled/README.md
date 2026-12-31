# Native controlled HTTPS through actual SoupSession

This developer-only fixture exercises actual native libsoup 3.8.2, GIO
2.90.3, the genuine glib-networking 2.90.1 OpenSSL backend and OpenSSL
3.5.10. It does not activate a browser or modify the stock platform.
The existing PID1 boot contract delivers only scope-2 TCP/DNS authority
to the one explicitly catalogued fixture; no UI or WebProcess receives it.
The fixture opens a real native TCP socket, reads native UTC and
`getrandom`, selects the actual OpenSSL TLS backend, requires trusted
QEMU entropy, and verifies TLS 1.3, the existing isolated test CA and
hostname. It checks an actual DNS answer, 302 redirect, chunked gzip
decoded to exact bounded bytes, and per-certificate rejection for wrong
SAN, expired certificate and unrelated CA. It explicitly prevents HTTP
downgrade with `SOUP_MESSAGE_NO_REDIRECT` (not a claim about Soup's default
redirect policy). The existing stock E1000 peer injects genuine address
conflict, and the fixture requires connection failure after withdrawal.

The actual QEMU run exited zero with every strict marker and no forbidden
fault, including certificate rejection and exact native service exit.
The unmodified stock HTTPS peer completed all nine wire stages.
[Exact receipt](proof.json) records every loaded archive SHA, exact native
ELF, kernel and embedded ISO archive hashes, serial and marker digests,
and byte-identical independent native relink. It also retains actual
unsupported syscall counts. The `brk` fallback is expected; UID/GID and
`prctl` remain unsupported. In particular OpenSSL's POSIX UID/GID
`OPENSSL_issetugid` fallback cannot qualify privilege-sensitive environment
handling under Dunit native authority. No generic POSIX identity stub or
trust exception is appropriate.

## Reproduce the exact historical developer fixture

Use the prior native target package stages and exact artifacts in the
receipt, not a workstation pkg-config root or substitute libraries. The
builder is intentionally exact-hash gated. Set:

- `DUNIT_OS`, `DUNIT_PB`: DunitOS and Dunit-PB checkouts.
- `DUNIT_SYSROOT`: current native musl SDK (not the older SDK used solely
  to reproduce historical dependency archives).
- `DUNIT_SOCKET_ARCHIVE`: actual current vector producer archive from
  `tools/ensure_posix_sockets.py`, using the corresponding native socket
  source and pinned musl helper.
- `DUNIT_STAGE_ROOT`: verified original Dunit-PB package stage directories
  named as shown in `build.sh`; `DUNIT_DEPS_PREFIX`: target-only combined
  system include/lib prefix (GLib and generated glibconfig headers).
- `DUNIT_SOUP_ARCHIVE`, `DUNIT_GIO_BACKEND_ARCHIVE`: actual normalized
  `strip --strip-debug` native archives recorded in the receipt.
- `DUNIT_CPP_LIBDIR`: the localized native C++ runtime archives;
  `DUNIT_BUILTINS`: exact native compiler-rt builtins archive.
- `DUNIT_BOOT_INIT` and `DUNIT_BOOT_NETD`: exact existing stock developer
  static ELF files; `OUT_DIR`: fresh isolated output.

Run `bash build.sh`. This reconstructs the exact guest-tested ELF and
8-file overlay, extracting just the existing **test-only** CA certificate
from DunitOS's checksummed test DCRT bundle. It neither exports private
keys nor changes system trust. To execute the actual stock isolated peer:

```sh
cd "$DUNIT_OS"
python3 tools/qemu_test.py --build --image-profile minimal \
  --config limine_dwm.conf --initrd-overlay "$OUT_DIR/overlay" \
  --markers-file "$OUT_DIR/markers.json" --net-https \
  --accel tcg --cpus 2 --mem 1G --qmp-transport stdio \
  --qemu-arg=-cpu --qemu-arg=max \
  --boot-timeout 240 --timeout 420 --post-boot-delay 1 --settle 4 \
  --linger 10 --workdir "$OUT_DIR/qemu-run"
```

The explicit non-smoke `limine_dwm.conf` override is the actual tested
configuration (developer Minimal, real stock init/netd without desktop);
it avoids unrelated pre-init smoke probes without weakening forbidden
markers. The marker manifest's trusted entropy option must remain
enabled. No production trust roots or test private keys are packaged here.

**Not a public Internet result.** The controlled peer uses reserved
192.0.2.* addresses and a test CA. Actual public guest DNS was a separate
failed test. Dynamic NetworkProcess closure, WebKit load/render, TLS on
actual public sites, hardened credentials/environment and media remain
separate gates. The fixture provides no host rendering bridge, proxy
fallback, ABI additions or widened process grants.
