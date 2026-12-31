# Native production frontend candidate (source only)

Replaces the production binary entry point with Rust staticlib
`wing_sdk_native_run`, retaining actual production model/paint/theme and a
modified actual view implementation from authoritative Wing main
6f54015328fe67c59960f05a2101a3fd711baa33. The C++ main owns the real musl
CRT exactly as the existing mixed-runtime proof does. No host BrowserClient,
DSW1 decoder, frame host, second SDK Window, or fallback in this candidate.

- `native_web.rs`: exact C ABI including bounded state copies and checked
  ARGB viewport snapshot, no copied/guessed public WebKit object layout.
- `native_owner.rs`: callback owns only a stable SDK owner; actual
  Window::draw with final retry result, actual native blitter and existing
  toolbar/overlay painting. The input SHM is borrowed only during callback,
  a bounded owned copy supports subsequent chrome redraw. No WPE pointer
  is retained. The successful callback return requires the matching pixel
  copy plus actual SDK draw completion. If geometry changes, refuse the
  frame; do not claim a mismatched render. Window::try_draw errors poison the
  SDK session, so ordinary resize mismatch is not converted into such error.
- `native_session.rs`: handle and Owner are disjoint, no Rust owner borrow
  spans FFI dispatch; synchronous callback alone accesses the stable Owner.
  Close releases the C engine before closing the single SDK window. The one callback-target allocation is retained until process termination
  even after successful close, with the Window removed; any later callback
  refuses. This avoids stale callback targets from process-global WPE refs.
  One-shot lifecycle; bounded one-owner process allocation.
- `view.rs`: actual production view with shared content_top, actual render
  status and native loading/status wording. No host wording.
- `lib.rs`: existing production native config/theme/chrome behavior with
  native load URI, resize, bounded GLib dispatch, committed URI/title state,
  page focus, physical pointer press/release, and limited physical
  keyboard press/release. Rejected addresses stay in the application and
  display an error; unrelated Ctrl/Alt combinations preserve page focus. Multi-view tab actions explicitly report unsupported
  until upstream native adapter supports multiple views.
- `Cargo.toml`, `main.cpp`, `prepare-source.sh`: staticlib profile and
  source-only staging. No changes to authoritative repository.

## Full native build boundary

The normal mixed-runtime Rust compilation precedent is the actual
x86_64-unknown-none SDK target:
`cargo build --locked --lib --release --target <DUNIT_OS>/userspace/x86_64-unknown-none.json -Z build-std=core,alloc -Z build-std-features=compiler-builtins-mem -Z json-target-spec`.
The actual prior mixed-runtime `staticlib.ld` and linker/objcopy sealing
technique should retain only `wing_sdk_native_run` as the Rust export.
Unlike the prior no-undefined witness, now exactly the explicitly used
`wing_content_blit_argb` and `wing_native_engine_*` C ABI imports must be
resolved by the new native adapter in the full native executable. Do not
allow arbitrary unresolved imports or mix CRT/allocators. Final C++ CRT
link must use the matching genuine dynamic native runtime path (not the older
static executable link wrapper), adapter and full installed native WPE.
The final dynamic ELF validator, needed native DSO closure and actual
WebProcess/NetworkProcess resources must agree with the full build.

The historical Rust frontend was compiled against the preserved Dunit SDK GUI fixture
with the actual custom x86-64 SDK target and locked offline Cargo dependencies.
The resulting relocatable object exposes only `wing_sdk_native_run`, with 16
unresolved imports, all explicit native engine/blitter C API symbols. The
linked native WebKit shared library, final executable and browser page execution
were not covered. `frontend-compile-proof.json` describes that earlier revision.

## Deliberate incomplete areas; no fabricated behavior

- Existing WPE Display has one view. Tabs are visibly single-view only;
  real multiple independent WebKit sessions still need native adapter work.
- Production model's own Back/Forward URI history remains the existing
  model and triggers native load URI; not claimed as actual WebKit session
  state/history restoration. Actual engine navigation/stop/reload APIs
  available for future proper model integration.
- The adapter observes WebKit's main-frame `load-changed`, `load-failed` and
  `web-process-terminated`. A load failure remains failed after FINISHED;
  process termination is terminal for this session. The address and title
  reflect actual committed top-level loads, including redirects. Editing
  stays under the user's control. Same-document History API changes that
  emit no load event are not synchronized. A committed or finished load is
  not a rendered frame, proof of TLS policy, or success of subresources.
  See [load lifecycle verification](../LOAD-LIFECYCLE.md).
- Input forwards negotiated event fields and matching press/release. Base
  PC keys only; the SDK scancode representation does not expose a proven
  extended-key mapping from the inspected source. Keypad/extended and
  complex keyboard/IME are not claimed. Physical key mapping must be
  checked against actual SDK and XKB map in whole-browser verification.
  Page focus and chrome focus are separate; focus loss retires input ownership.
- Native C content rectangle is SHM CPU only; actual WebProcess producer,
  private native process/IPC/authorized network runtime constraints remain
  exactly as described in ../INTEGRATION.md. No earlier denied operation or
  permission expansion is part of this candidate.
