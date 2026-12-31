# Final native Wing developer ISO → authorized local KVM, source-only runbook

**This is preparation only.** No full native WebKit role link, browser page,
public guest, Google/YouTube capture or media result is asserted by this
runbook. Use only actual final linked role files independently qualified by
the build owner. The user's ordinary checkout is not a build directory.

## Verified host transfer method

On the authorized CachyOS device, a real private Library materialization of
a known generated source archive (30,273 bytes, SHA256
f5082ca06ddd5c3b9c9e473c9167ef8f11f9bf37855746021e0ca00dbc0b6bdf)
succeeded. Actual digest/byte count and Library file ID/version xattrs
matched. The test directory was cleaned; the same documented unchanged
bundled helpers can be placed in a fresh mode-700 cache directory for delivery.
There is no public file-sharing service, base64 transport of payload, account
token dump or change to a checkout. Library direct materialization supported
the signed-transfer path on this local host (no direct workspace_path).

Retain exact compressed artifact name, source byte count, SHA256, original
uncompressed ISO SHA256, backing file ID, Library ID/version from successful
Library create. The transfer target is an explicit new private directory
beneath the authorized local workspace. Use current documented bundled
`library_file_transfer.py` and sibling `library_hosted_apps.py` from the
Library skill without editing them. Prepare exactly the resolved IDs once
with the actual absolute destination parent; pass the single complete
returned transfer object to the helper via stdin:
```sh
umask 077
python3 "$LIBRARY_HELPER_DIR/library_file_transfer.py" materialize "$DEST/$NAME" \
  --expected-sha256 "$COMPRESSED_SHA" <<'JSON'
<complete authorized single transfer object, supplied privately by tool>
JSON
sha256sum "$DEST/$NAME"
```
If prepare returns workspace_path use the provided location and documented
apply-xattrs method instead. Check returned exact bytes, file ID/version xattrs
and hash. Do not hand signed URLs/headers to external services or print them,
and do not call curl. No hard upload size limit is inferred from this small
test. Whole-file prepare handles 1–20 files. For 100–300MB first try one
compressed generated file, if tool limits demand use separate generated
ordered 96MiB chunks with SHA256 manifest and exact combined hash and only
then concatenate; never reconstruct by base64 shell commands. Each chunk's
own complete authorized transfer object/digest is checked. No large transfer
was tested by this preparation task.

Actual local readiness independently observed: QEMU 11.2.0, hardware KVM
previously queried enabled; /dev/kvm character device accessible to actual
user when using authorized local execution, 12 CPUs, 15GiB RAM/10GiB
available when checked, ample disk (267GiB free), python3/zstd/xorriso,
mcopy/mformat/mkfs.fat/git/make/readelf available. Recheck actual host state
before run. Never start a public guest merely to check readiness.

## 1. Stage only independently established native inputs

Run `stage-native-visual-overlay.py` from this package using clean exact
published dunit-os source with actual published Dunit-WM gitlink, actual
positive selected DWM SDK witness overlay (111 files pinned by
3dfb3b5c75e7ddf6c34ceaadb02ff0b6acf14473db6cc02bfd965d53cde068ba),
actual positive native font fixture overlay and actual production public CA.
Current DWM witness input provides actual ordinary selected DWM
fa570b00..., PID1 063c0acd... from actual published grace OS-only positive, Network1 and legacy tests (old paired six extra records remain unchanged), native stock gui_shbuf_peer/netd, genuine
stock DWM resources. It is an asset/authority base **only**: SDK witness
UI and Web/Network test workers are excluded/rejected. Separate sealed
wrong-sender helper/feature is not staged. Exact Wing id/path and deliberate
single launcher index0, no auto-start, no old cohort or ordinary GUI service.
Uses actual tested DWM config with genuine name Wing and stock SDK theme.
Strict CA bytes are 189475 bytes SHA e356a521..., not any test CA; exact
sealed DejaVu Sans/Mono/license native proof fonts. No dynamic module path
or arbitrary host font/CA/cache. Local mode alone installs exact stock
isolated static IPv4 config; public mode uses native ordinary DHCP.

The final build owner must create a real JSON receipt (not placeholders):
```json
{
 "schema":"dunit-wing-static-selected-role-build-v1",
 "profile":"selected-static-wing-wpe-native",
 "os_commit":"<actual published dunit-os commit with correct DWM gitlink>",
 "wing_commit":"<actual exact Wing commit/source receipt>",
 "dwm_commit":"<actual published DWM commit>",
 "wpe_source_sha256":"f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c",
 "trace_build":{"c_define":"WING_ACCEPTANCE_TRACE=1","rust_feature":"acceptance-trace"},
 "icudata_embedded_archive_sha256":"0fb30f9583288c3e7bffd06e945f840fdfa3b3f41139bc6b8b2c0cac369beac9",
 "native_keymap_embedded_sha256":"aac34a6e47f67dc9908bdc118df5aa0c57f39279419113a0fa7fc790616fccde",
 "roles":{
   "ui":{"file":"<actual absolute *final* static ELF>","bytes":0,"sha256":"<actual>","link_receipt_sha256":"<actual full link receipt>"},
   "web":{"file":"<actual absolute *final* static ELF>","bytes":0,"sha256":"<actual>","link_receipt_sha256":"<actual full link receipt>"},
   "network":{"file":"<actual absolute *final* static ELF>","bytes":0,"sha256":"<actual>","link_receipt_sha256":"<actual full link receipt>"}
 },
 "runtime_resources":{}
}
```
Use actual independently inspected final link maps and exact final role hashes.
This stage checks current official native static ELF checker (no host ELF,
PT_INTERP/PT_DYNAMIC, undefined symbols, W+X or executable stack); metadata
does not by itself establish WebKit. Known prior SDK/aux fixtures are refused.
ICU actual target icudt79_dat embedded in real linked archive; native keymap
embedded Rust source known actual. Final role maps must prove those real
dependencies. WPE built-in injected bundle and static GIO TLS; remote inspector,
media/GStreamer, DRM/Wayland and WebGL OFF. External inspector.gresource,
locale or MIME database not qualified; no arbitrary host substitute. First
controlled test serves explicit Content-Type; investigate real public MIME
runtime requirements if observed. Additional required resources only exact
producer-hashed materialized data in specifically reviewed runtime paths;
no new dynamic libraries, authority/path overrides or mock resources.

```sh
python3 stage-native-visual-overlay.py --os-root "$OS" \
 --dwm-base-overlay "$ACTUAL_POSITIVE_DWM_OVERLAY" \
 --dwm-base-manifest "$ACTUAL_POSITIVE_DWM_SHA256SUMS" \
 --font-overlay "$ACTUAL_POSITIVE_NATIVE_FONT_OVERLAY" \
 --public-ca "$ACTUAL_PINNED_PUBLIC_CA" --build-receipt "$FINAL_ROLE_RECEIPT" \
 --mode local --out "$STAGE_LOCAL"
# Separate fresh public image (or build it after local passes):
# same exact actual receipt; --mode public --out "$STAGE_PUBLIC".
```
Outputs fresh overlay/, overlay.sha256 (all exact input bytes), and
identity-staged.json (NOT an ISO identity yet). Default copy. If cloud disk
is tight and all three role input files are already **immutable frozen final
artifact paths** with no active producer writer, explicitly allow
--hardlink-immutable-frozen-roles on same filesystem; never hardlink live
Ninja outputs or change mode/content. Rehash role files and entire overlay
before/after ISO packaging; final ISO extraction checks exact byte identity.

Host preparation tests: 111/111 actual prior DWM base asset pins and exact
CA/3 sealed font files checked; known actual SDK-only fixture refused as final
browser role. Streaming archive checker applied to actual prior DWM fixture
read 117 entries / 111 exact overlay matches. No fake browser artifact used
or final role assumed.

## 2. Official reduced developer ISO, never ordinary release replacement

Preferred: build once in an isolated packaging checkout of exact tracked OS
and matching gitlinks with current official Rust/kernel/Minimal app and
Limine tools already available, not the active primary build or the user's
main repository. The QEMU/build owner exclusively owns actual build action.
Use the official Makefile and packer, with a unique output:
```sh
cd "$PACKAGING_OS"
# No stock release target/name, no raw device path, no installer execution.
make iso IMAGE_PROFILE=minimal LIMINE_CONFIG=limine_dwm.conf \
 INITRD_OVERLAY="$STAGE/overlay" ISO_PATH="$OUT/wing-native-visual-dev.iso"
```
Explicit overlay role bytes are preserved by official pack_initrd.py
(strip applies only declared profile apps). Current developer ESP allocator
dynamically selects max(Minimal 64MiB, 32MiB-aligned actual kernel+archive+
24MiB), so don't alter image profile/ABI/limits to fit large static ELFs.
The 16MiB MemFS WRITE ceiling does not bound static borrowed archive import;
large role executable loading/runtime remains an actual separate guest gate.
The official ISO includes duplicate installer root archive/kernel and normal
boot entries. Do not silently drop installer modules, package a mismatched
smaller installer or claim a release profile. The developer Minimal overlay
intentionally has extra selected role/asset files, not a stock Minimal release.

Disk: official builder temporarily holds produced initrd + FAT payload +
copied ISO tree + ISO output (approximately 5× archive plus margin, check
actual sizes and reserve for primary engine). If cloud space insufficient,
transfer only one compressed exact frozen overlay and producer receipt plus
actual pinned current kernel and four Minimal program inputs to local, then
assemble using official tools in a separate clean local packaging checkout.
Locally 267GiB free was observed. Do not rebuild final WPE roles from host
libraries or use stripped-after-proof substitutes. If building local OS
kernel/tools, verify exact compiler/source pins and actual output hashes.

Alternative packaging with already-built pinned native kernel and Minimal
inputs: place ONLY exact checked build/kernel.elf and build/userspace/{dsh,
dufetch,calc,fsck_dunit} in disposable packaging checkout, ensure actual
pinned Limine host tool and v8.x-binary boot files present. Use official
tools/install_disk.py --esp-image-only --no-build --profile minimal
--config limine_dwm.conf --initrd-overlay <overlay>, target **fresh regular**
build/installer-esp.img. Its --yes-i-know-this-erases-the-disk flag is required
for the official build invocation, but target is private generated regular
file only; never /dev. Then copy boot files and xorriso/bios-install exactly
as current Makefile's iso recipe (all official files: kernel, actual
root-archive.bin from build/initrd.img, matching installer-esp.img and
installer-bios.bin, canonical limine_dwm.conf, exact Limine BIOS/UEFI files).
Prefer official make iso when it can run unchanged. Verify actual embedded
bytes and installer duplicates before launching, regardless where packaged.

## 3. Efficient private transfer and independently seal actual image

Record actual uncompressed ISO and kernel SHA256 and all actual overlay
pins. Compress one actual ISO on cloud without changing bytes:
```sh
sha256sum "$ISO"
zstd -T1 -5 --long=27 -c "$ISO" > "$ISO.zst"  # optional; check actual RAM/size first
zstd -t "$ISO.zst"
sha256sum "$ISO.zst"
```
One compressed Library artifact plus exact staged identity and overlay
SHA manifest, original ISO and kernel pins. At destination use documented
helper and expected compressed SHA, then decompression into a *new* regular
file, check actual uncompressed SHA before atomically naming ISO. If cloud
can't assemble, compress exact overlay tree and actual build inputs in a
tar.zst with complete relative-path manifest, transfer and safely unpack
only verified regular files under fresh local packaging dir; no symlinks,
absolute/traversal, arbitrary mounted/user files. Retain original source
until verified local receipt; never delete active primary build files.

Local independent seal on **actual transferred ISO**:
```sh
python3 seal-native-visual-image.py --os-root "$LOCAL_CLEAN_OS" \
  --staged "$DEST/identity-staged.json" --overlay-manifest "$DEST/overlay.sha256" \
  --iso "$DEST/wing-native-visual-dev.iso" \
  --expected-iso-sha256 "$ACTUAL_UNCOMPRESSED_ISO_SHA" \
  --expected-kernel-sha256 "$ACTUAL_KERNEL_SHA" --out "$DEST/identity-sealed.json"
```
Checks exact source and canonical DWM boot config, actual full archive SHA,
every exact overlay file and only expected Minimal base entries, no old/stock
cohort/test attacker, expected local/public network profile, exact actual
embedded installer FAT archive/kernel duplicate and actual El Torito exposed/
embedded/installer EFI loader equality using official EFI checker. No guest
runtime claim from this identity. Extract/check on local fresh temp (much
more disk), no user checkout changes.

## 4. Actual local KVM via official harness, not a host browser

Make separate clean exact dunit-os harness clones in e.g.
`$HOME/.cache/dunit-native-visual.<unique>`, at the actual sealed identity's
os_commit. User checkout remains untouched. For controlled local page apply
only exact additive peer patch `isolated-wing-visual-peer.patch` strict
--check --whitespace=error-all on its expected official preimage. This test
peer serves ONLY actual developer HTML and exact same-origin JS resource,
counts actual document/resource TCP ACKs and drains to emulator EOF, no
host rendering, public DNS or proxy. Exact local source wrapper guards
and prior peer host-only tests pass.

First prepare (no QEMU launch):
```sh
python3 wing_acceptance.py --os-root "$LOCAL_PATCHED_HARNESS" --iso "$LOCAL_ISO" \
 --identity "$LOCAL_SEALED_IDENTITY" --out "$NEW_PREP_DIR" --mode local \
 --accel kvm --cpus 4 --mem 4G --prepare-only
```
After inspecting actual identity/marker/commands, use a different fresh
output directory without --prepare-only; actual selected developer GUI
DWM waits real authenticated READY and actual netd IPv4 static bound
192.0.2.12 before physical launcher input (existing 120s lease, marker
deadline 60s). Real controlled HTML/CSS/JS + actual same-origin response,
physical mouse click and key A, new navigation serial on reload, actual
SDK-acknowledged WPE presents and QMP captures with exact color regions,
actual real close/reap all roles. No host renderer or fixture substitution.

Then and only after actual local page PASS, separate ordinary unmodified
official harness checkout and **public DHCP ISO** sealed independently,
fresh output/guest for each:
```sh
python3 wing_acceptance.py --os-root "$LOCAL_STOCK_HARNESS" --iso "$PUBLIC_ISO" \
 --identity "$PUBLIC_IDENTITY" --out "$FRESH_GOOGLE" --mode google \
 --accel kvm --cpus 4 --mem 4G --public-authorized
python3 wing_acceptance.py --os-root "$LOCAL_STOCK_HARNESS" --iso "$PUBLIC_ISO" \
 --identity "$PUBLIC_IDENTITY" --out "$FRESH_YOUTUBE" --mode youtube \
 --accel kvm --cpus 4 --mem 4G --public-authorized
```
No TCG auto fallback for actual public runs. Actual native DHCP bound marker
10.0.2.15 **before** selected physical Wing launch; if unavailable, fail,
not infer from netd start or an open socket. Ordinary QEMU user e1000 NAT
only; no proxy, host renderer, DNS rewriting, certificate bypass, local
HTML substituted for public site or browser service. True trusted virtio
entropy from existing official harness, actual guest clock and strict
sealed production CA. Exact committed URI and new reload serial, actual
native frame/SDK/QMP captures and real UI/aux cleanup. Public output status
**independent human visual verification REQUIRED**: actual requested site
visually present, not error, blank page, consent-only/interstitial or dummy
page; no playback, account or media claim. If unknown runtime missing data,
record actual failure and resolve real required resource; no fake stubs.

The new source-only acceptance wrapper now waits correct actual native
route marker before first QMP launch, requires independently sealed image,
explicit local KVM public mode and bounded guest RAM/CPU arguments. Its
host-only guard/parser tests 6/6 PASS, including marker order for both
network modes; no actual browser/screenshot was generated by them.
