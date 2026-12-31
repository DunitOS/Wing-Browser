# WPE native Dunit x86-64 User-Agent identity

**Bounded real WebCore native User-Agent qualification, not a WebKit page or
whole-browser startup proof.**

The first real selected static Wing UI guest reached its authenticated DWM
window and actual SDK presentation, then exited SIGABRT before its WPE
engine-mapped marker. A native kernel diagnostic was
`invalid syscall number: 1145307186` (`0x44440032`, Dunit-musl `__NR_uname`).
The current native ABI has no `uname` system identity interface. The actual
linked WebCore UA path called this unsupported syscall, ignored its result,
then passed the untouched `utsname.sysname` and `utsname.machine` stack
fields to `unsafeSpan`/`strlen`. The existing first-UA RFC validation has an
actual abort branch; this is a concrete correctness defect and a plausible
cause of that guest abort, **not an independently proven diagnosis of the
whole UI crash**. The first UI failure's exact input/serial hashes are in
`proof.json`.

## Exact upstream source change

Apply `native-ua-source.patch` only to the two exact `preimages.sha256`
files (zero fuzz; whitespace-clean zero-context representation of the exact
contextual primary source patch), then verify `postimages.sha256`. The official WPE 2.54.5
archive SHA is `f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c`.

- `UserAgentGLib.cpp`: explicit native `OS(DUNIT)` platform `DunitOS` and
  actual `CPU(X86_64)` architecture `x86_64`, with no native OS release
  invention or default Linux/X11/Android claim. Other target architectures
  report unknown architecture. Existing per-site `UserAgentQuirks`, standard
  WebKit/Safari compatibility tokens and non-Dunit successful paths remain;
  generic Unix failed `uname` reports `Unknown` without reading its output.
  The genuine RFC UA validator and abort assertion are untouched.
- `WebKitProtocolHandler.cpp`: internal OS diagnostic reports the known
  native compile target and explicitly unavailable runtime release; other
  Unix builds check the return before reading any `utsname` contents.

No new syscall, libc/kernel identity shim, ABI change, spoofed release,
validator bypass or fake browser response. This is native source handling of
an unsupported API, not an implementation of POSIX `uname`.

## Actual target and guest gates

Two corrected real C++23 translation units compiled using the actual selected
native WPE graph and generated headers. Both no longer import `uname`; the
native User-Agent object still imports the genuine WebCore validator/abort.
The standalone native control uses the real patched UserAgent, unchanged
UserAgentQuirks, actual HTTPParsers/RFC7230 and 355 actual same-graph WTF and
bmalloc object owners (357 existing graph objects total). It initializes
actual WTF, validates the exact default and actual branded UA, and compares
real WebKit compatibility tokens. Actual native static LLD link PASS and a separate fresh `build-control.py`
replay produced a byte-identical native ELF. Official
Dunit ELF checker PASS (4 LOAD, 10288 symbols, x86-64 ET_EXEC), existing exact
1 MiB main-stack PT_NOTE PASS. Exact ELF 3,308,016 bytes, SHA
`8d709ee9404df1100dbfcccfc1cd07c58ee6cb1b75be7f51b798a3858309c3c6`.

First official QEMU run on the actual native Minimal overlay executed this ELF
and returned 0 with clean VFS, actual correct default/branded validation and
zero uname sentinel. Its formal strict marker budget failed on one literal:
the native stdout framed the final apostrophe in the next `[STDOUT]` record.
No code or binary was changed. The identical ISO was rerun with exact complete
literal plus the observed contiguous newline and `[STDOUT] ` prefix, preserving
all remaining required/forbidden checks. Official harness **exit 0; 5 required,
4 forbidden, zero missing/hits**. The independent parser reconstructed the full
original literal; both full normalized serial logs are byte-identical.

```
Mozilla/5.0 (DunitOS; x86_64) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/60.5 Safari/605.1.15
```

This is the actual WebCore default UA string; the fixture also calls and
validates the branded form. Exact embedded app matched the native ELF.
Zero `1145307186` (`uname`) in both runs. Two pre-existing allocator `brk`
sentinel diagnostics `1145307140` and compatibility-only `AT_RANDOM` occurred;
no cryptographic/RNG claim. Actual no-NIC, 1 GiB TCG fixture; not a public URL
or real WPE rendering test. First formal failure and successful replay are
retained in `receipts/`, with full serial encoded losslessly as Base64; decode
and compare their `proof.json` exact SHA. Display console/receipt text has
host path prefixes and trailing whitespace normalized.

## Reproduction on a fresh output directory

Use the already built **actual selected native WPE graph** and exact native
SDK/prefix/runtime that created the pinned objects, not a Linux host build.
The following script verifies two source pre/postimages, compiles genuine
UA/diagnostic/quirk TUs and witness with the graph's actual compile options
(removes only PCH accelerator for the isolated copies), checks all 357 existing
native graph object bytes and all selected archive hashes/order, then links
actual native static witness in separate scratch. It never writes to the
original source, stage/dependency prefix, or build graph. It accepts both the
original exact pair and the already patched exact pair, but rejects mixed or
unknown preimages. All selected-role archive bytes are pinned; there is no
host dependency fallback or substitute library.

```sh
python3 build-control.py \
    --sdk "$SDK_ROOT" --source "$WPE_SOURCE" --build "$WPE_BUILD" \
    --prefix "$SELECTED_NATIVE_PREFIX" --runtime "$DUNIT_SHARED_RUNTIME" \
    --out "$SDK_ROOT/webkit-native-work/ua-witness-fresh" \
    --dunit-os "$DUNIT_OS_ROOT"
python3 ../wpe-selected-font-stack/verify-selected-main-stack.py \
    "$SDK_ROOT/webkit-native-work/ua-witness-fresh/native-ua-witness-v2"
```

The QEMU owner used the official DunitOS `tools/qemu_test.py` with explicit
`limine_minimal.conf`, the exact selected `/app/wing_native_ua` ELF overlay,
no NIC, 1 GiB RAM and `markers.json`, retaining the original failure separately.
See `proof.json` for actual kernel, archive, ISO, app, source/object/archive and
raw serial hashes. Never treat this bounded UA proof as successful WebKit
WebView startup, child-process lifecycle, HTML render, input, TLS or public
site navigation qualification.
