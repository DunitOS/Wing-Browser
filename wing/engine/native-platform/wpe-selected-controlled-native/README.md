# WPE WebKit 2.54.5 selected native controlled-browser proof

**Bounded actual result: one selected private native Wing window passed a controlled HTTP HTML/CSS/JavaScript load, physical input, reload, and complete process retirement in QEMU/KVM. This is not a stock browser release, public-site stability claim, or media port.**

The prior native dependency and individual source/runtime receipts live under `../full-wpe-assembly` and the bounded adjacent native `../wpe-*` receipts. This directory records the exact final integrated source that produced the successful controlled gate, not another speculative upstream patch set. Do not mix roles built from different source layers, generated message enums, PCH, ABI, SDK or dependency stages.

## Exact source replay

- Upstream **WPE 2.54.5** release tar SHA256 `f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c`. The actual final source inventory compared every upstream file and symlink: 39,114 unique upstream entries (one identical duplicate tar member), 39,135 final files/symlinks, 75 modified plus 21 new; no missing entries, type changes, or executable-mode changes. Exact final canonical content tree SHA256 `0cbfd736f315787eadb2c0ac28cdd1d810def8b6a6b3af7d3c551444d5092687`.
- `upstream-controlled-native-final.patch` is a readable normalized zero-context exact cumulative patch. The 20 ordered historical layers were individually applied to verified original preimages with zero fuzz, checked against every layer postimage, and independently replayed to all 96 final postimages. Both routes converge to the same actual source tree. Historical original patch digests and exact normalized patch/pre/post/new manifests are in `historical-source-layers/chain.json`. No upstream source tar or binary is vendored here.
- The seven Wing native frontend changes alongside this receipt are the exact inputs used by the controlled UI. `frontend-controlled-preimages.sha256` and `frontend-controlled-postimages.sha256` record their identity. Final UI uses actual DWM-authenticated SDK connect, ephemeral session, strict TLS, truthful Dunit UA, real CPU raster and sealed private message/frame transport. Stock/default profile remains disabled; no public ABI or kernel compatibility bypass.

```sh
Proof=wing/engine/native-platform/wpe-selected-controlled-native
# From the Wing repository, with the exact upstream release archive available:
python3 "$Proof/apply-upstream.py" "$UPSTREAM_TAR" "$FRESH_WPE_SOURCE"
# OR same fresh source in a separate path with all 20 exact historical layers:
python3 "$Proof/apply-upstream.py" --historical-layers "$UPSTREAM_TAR" "$OTHER_FRESH_SOURCE"
python3 "$Proof/verify-final-source.py" "$FRESH_WPE_SOURCE"
sha256sum -c "$Proof/frontend-controlled-postimages.sha256"
```

## Exact native frontend and dependencies

DunitOS runtime pin `821d808d5701a4f0cd996497fe7c384cfc6aa225` (stock native kernel exact); Dunit-musl `ecf96b8b` and DWM gitlink `a1891a1`. Actual native SDK is LLVM Clang/LLD 23.1.5, layout and genuine native runtime as earlier receipts. Native frontend Rust toolchain exact `rustc 1.103.0-nightly (86e1353db 2026-12-29)`, `private-wing-dwm-cohort-fixture,acceptance-trace`, neither enabled in ordinary stock build. Exact source, assets, target JSON, FFI import/export manifest recorded. Sealed selected UI ET_REL: `2874b736bc83d63e0638536cdfc014f6b8ec24845b94a2af3d64f2a378b89132`, only exported `wing_sdk_native_run_selected`, exactly 16 genuine C imports, no host bridge. Eleven exact input files in `selected-ui-final-inputs.sha256`.

A fresh actual Rust release replay from the same relevant source at a **different source root** compiled and produced an ET_REL with matching sealed export/16 imports, but bytes differed (`4ba7536a392a2b9fe66440bf73e2d997ce6157cbda641a5b5ec982ef90f2a2b4`). Native panic/location data actually embeds the original source path. Historical same-root qualified rebuild matched `2874...`. Do not claim path-independent reproducibility or silently authorize the different ELF. The fresh script deliberately stops on a mismatching seal. A pre-existing exact already-qualified object may be staged only through `--verified-seal` with strict actual bytes and symbol checks; this is not a fake rebuild. The actual robust future fix is a separate canonical source path/reproducibility qualification and newly pinned genuine target rebuild, not relaxing secure stage hashes.

```sh
python3 "$Proof/build-selected-frontend.py" --wing "$WING_ROOT" \
  --dunit-os "$EXACT_OS_ROOT" --llvm-bin "$NATIVE_LLVM_BIN" \
  --out "$FRESH_FRONTEND_WORK"
# For a faithful replay with the exact independently qualified historical ET_REL:
python3 "$Proof/build-selected-frontend.py" --wing "$WING_ROOT" \
  --dunit-os "$EXACT_OS_ROOT" --llvm-bin "$NATIVE_LLVM_BIN" \
  --out "$FRESH_EXACT_STAGE_WORK" --verified-seal "$QUALIFIED_2874_ET_REL"
```

The actual `--verified-seal` path above was separately replayed successfully with exact all 11 UI files and the qualified historical ET_REL. No claim that this recompiled Rust.

The exact selected native prefix is the previously real-built `prefix-modern-candidate-tasn1`, not a host sysroot or a substitute package. Its complete staged verification is in `../full-wpe-assembly/modern-visual-candidate/verify-selected-prefix.py`. The additional selected-only genuine native PIC POSIX socket facade archive SHA256 `d084a83b287e9150adede7ef4a42ea5063c04cdd9c07194d5adccaaf2a6155a5` and exact public header `470170ca7882cb31eb63775994136c231009fb01a3b01a3427a16245487fb938`; static strong-lock libgpg-error 1.62 archive `33200ffdecd7ea356cc702695b46d878c70ab7c6ebd6eec3ded3752c07dc48c8`, produced with genuine upstream static configure, see Dunit-PB selected-static proof. Historical ordinary shared/PIC archive/staging unchanged. All role maps prove actual strong GPG and socket providers, genuine native libc/runtime. Selected fonts/trust anchors are actual verified sealed assets, not fake providers. Do not load mutable dynamic modules or system overrides.

`configure-selected-controlled.sh` reconstructs the explicit final configure arguments from the actual graph with additional checked stage inputs. Requires the independently constructed target SDK, host generators, target-only dependency prefix and the exact native stages already present in the Dunit cloud workspace. It does **not** download host dependencies, fabricate a probe, or manufacture a stage. Build only on a fresh declared path under `.browser-work/sdk`; existing historical output trees untouched.

```sh
bash "$Proof/configure-selected-controlled.sh" "$DUNIT_WORK_ROOT" \
  "$FRESH_WPE_SOURCE" "$NATIVE_PREFIX" "$EXACT_UI_INPUT" \
  "$EXACT_HEADLESS_SOURCE" "$EXACT_SOCKET_STAGE" "$EXACT_GPG_STAGE" "$FRESH_WPE_BUILD"
# Activate the exact native driver/host generator environment as the configure script does.
# Actual targets (static final links use dedicated depth-one Ninja link pool):
ninja -C "$FRESH_WPE_BUILD" -j3 DunitStaticNetworkProcess DunitStaticWebProcess DunitStaticWingUI
```

The optional headless test target is EXCLUDE_FROM_ALL; it is not the final GUI and was **not run** in the controlled acceptance. The actual original final graph configured successfully, compiled 1,587 common object owners and linked all three genuine native static ET_EXEC roles, strict native checker/internal ELF decoder passed, exact selected 1MiB stack note each. No fresh entire engine byte-identical rebuild is asserted by this source-only script. The real original producer graph/cache/object-list digests, actual role identities, earlier failures and correction sequence are in `receipts/actual-role-producer.json`, including exact original receipt hash. All three native role binaries must match the actual verified producer when testing that exact gate, or be independently requalified after genuine rebuild.

## Actual controlled guest evidence (not a fabricated screenshot)

- Native QEMU/KVM four CPUs, 6 GiB developer image, real target kernel and trusted entropy, DWM actual owner-spawned selected UI, PID1 actual selected Web/Network children, network grant only to NetworkProcess. Native ephemeral WebsiteDataStore; actual trusted CA, no dynamic GPU/host renderer.
- Official existing QEMU harness plus independently strict acceptance wrapper **PASS**, 29 required / 22 forbidden, zero missing/hits, both exits zero. Actual exact local HTTP committed and finished twice (`http://192.0.2.2/wing-local.html`, serial 1 then 2), actual JS title READY/CLICKED/KEY_A, physical QMP pointer and key events, reload, 4+2 genuine SDK/WPE content generations; distinct actual frame hashes `27a7f5bdff977441`, `a7282883141211df`, `d61e3d3e0927371a`. QMP before/ready/clicked/key/reload/closed actual 1920x1080 capture hashes and independently sampled real CSS pixels in receipt; not generated imagery. Actual peer acknowledged 2 document and 2 resource HTTP responses, wire stream drained, all three actual child exit statuses 0 and genuine ownership closure.
- Exact ISO `e78806b5dc280541e10d0b0f3b8447adca244f4faf494fd1bd4b10e29d6798b2`, archive `ea6b0a9385ff22aa0126b09e95436760faa2b881297636631ed608524dc2837d`, kernel `77d4868ee278825228198bf43b0bd8a1735fb07f1a959fcb6c2a580bd9ebd3af`; native UI `e586cca77b7cf4553c7f639ea0bc607af54677a29922f1fe792ac132b7f799bd`, Web `1cde8c8efc451439fbe6b22882651868ec4a6a9d8b9e6629e223bdbc4d63a03c`, Network `83ac83f484b9c80ac8eb4fc21453357ccdb8b2c7a9b7e8f7770f3f9226c374fe`. Original full normalized serial `b0564a3f108bbfb4293e7185c60ca2dc348f4b03aed27280cb42451bf7b88076`, original wrapper receipt `75003c002c21935b4bde1175205c4dab7566dd8ba6b053beb75044709bd23a2f`.
- Raw original evidence archive SHA256 `fbdd7646e669f3221bc8f8a2806131d2d1c92c5614c8853313aabec7a0a7c37a` retained independently with exact QMP outputs and raw serial, not included in Git. `receipts/controlled-evidence.json` contains exact source artifact identities and diagnostic counts. JSON presentation paths are deliberately sanitized, raw exact original digests retained. Serial excerpt explicitly selected, not full raw. **847 actual `timerfd_create` sentinel diagnostics and additional unsupported Dunit-musl API diagnostics** remain. Do not declare syscall parity or long-term stability.

### Replay exact game plan

The existing native developer image preparation must use the exact actual sealed selected DWM/PID1/netd/base assets, actual role ELF/link map proof, verified real font/CA assets, native kernel and stock Minimal inputs. `acceptance/baseline.json` records that exact reduced assembly input identity; the 108/111 original DWM overlay files omit exactly the three earlier fixture role executables, not arbitrary dependencies. The source-only runbook scripts are the actual controlled gate logic (no binary assets, no host renderer). Use a fresh private OS checkout; do not mutate a user's installed system, raw disk, or release profile. `paired-minimal.py` requires the separately built exact package inventory including its original `SHA256SUMS`, base/input manifests and genuine role artifact provider receipt. Reconstruct those verified native inputs first; scripts fail closed if absent. `acceptance/SHA256SUMS` is the actual full historical package manifest, not an inventory of this source-only Git subtree. The readable `runbook/README-local-kvm.md` had one original trailing space on line 129 removed for repository whitespace hygiene (original digest retained in that manifest). To reconstruct the historical assembly package, restore the original exact document from its retained inputs, or re-add one trailing space before newline on the exact unique `or final role assumed.` line in a fresh package copy and check the original digest. Actual acceptance scripts, source, manifest and HTML bytes are unchanged. Original local harness remains ordinary for public mode; apply `isolated-wing-visual-peer.patch` only to an isolated local-testing OS clone with exact upstream preimage. Never route a public HTTPS page through the controlled peer.

```sh
# Actual test once a genuine exact sealed image/identity has been independently prepared:
python3 "$Proof/acceptance/runbook/wing_acceptance.py" --os-root "$EXACT_ISOLATED_OS_HARNESS" \
  --iso "$VERIFIED_NATIVE_ISO" --identity "$EXACT_SEALED_IDENTITY" \
  --out "$FRESH_KVM_RECEIPT" --mode local --accel kvm --mem 6G --cpus 4
```

The controlled peer is isolated and exact local HTML+CSS+same-origin JS. Actual official harness patch and five host peer controls are recorded via source. The raw controlled marker contract is preserved as an evidence presentation with only output path prefixes replaced. Acceptance wrapper constructs the real marker manifest from the genuine run parameters. It insists on actual native document, input, rendered pixels and lifecycle, not synthetic stdout or an image loaded from host.

## Next agent: blockers not hidden

1. The selected cohort is intentionally one-shot, exactly one Web and one Network child, no broad discovery/FD transfer or public launch authority. Real public navigation can request process swap (including COOP browsing-context groups). Do not suppress security isolation or reuse old content process across a required browsing-context switch. This controlled page does not exercise replacement; actual public Google/YouTube qualification is separate. A subsequent same-role public YouTube attempt failed before commit. Actual hardware breakpoint/backtrace on the exact guest caught `WebKit::AuxiliaryProcessProxy::connect()` abort during `triggerBrowsingContextGroupSwitchForNavigation` via `considerProcessSwapForNavigationResponse`; neither a page screenshot nor successful process swap is claimed. Do not equate the adjacent frame rejection with the proven causal abort.
2. Controlled termination proved this particular run all-zero. A subsequent same-role public Google HTTPS trial actually committed/finished the exact URI twice and rendered native frames; the independent acceptance wrapper nevertheless failed because actual Network exit status was 1 at close, even though the official marker harness passed. No strict public stability result. It does not imply any arbitrary public page's data/control close is orderly. Preserve actual authenticated lifecycle, failures and explicit teardown; never rewrite actual role statuses or mark an unexpected EOF as clean. Future graceful-close implementation must separately compile, validate, and run exact native page/public checks.
3. Media is deliberately absent (GStreamer, video, audio, RTC, GPU, WebGL, Wasm, JIT etc disabled in this explicit visual-only profile); a YouTube page versus playback are separate gates. Accessibility and selected optional visual dependencies disabled explicitly, no parity claim.
4. Native diagnostics and unsupported general OS APIs remain. Future timing/resource investigation must use actual observed failure and current ABI, not compatibility stubs or fabricated identities. Qualify repeated boots, navigation/reload/input/resize, strict TLS failures, real sites, clean cohort retirement, and isolation before default activation or release.
