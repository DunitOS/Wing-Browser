# Selected static Network role: controlled trust closure

This **developer-only** fixture uses the existing sealed private PID1 cohort
and exact role replacement environment. It does not activate a production
NetworkProcess or add kernel authority, a global trust store or syscalls.

The real ordinary UI fixture modifies only disposable mutable default
OpenSSL config, default trust PEM and GIO module-cache files. It must be
unable to change the fixed sealed test CA or create the sealed nonexistent
module directory. Actual ordinary baseline subprocesses, without network
rights, exercise the genuine native OpenSSL default configuration and
GIO/OpenSSL default database: the mutable config is read, and a real leaf
signed by the unrelated mutable CA is accepted. The UI restores the
mutable config poison before selecting its actual auxiliary roles.

The selected static Network fixture uses the same candidate trust helper
intended for selected native WPE integration:

1. Verify the complete exact Network-only environment, including fixed
   `GIO_MODULE_DIR=/system/boot-services/wing-trust/no-dynamic-modules`,
   absent extra-module/config/CA overrides, and actual AT_SECURE=0 as the
   pinned GLib module-path selection precondition (not a privilege proof).
   The fixed nonexistent path must remain absent. Existing static musl
   does not support dlopen; no module code or cache fallback is requested.
2. Before any OpenSSL/TLS initialization, explicitly initialize OpenSSL
   with `OPENSSL_INIT_NO_LOAD_CONFIG`. The real OpenSSL automatic config
   RUN_ONCE is sticky only when first; a later call cannot undo earlier
   configuration. Verify the fixed sealed regular CA file and bounded
   exact SHA-256, with no mutable fallback.
3. After genuine built-in `g_io_openssl_load(NULL)`, require actual
   GTlsBackendOpenssl and the real file-backed database of that exact CA.
   Set and verify the actual process default database, and explicitly
   bind every newly created selected SoupSession to that same object.
4. The real valid certificate must verify; wrong hostname, expired,
   unrelated CA and the additional mutable decoy CA must be rejected.
   Only after actual trust readiness does the original selected role
   proceed to selecting and using its already-delivered scoped grant for
   actual TCP readiness/ACK and
   private IPC. Refusal causes process exit; no fallback trust or ACK.

A separate same-size tampered sealed CA overlay uses the same Network
binary and original no-fallback helper, but requires rejection before
backend initialization or actual TCP/ACK. Its negative-specific Web
fixture waits boundedly on its actual peer endpoint and requires EOF
with no data rather than expecting the successful peer's frame.
The first strict tamper attempt used the ordinary positive Web fixture;
although trust refused correctly, the harness failed on that fixture's
generic failure marker. A second negative-specific Web attempt incorrectly
put POLLHUP/POLLERR into the poll input mask, which the existing Dunit musl
contract correctly rejected with EOPNOTSUPP before the Network refusal ran.
The next replay uses supported input POLLIN and requires actual EOF; both
failed attempts remain in the receipt, not relabeled. No ABI change or
forbidden-marker removal was made.

## Reproduce the private developer controls

Use the exact target artifacts staged by the adjacent controlled Soup HTTPS
fixture (see its proof and `inputs.json`). Set the same native SDK,
target stage, normalized Soup/OpenSSL GIO archives, localized C++ archive,
native builtins and facade archive variables as that fixture. In addition:

- `DUNIT_OS`, `DUNIT_PB`: actual source checkouts.
- `DUNIT_COHORT_SOURCE`: source directory of the exact corrected private
  role environment fixture (defaults to DunitOS
  `tools/fixtures/native_wing_cohort`; the later peer-core argv profile
  is separate and requires an updated proof).
- `DUNIT_BOOT_INIT`: exact corrected feature-enabled init ELF, not stock
  release or earlier inherited-env fixture.
- `DUNIT_BOOT_NETD`: exact known genuine stock netd ELF.
- `OUT_DIR`: fresh isolated output.

Run `bash build.sh`. It compiles actual native static test roles from
the approved corrected PID1 source shape and exact native dependency
archives, and prepares two separate overlays without modifying any stock
image. The production-pin object is compile-only: it is not included in
either guest overlay. The test-specific explicit macro
`DUNIT_WING_TRUST_TEST_FIXTURE` selects the exact existing Dunit CA1; never
define it for a production selected role.

```sh
cd "$DUNIT_OS"
for mode in positive tamper; do
  python3 tools/qemu_test.py --build --image-profile minimal \
    --config limine_dwm.conf --initrd-overlay "$OUT_DIR/$mode-overlay" \
    --markers-file "$OUT_DIR/$mode-markers.json" \
    --ready-marker '[INIT] start: PID 1 userspace service manager' \
    --accel tcg --cpus 2 --mem 1G --qmp-transport stdio \
    --qemu-arg=-cpu --qemu-arg=max \
    --qemu-arg=-nic --qemu-arg=user,model=e1000 \
    --boot-timeout 180 --timeout 330 --post-boot-delay 1 --settle 4 \
    --linger 10 --workdir "$OUT_DIR/$mode-run"
done
```

The actual private certificate-chain controls need no public egress.
QEMU's trusted entropy option and real UTC are retained. The test
trust root is the original stock checksummed DCRT test CA1, not a public
trust anchor. The independent real mutable-decoy CA+leaf are public PEM
fixtures only; no private key is shipped or needed by these certificate
verification tests. The decoy has real validity dates. If it expires,
generate a new isolated pair with `test-public/generate-decoy.sh`, record its
new exact digests and run a new proof; never bypass certificate time checks.

## Public CA candidate and remaining gates

For an eventual **separately qualified** static real NetworkProcess, the
default helper build pins the genuine official curl CA extract's Mozilla
root bundle dated December 3, 2026: 113 certificates, 189475 bytes, exact
SHA256 `e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12`.
The original downloaded upstream SHA256 sidecar matched. Supply that
exact artifact obtained from [curl CA Extract](https://curl.se/docs/caextract.html)
to `stage-public-ca.sh`; later root rotation requires a new reviewed pin,
not automatic replacement. The script prepares only the fixed existing
sealed archive path and never installs a stock/public browser service.
No test CA is a production trust input.

Do not infer that a real WebKit process is secure from this bounded
fixture. The final linked static role's actual early constructor and
crypto init ordering, all actual TLS/session/IPC policy paths, selected
process identity, load/render, and real public HTTPS are separate gates.
A real selected role must reject ignore-TLS-errors and certificate
exceptions at its own IPC/admission boundary; never reset its default DB
to NULL or allow arbitrary TLS DB/proxy/module/config overrides. The
existing native UID/GID sentinels are not meaningful privilege checks.
No fake POSIX identity, trust bypass, host rendering bridge, dynamic
privileged role, ABI addition or generic grant is introduced here.

[Exact executed proof](proof.json): positive and final strict tamper control
both exited zero with all mandatory markers and no forbidden hits; both
earlier strict failures are retained by exact hashes. The final source
producer independently reconstructed every actual embedded overlay file
byte-for-byte. The existing PID1 scope-2 delivery occurs before the child
trust guard; the guard prevents actual socket/grant use and ACK on refusal,
not grant delivery itself.
