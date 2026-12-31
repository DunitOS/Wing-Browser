# Wing native shared WPE integration inventory

Source inspection only; no build, link, QEMU, native execution or Internet check
was performed for this candidate. This is not a packaged browser. The independent
full WPE shared target must build/install first. No component-test milestone is
substituted for the requested whole browser.

## Authoritative inputs

- Wing-Browser/main: `6f54015328fe67c59960f05a2101a3fd711baa33`.
- dunit-os/main: `11dba33a6b84521d70632439bb29e1238e294103`.
- Actual upstream WPE WebKit 2.54.5 source:
  `dunit-resume/webkit-native-work/wpewebkit-2.54.5/Source`.

## Existing production and candidate code

| File / group | Observed state |
|---|---|
| `wing/src/main.rs`, `view.rs` | Native Rust SDK window, toolbar, tabs/model, content rectangle. Window event loop and paint closure own all native GUI access. |
| `wing/src/web.rs`, `frame.rs` | Production still uses BrowserClient to POST open/click/key/scroll/poll to host HTTP 10.0.2.2:19761/view and decodes fixed-size DSW1 frames. Not native WebKit. |
| `wing/tools/build.sh`, `Cargo.toml` | Production standalone SDK Rust executable, custom x86_64-unknown-none target, static ELF verifier. Not musl C++ CRT nor dynamic WPE link. |
| `wing/engine/native-platform/content.c/.h` | Real WPEPlatform GObject Display/View/Toplevel; same owner thread, one view and one toplevel, logical connection only. Genuine SHM ARGB8888 render and buffer lifecycle. Resize, visibility, focus and physical input. |
| `blit.c/.h`, `keymap.c/.h`, `keymap-data/evdev-pc105-us.xkb` | Bounds-checked viewport copy; real XKB serialized map and interpretation. |
| `wpe-platform-runtime/` | Standalone native WPEPlatform witness. Not part of production Wing or full WPE library. Do not mix its separate object/archive profile with full WPE. |
| `mixed-runtime/` | Actual prior C/musl CRT + bundled Rust staticlib witness: private single Rust export and no duplicate CRT/allocator. This is a build architecture precedent, not a complete native production Wing executable. |

## Upstream actual API and proposed C ABI

`WebKit/UIProcess/API/glib/WebKitWebView.cpp` defines the construct-only
`display` property of type WPE_TYPE_DISPLAY. `WebKit/UIProcess/API/wpe/WPEWebViewPlatform.cpp`
constructs the real WPEView from that display, not an already constructed view.
The default CREATE_VIEWS_WITH_A_TOPLEVEL setting is true. Upstream's
`Tools/TestWebKitAPI/Tests/WebKit/WKWebView/glib/InspectorTestServer.cpp`
uses this same property. The proposed bridge only creates a native WingDisplay,
then uses the true public API with explicit display. It does not allocate another
SDK Window or call a default platform fallback. The upstream public include
`<wpe/webkit.h>` exposes WebKitWebView load/navigation/state APIs. Public WPE
headers expose get_display/get_wpe_view/mapped/toplevel/primary calls.

Copy the three files under embed/ into
`wing/engine/native-platform/embed/` relative to the existing native-platform
sources. `wing-native-engine.c/.h` is a small C ABI for the Rust owner:
explicit create, bounded GLib dispatch, navigate/history/stop/reload, state
with copied strings, dimensions/visibility/focus, physical input and close.
The engine owner and its callback are thread-affine; borrowed ARGB must be
consumed synchronously. Return 0 only for the matching actual SDK frame after
draw completes. No Rust GObject layout, no invented API. The candidate has a
single engine per process and is not yet a multi-view tab implementation.
All calls, failures, lifetime and matching ABI still need whole-browser
verification after full WPE assembly.

`embed/CMakeLists.txt` describes a PIC static C adapter archive linked as
an interface to the actual installed shared WPE runtime. Preconditions:
Dunit cross-toolchain with target-only include/library/package resolution;
installed target prefix `<stage>/system`; target-only pkg-config environment
`PKG_CONFIG_SYSROOT_DIR=<stage>`, `PKG_CONFIG_LIBDIR=<stage>/system/lib/pkgconfig`,
empty PKG_CONFIG_PATH. Stage must contain actual native installed
`libWPEWebKit-2.0.so` and installed `wpe/webkit.h`,
`wpe-platform/wpe/wpe-platform.h` under `include/wpe-webkit-2.0`.
Upstream generates `wpe-webkit-2.0.pc` and `wpe-platform-2.0.pc`
for the same DSO; no standalone WPEPlatform archive. Version checks pin
WPE 2.54.5 and xkbcommon 1.13.2. Build-system candidate is unconfigured and
uncompiled, intentionally not a new WPE component test or a substitute DSO.

## Remaining production Rust integration

1. Refactor the production SDK window owner into a Rust staticlib entrypoint
   called once by a real C/C++ musl executable CRT. Follow the established
   mixed-runtime method, with one sealed Rust entrypoint, private allocator and
   no duplicate SDK _start or C runtime. Rust must call only the reviewed new C
   ABI plus SDK runtime imports. Stage actual native WPE shared runtime,
   dynamic dependency closure and resources, including the matching upstream
   WebProcess and NetworkProcess executables in the configured native libexec
   path. Do not use the host transport even on error.
2. Replace production Web's network/poll/DSW1 path with the actual engine
   lifecycle. Keep SDK chrome and native tab/address UI. Extract content
   geometry from the existing layout, not a separate window. Draw using
   existing content blit into the matching actual SDK frame, without retaining
   borrowed pointers. SDK Window::draw may retry its closure: reset per-call
   copy state, check live content geometry each retry, report success only
   after a matching real draw completes, and refuse mismatched frames. Queue
   resize separately outside the callback; no re-entry into WebKit while
   rendering. The source-only bridge does not hold a Rust owner or pixels.
   SDK Frame::defer is internal, not an app API.
3. Pump GLib on the same live SDK owner thread, outside an active frame
   borrow; consume native page URI/title/progress, update native chrome
   without re-entering WebKit from its render callback. Propagate actual
   load/process failure rather than pretend success. Native close must first
   destroy WebKit WebView then release display; maintain owner lifetime
   through callback completion.
4. Forward content-local pointer motion/leave, actual button press and
   matching release, scroll, focus transitions and physical key press/release
   using negotiated SDK event data. Existing GUI Input has kinds IN_UP
   and IN_KEY_UP, real pointer modifier field, and keyboard modifier mask
   1/2/4/8. The previous host cooked-char path is not a physical key
   implementation; preserve native scancode semantics including extended-key
   limitations. Do not fabricate unsupported physical codes. Keep chrome
   navigation/editing keyboard ownership distinct from page focus.
5. Current adapter is CPU SHM, one view, no real WPEScreen enumeration,
   DMA-BUF/EGL/provider/clipboard. Upstream ScreenManagerWPE queries primary
   display and handles zero screens; SystemSettingsManagerProxy uses primary
   settings. Screen/scale/DPI must eventually use real SDK values (not
   invented physical display info), and multi-view implementation is separate.
   Existing render only supports 4096x4096 maximum and exact dimensions,
   ARGB8888 tightly validated. No claim about GPU/accelerated rendering.

## System/process/network gates

Full WPE must use genuine matching native shared C++ runtime and PIC
dependency closure, not the earlier generic JavaScriptCore objects.
Upstream AcceleratedBackingStore maps a real ShareableBitmap handle
ReadOnly and creates WPEBufferSHM ARGB8888. That matches the consumer adapter
but needs actual upstream producer backing and authorized private native IPC.
Existing read-only sealed snapshot proof does not implement generic writable
SharedMemory allocation or transfer. Existing private inline ConnectionGLib
profile rejects out-of-line and attached messages. Existing native GIO process
witness is not actual WebProcess/NetworkProcess lifecycle. Existing Soup POSIX
compatibility only proves fail-closed behavior; it does not give a new network
grant or prove Internet HTTPS. These are explicit runtime constraints, not
candidate workarounds. No broad descriptor passing or permission changes.

This candidate intentionally neither reads nor retries any previously denied
integration operation. Do not reinterpret it as permission to do so. No
network guest or production link was performed. The completion criterion
remains actual WPE-native page rendered in the existing Wing SDK viewport
with no host fallback, not this source-only bridge or any isolated witness.
