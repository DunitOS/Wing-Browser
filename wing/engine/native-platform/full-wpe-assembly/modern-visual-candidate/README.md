# Current modern WPEPlatform visual candidate (2026-12-31)

**Actual upstream WPE WebKit 2.54.5 configure/generate: PASS, exit 0.**
This is a separate native Dunit x86-64 candidate, not an update to the old
historical `manifest.json`, `stage-prefix.py`, `overlay-pic.py` or their
hash gates. The native engine, actual browser process cohort, public HTTPS
navigation, page screenshot and stable website runtime are **not qualified**.
The real build was started; its first compile error is fixed at the actual
object gate, not evidence that the whole engine linked. `receipt.json`
records the exact observed artifact identities, source and configure hashes,
effective option values and bounded first build evidence at this cutoff.

## Actual selected dependency stage

Reconstructed the real target packages, using the existing source recipes
and exact output checks. Historical archive output identities matched for
ICU 79.1 original and PIC common/i18n and the full unchanged data archive,
HarfBuzz core and ICU original/PIC, GLib/GObject/GIO/GModule/GThread,
Gcrypt/Gpg-error PIC, JPEG/PNG/WebP, SQLite (Clang PIC), XkbCommon, XML/XSLT,
FreeType, Fontconfig, Epoxy, PSL, PCRE2, libffi-call, nghttp2 and libatomic.
The full ICU data was not replaced with the smaller qualification profiles.
`rebuild-inputs.json` records separate actual localized C++ input fingerprints
for the ICU/HarfBuzz reruns: their historical *output* identities matched;
the path-dependent incidental support archive / old receipt input identities
did not. Do not waive the historical input gates or call those profiles an
exact historical input replay. Current localized shared C++ runtime has its
own qualification under `../shared-toolchain/current-profile`.

The raw OpenSSL crypto and libsoup archives have distinct actual candidate
identities. The reconstructed libsoup archive contains 81 x86-64 ET_REL
members, zero selected allocated absolute32 relocations, and its separately
normalized archive matches the previous normalized proof exactly. The raw
path-dependent digest is named explicitly, not substituted for the old hash.
Native Brotli/WOFF2 was rebuilt with the actual current shared C++ runtime,
with an audit of 90 PIC objects, 6 real native DSOs, 6 static archives and
6 pkg-config modules. These are native compile/link inputs, not blanket
execution or security qualification.

The selected base is 1,090 regular files and 62 library/archive/DSO selector
entries; the separate existing `add-qualified-tasn1.py` adds the exact five
qualified libtasn1 4.21.0 files (1,095 files, 63 library entries total).
This counts library selector copies, not 63 unique upstream projects.
The candidate stage producer also checks the canonical expected inventory
of every one of the 1,090 regular files (size and digest) before copying,
refuses Python optimized mode, and was replayed in a fresh directory with
byte-identical full selected manifest. A modified copied pkg-config file, an
outside-resume package and Python -O were rejected before output.
All 27 target pkg-config modules resolved with absolute include/library
flags inside the selected prefix. Actual top-level WPE found Tasn1 4.21.0
from its original finder and actual archive `930e363b...`; the prior
`Tasn1_LIBRARY` blocker is no longer present in this candidate.

The existing GIO static-init adapter is applied only after exact upstream
preimage checks. Use the actual normalized PIC backend at `/system/lib`
with explicit actual SSL and crypto hashes, not a dynamic GIO module or a
second static registry. Do not alter hostname/certificate verification,
trust policy, entropy, or process authority. The separate private CA/TLS
native fixture is not external HTTPS/WebKit acceptance. Production trust
store, real network/process isolation and public navigation still require
qualification. The five process-cohort patches were not applied to this
configured source candidate.

## Explicit visual-only scope

Modern WPEPlatform ON, legacy libwpe API OFF. The actual combined target
Wing C/Rust relocatable frontend imports modern `webkit_web_view_get_wpe_view`,
WPE view/display/buffer/toplevel/keymap and normal WebKit navigation symbols;
no legacy view-backend/loader API imports were found. This is not a full
frontend+engine link. Hardware DRM/Wayland/GBM and WebGL/GPU-process options are explicitly
off; the remaining Epoxy/EGL/OpenGL dispatch provider is not qualified
as an actual hardware renderer. JSC C-loop ON, JIT/DFG/FTL/WebAssembly OFF;
full ICU, CSS, JS, XSLT, JPEG/PNG/WebP and WOFF2 remain selected.

No video/audio/media-stream/WebRTC or GStreamer integration, hence no
playback or WebCodecs claim. Other explicit unavailable optional features:
ATK/accessibility bridge, speech synthesis, JPEG-XL, AVIF, LCMS color
management, automatic hyphenation, spellcheck, journald logging. This is
not full website feature parity or a stable production browser. Upstream
bundled real SysProfCapture is selected instead of the missing system
provider; this keeps the genuine source target, not a stub or a claimed
working tracing runtime. The actual `sysprof_memfd_create` object still
imports `syscall`, and Dunit `__NR_memfd_create=1145307432` is an
unsupported ENOSYS sentinel; the ring-buffer/profiler runtime is not
qualified, and no ABI or fake fallback was added. Documentation/introspection generators are off
for this cross-build. The complete effective option inventory is recorded
from the actual CMake cache; none of the mandatory initial WPE dependency
finders or target feature tests is bypassed.

Actual configure attempts: 01 host CMake loader `librhash.so.1` (no upstream
configure); 02 real missing ATK after all initial required target families
including Tasn1 resolved; 03 Flite; 04 GStreamer default-ON despite video
and audio being off; 05 missing system SysProfCapture; 06 actual bundled
provider configure/generate PASS. FreeType 2.15.0, WOFF2 1.0.2 and LibXslt
1.1.45 resolved. Actual C/C++ ABI links produced native x86-64 PIE ELFs,
interpreter `/system/lib/ld-musl-x86_64.so.1`, C needs libc.so only;
C++ needs the selected native libc++.so.1/libc++abi.so.1/libunwind.so.1 and
libc.so. Native 16-byte atomics required the real staged libatomic;
std::filesystem and libc++19+ probes passed. No `try_compile` cache answers
or host target-library search fallback. Upstream Bubblewrap defaults ON only
for Linux and OFF for Dunit; the candidate does not override the sandbox
option. Native browser process isolation is not yet qualified. The generated `build.ninja` has
23,431 named outputs/targets and 2,493 compilation commands. Those counts
are not compiled-object or engine completion counts.

## Replay the bounded candidate

The scripts are source-only. Restore/rebuild the **actual selected native
artifacts** recorded in `receipt.json` and source recipes first. The exact
raw candidate artifact pins deliberately fail on differing bytes; a future
legitimate candidate requires independently verified source/target/PIC
provenance and its own new explicit receipt, not changing the old pins to
make checks green. Artifact checkpoints from the work are identified by
SHA-256 in `receipt.json`, not committed binaries. Build logs/cache/actual
Ninja graph are evidence only and not a portable build cache.

Assume organization checkout root containing `Wing-Browser`, `Dunit-PB`,
`dunit-os`, `.cloud-tools`, and the separately prepared `.browser-work`
resume tree. The latter contains `assembly/stages`, `assembly/sources`,
`assembly/host-tools`, `network` and `sdk` as in the actual replay. The
current runtime layout and exact target/compiler artefacts are from
`../shared-toolchain/current-profile`; do not install older unadapted
localized ABI/unwind artifacts into the final shared runtime. Prepare the
actual genuine host-only generators CMake 3.31.6/Ninja, Ruby 3.3.8, Perl,
Python, gperf, unifdef 2.12, glib-mkenums and glib-compile-resources 2.84.4;
Bison 3.8.2/Flex 2.6.4 were available (their passed explicit variables
were unused by this final CMake graph). Scoping host loader libraries to
execution of the extracted CMake/Ruby/GLib host tools is not adding host
libraries to native CMake search roots.

```sh
ROOT=/absolute/path/to/organization-checkouts
R="$ROOT/.browser-work"
W="$R/assembly"
SDK="$R/sdk"
REC="$ROOT/Wing-Browser/wing/engine/native-platform/full-wpe-assembly"
P="$REC/modern-visual-candidate"
BASE="$SDK/full-wpe-assembly-work/prefix-modern-candidate-base"
PREFIX="$SDK/full-wpe-assembly-work/prefix-modern-candidate-tasn1"
SOURCE="$SDK/webkit-native-work/source-candidate"
BUILD="$SDK/webkit-native-work/build-modern-visual-bundled-sysprof-06"

# Fresh directories only; do not overwrite an existing verified stage.
python3 "$P/stage-modern-wpe-candidate.py" "$R" "$BASE" \
  --psl "$W/stages/libpsl-pic" --soup "$W/stages/libsoup"
python3 "$REC/add-qualified-tasn1.py" "$R" "$BASE" \
  "$W/stages/libtasn1" "$PREFIX"
# Mandatory exact file/receipt verification before configure; also recompute
# base inventory hash from both actual roots and all five Tasn1 identities.
python3 "$P/verify-selected-prefix.py" "$R" "$BASE" "$PREFIX"

# Check and extract the original WPE release, then apply the exact existing
# source adapters with zero fuzz. Verify GIO patch preimages against its
# proof.json before applying; do not activate unqualified cohort patches.
echo 'f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c  '"$W/sources/wpewebkit-2.54.5.tar.xz" | sha256sum -c -
mkdir "$SOURCE"
tar xf "$W/sources/wpewebkit-2.54.5.tar.xz" --strip-components=1 -C "$SOURCE"
for patch in \
  "$REC/../jsc-interpreter/webkit-dunit.patch" \
  "$REC/../jsc-interpreter/webkit-dunit-entropy.patch" \
  "$REC/../jsc-interpreter/webkit-dunit-stdio.patch" \
  "$REC/../memory-telemetry/wpe-2.54.5-dunit-memory-telemetry.patch"; do
  patch -d "$SOURCE" -p1 --fuzz=0 --batch --forward < "$patch"
done
(cd "$SOURCE/Source"; printf '%s\n' \
  '19052db9f9621cbedcbd4da6bdf725e176e859fb645a91a956b0f161400a22a1  WebKit/PlatformWPE.cmake' \
  'f427bdee3a8e94406808ea969e9d030785402478e0b1aeae085c1af255c2d871  WebKit/Shared/WebKit2Initialize.cpp' | sha256sum -c -)
patch -d "$SOURCE" -p1 --fuzz=0 --batch --forward < "$REC/gio-native-integration/dunit-gio-static-init.patch"

# Exact tested configure wrapper expects its path in resume/assembly.
cp "$P/configure-modern-visual.sh" "$W/configure-modern-visual.sh"
bash "$W/configure-modern-visual.sh" "$PREFIX" "$BUILD"
```

The actual first bounded `ninja` request for WebKit IPC generated headers
went through 7,618 graph actions (including real C++ compilation, not
just generators). At the first native compile fatal, bundled SysProfCapture
used `int32_t` in a header without including `<stdint.h>` under its non-Linux
path. `sysprof-stdint-include.patch` adds exactly the standard declaration
include. The exact original header preimage was checked against the pinned
WPE tar, patch applied with zero fuzz, the actual failing object recompiled
via Ninja 1/1 successfully as x86-64 ET_REL. No system API or tracer
behavior change. Continue the existing graph using that patch, with exact
preimage check, rather than restarting or masking next real compile errors:

```sh
(cd "$SOURCE"; printf '%s\n' \
  'c022c48d2701e915ea6956240187f97619b6feb45762d67a12d948a431e55758  Source/ThirdParty/libsysprof-capture/sysprof-capture-util-private.h' | sha256sum -c -)
patch -d "$SOURCE" -p1 --fuzz=0 --batch --forward < "$P/sysprof-stdint-include.patch"
source "$SDK/env.sh"
H="$W/host-tools"; N="$R/network/host-tools/root"
export PATH="$H/bin:$H/root/usr/bin:$H/meson-1.11.0/bin:$N/usr/bin:$PATH"
export PYTHONPATH="$H/meson-1.11.0:$N/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"
export BISON_PKGDATADIR="$H/root/usr/share/bison" M4="$H/root/usr/bin/m4"
export DUNIT_WPE_PREFIX="$PREFIX" DUNIT_WPE_BUILD_ROOT="$BUILD"
export DUNIT_SHARED_RUNTIME="$SDK/full-wpe-assembly-work/shared-toolchain/runtime-pic"
export PKG_CONFIG_SYSROOT_DIR="$PREFIX" PKG_CONFIG_LIBDIR="$PREFIX/system/lib/pkgconfig" PKG_CONFIG_PATH=''
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH OBJC_INCLUDE_PATH LIBRARY_PATH CFLAGS CXXFLAGS LDFLAGS CMAKE_PREFIX_PATH
ninja -C "$BUILD" -j1 Source/ThirdParty/libsysprof-capture/CMakeFiles/SysProfCapture.dir/sysprof-platform.c.o
ninja -C "$BUILD" -j3 \
  DerivedSources/WebKit/MessageNames.h \
  DerivedSources/WebKit/AcceleratedBackingStoreMessages.h \
  DerivedSources/WebKit/AcceleratedSurfaceMessages.h \
  DerivedSources/WebKit/WebProcessMessages.h \
  DerivedSources/WebKit/NetworkProcessMessages.h
ninja -C "$BUILD" -j3 WPEPlatform WebKit WPEWebProcess WPENetworkProcess
```

The last two graph targets are the real next gates; the complete engine,
process and page acceptance was not obtained at this receipt cutoff. Use
actual current generated config/DerivedSources for any process cohort
candidate TU test, never invented headers. Monitor disk/RAM; this machine
had 9 vCPU, 9.7 GiB RAM/no swap, about 11 GiB free disk at configure. Stop
on real compiler/loader/ABI errors or storage limit rather than deleting
proof or weakening policy. After a successful link, separately verify
native ELF, process lifecycle and IPC, single SDK-window local HTML/CSS/JS
page rendering/input/resize, certificate/DNS/egress policy and HTTPS
navigation, before claiming a real site screenshot. No Linux-host renderer
bridge or component-test screenshot qualifies the browser.
