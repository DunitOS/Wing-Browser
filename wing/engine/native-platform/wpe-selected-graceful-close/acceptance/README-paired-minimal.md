# Actual reduced native DunitOS packaging inputs (not a browser image)

This package contains 108/111 original DWM positive SDK witness overlay files, excluding exactly the three test UI/Web/Network role executables. It contains the new actual graceful OS-only positive 111-file manifest and exact reduced manifest; new actual 3dfb3b5c… . The exact old lineage is preserved separately: these 108 files differ only app/init (old 88694103…, new 063c0acd…, 140928 bytes). The new native proof covers actual grace positive, Network1 negative and legacy forced cancel. The 111-file fixture is a live-root witness with retained reference installer, not a paired ISO baseline. The previously accepted fully paired DWM SDK reference b725f680… remains the authority for the six Minimal extras; all six unchanged in new actual guest proof. The actual native DWM, PID1, netd, GUI peer and stock assets, production CA and three sealed fonts are byte-exact. No attacker or old/stock cohort activation, no WebKit role ELF or fake stage/identity/output image. The raw native kernel and four stock Minimal programs are the exact frozen current inputs; all four cloud strip outputs equal the previous accepted positive SDK reference ISO's six Minimal extra records. Exact Limine binary assets + C host-tool source/headers/license are from aad3edd370955449717a334f0289dee10e2c5f01; no host prebuilt helper is required or reused. Source commit/file pins in baseline.json are authoritative for this package, and Wing commit is a checkpoint, NOT final WPE link/source state.

Use a new private disposable checkout, not the user's repository. Checkout exact OS source commit recorded in baseline.json (currently 4823dfa57f34622b99f161e6bfdd88cf4be26b46). No kernel compilation, dependency/toolchain install, or submodule build is needed for this already-built Minimal lane; exact pinned source gitlinks and relevant packaging source files are checked. If final OS role proof changes the required OS commit or relevant inputs, stop/requalify rather than silently adjusting pins. Root can make second fresh packaging clone later for public stage. Ordinary unmodified stock harness and separately exact additive local peer-patched harness are distinct. Do not boot as part of this preparation.

Verify package archive and safe regular-only extraction into fresh local cache. Verify `sha256sum -c SHA256SUMS`. Then in package:

```sh
python3 paired-minimal.py --os-root "$FRESH_OS" prepare --receipt "$CACHE/prepared.json"
```

This checks exact source commit/tree, clean tracked source, pinned raw native inputs and Limine source; builds local ordinary host helper with `cc`, runs official strict native ELF checker on four stock apps and compares actual local strip outputs to six accepted reference records. It does NOT generate an ISO or launch a guest. Fails if local `strip` changes actual bytes; no relaxing requirement.

Only after receiving final independently established all-three native **actual linked** role binary/map/receipt and exact final source state, use runbook:

```sh
python3 runbook/stage-native-visual-overlay.py --os-root "$FRESH_OS" \
  --dwm-base-overlay "$PACKAGE/dwm-base-reduced" --dwm-base-manifest "$PACKAGE/positive-overlay-original.sha256" \
  --reduced-dwm-base --font-overlay "$PACKAGE/font-overlay" --public-ca "$PACKAGE/production-ca.pem" \
  --build-receipt "$ACTUAL_FINAL_ROLE_RECEIPT" --mode local --out "$FRESH_STAGE"
```

`--reduced-dwm-base` is strict: the new actual grace positive 111-file proof manifest SHA and exact OS4823dfa source proof remain required; only exact three named original SDK test role paths MUST be absent; all 108 remaining bytes must match. Existing full 111 input mode is unchanged. The stage must contain the genuine role ELFs; no dummy roles or stage receipt. Producer receipt must map actual final role sources/hashes, and exact trace configuration; independent architecture plan should inspect real link maps/actual role ELF and final staged inventory before assembly. Public network profile is separate and only after local native page gate; no public guest here.

```sh
python3 paired-minimal.py --os-root "$FRESH_OS" assemble --prepared "$CACHE/prepared.json" \
  --stage "$FRESH_STAGE" --out "$FRESH_ISO_OUT"
```

This rechecks actual stage/overlay/role digests and raw base inputs, invokes unmodified official `tools/install_disk.py --esp-image-only --no-build --profile minimal --config limine_dwm.conf --initrd-overlay <stage>` on fresh regular private `build/installer-esp.img` ONLY (never /dev). It verifies actual produced live root archive exact full composition (new overlay + six exact base assets/ELFs) and regenerates the matching installer FAT, canonical Minimal boot tree and exact current Makefile xorriso/bios-install recipe. No retained ESP or unrelated stock rollback. Current `WITH_DESKTOP=false` Minimal recipe excludes optional stock desktop background boot assets as the accepted developer fixture did. Produces actual assembly receipt/hash; separate independent `runbook/seal-native-visual-image.py` checks actual frozen ISO, live and installer kernel/archive/EFI; architecture final paired mode verifies exact plan six extras and actual sealed receipt. Use only a **fresh** clone/preparation for another assembly. Never rerun on user's checkout, raw device or prior build directory.

After actual final paired prelaunch verification, use `runbook/wing_acceptance.py` prepare-only then actual KVM guarded native page test when coordinator authorizes. Separate fresh cohort per Google/YouTube and actual network bound before physical launch. No host renderer, proxy/TLS bypass or media claim. See original `runbook/README-local-kvm.md` for exact current gates and actual official reference.
