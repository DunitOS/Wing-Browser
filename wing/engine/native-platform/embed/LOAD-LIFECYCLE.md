# Native main-frame load observation

This is a change to the single-window **native candidate**, not the shipping
host bridge. A navigation request, a load event and a presented frame are
different observations. None proves the other two.

## Behavior

The WPE adapter subscribes to `load-changed`, `load-failed` and
`web-process-terminated` on its actual WebKitWebView. It samples the URI at
main-frame commit/finish; a provisional or unrepresentable URI cannot silently
become the displayed origin. The SDK chrome updates the address and page title
without issuing another request, disturbing edits or adding a redirect as a
second Back entry. The UI shows an error on failure and discards stale pixels.
WebKit emits FINISHED after a failure too: that never clears the error. A
failed request may be retried; an abnormal WebProcess termination remains
terminal for this session. TLS verification behavior is unchanged.
The C display gate blocks presentation immediately on STARTED, failure,
termination and an unrepresentable committed URI, before the next Rust state
poll. The public signals have no per-navigation identifier. For overlapping
loads a late failure is handled conservatively as failure of the active load,
not guessed away by comparing a URL; same-URL races and their recovery
require real-engine qualification. Same-document navigation without a load
event is outside this scope. No per-document frame identity is asserted.

## Verification on 2026-12-31

- Base Wing `0879ae6`, preserved production model pin `6f54015`, DunitOS
  `11dba33a`, musl `ecf96b8b`. Upstream WPE 2.54.5 source archive SHA-256
  `f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c`.
- Compiled the full C adapter and the actual content, blit and keymap sources
  with native `dunit-cc -std=c17 -O2 -Wall -Wextra -Werror -fPIC`. The WPE 2.0
  API headers were generated independently from release source using upstream
  `generate-api-header.py`, unifdef, version templates and glib-mkenums:
  WPEPlatform + 2022 GLib API, no legacy libwpe API. Includes were Dunit musl,
  native-configured GLib 2.90.3, Soup 3.8.2 and xkbcommon 1.13.2 headers.
  Compiler dependency files cover 462 paths; no host system includes.
  This is a target **object compile**, not a configured/installed WPE runtime.
- Ran `frontend/prepare-source.sh`, then the locked offline Cargo release build
  from [frontend](frontend/README.md) with the actual x86-64 SDK target and
  nightly 2026-12-30. Applied the existing mixed-runtime linker script and
  objcopy sealing. The relocatable exports only `wing_sdk_native_run`, retaining
  exactly the 16 native imports listed in the earlier compile receipt.
- `ld.lld -r` with that Rust object and the four actual target C objects
  resolves **all** private `wing_*` imports. There are still **108** undefined
  external symbols; this is neither a final link nor a runnable browser.
  SHA-256: Rust sealed object
  `703dd299fcf71165ba66d0ac4b3e7549868aa4e425cc375afc62aa8d944feacd`;
  C engine `315d14ed7b06e764bc192bd3e879fd9dc3cdb681488a23d406bb887985ad53bf`;
  combined relocatable `f503ce7a784525e28d81306f54a29441e442356a353ef906ac5a33e6b9be9464`.
- `cargo test --manifest-path wing/tests/Cargo.toml --locked --offline`: 8
  passed, including original/redirect/Back history, no duplicate page
  navigation entry and edit preservation. The C helper regression is directly
  runnable: `cc -std=c17 -Wall -Wextra -Werror -pedantic native-load-check.c
  -o /tmp/wing-load-check && /tmp/wing-load-check` from this directory.
  The same helper linked against Dunit musl and passed the OS ELF validator
  (4 LOADs, 233 symbols; SHA-256
  `6ccc38d228b9a9f9976445f7c12b1e0cf94ec946d31e5df1a4997528fe5ea450`).
  Ran the helper in the official `tools/qemu_test.py` Minimal developer
  overlay (TCG, 1 GiB, NIC disabled). Harness exit 0; serial reports
  `[EXEC] /app/wing_loadcheck returned code=0` followed immediately by
  `[PROCESS-RUN] VFS handles clean`, with no panic, user fault, assertion or
  handle leak. Combined developer ISO SHA-256 `4c6216f4eb948b7b69c9be71ec4c44c19844be47f7b61917b9fa4a2b1d963511`;
  raw serial SHA-256 `7972d8d120c7be8d153c8bc16d91714cd806f3859d556be2a78e3f457d4bfd54`.
  This unit does not construct WebKit or emit WebKit signals.

## Next real browser gate

Use the installed native shared WPE and both real subprocesses with the
existing private authorization. Verify a redirect from one local test URL to
another, a genuine load error, retry, resize/input, and controlled child
termination under the ordinary Dunit QEMU harness. Correlate committed URL
and title with an actual, dimension-matched SDK draw from the native content
producer. Then do the same for externally validated HTTPS and capture the
guest display. Neither `load-changed(FINISHED)` nor a stock WebKit
`AcceleratedSurface::FrameDone` alone proves a page was shown: the [WPE
backing store](https://github.com/WebKit/WebKit/blob/wpewebkit-2.54.5/Source/WebKit/UIProcess/wpe/AcceleratedBackingStore.cpp#L179-L193)
also sends FrameDone for a missing buffer and on render failure.

The stock [SHM producer](https://github.com/WebKit/WebKit/blob/wpewebkit-2.54.5/Source/WebKit/WebProcess/WebPage/CoordinatedGraphics/AcceleratedSurface.cpp#L369-L410)
publishes its bitmap handle at allocation, then writes new pixels each frame.
A sealed copy at allocation stays immutable and cannot serve this purpose.
The existing Web→UI control channel would need an expressly integrated
frame-publication path restricted to its existing participants; the
Web↔Network pair is not a display channel. For example, a bounded native
producer can snapshot completed pixels into ≤64 KiB attachments. The actual
UI backing store would need to validate geometry, size, offset, sequence and
surface lifetime, release each received handle, discard incomplete/stale
generations and present a complete atomic frame. The eight-packet direction
limit requires backpressure, not a spin loop or unbounded handle retention.
Preserve existing buffer release semantics and fail closed on peer/resize
events. No such protocol, generic FD transfer or privileged bypass was added.
