# Wing

A native browser shell for DunitOS x86_64. The crate, application ID and
binary are named `wing`. It uses Rust nightly, `no_std + alloc`, the Dunit
Rust SDK, an ARGB window managed by Dunit-WM, the system font and
`dunit_svg`. The guest application requires Dunit-WM; it does not depend on
Qt, GTK or Wayland in the guest.

Development follows the
[Dunit OS contributor contract](https://github.com/DunitOS/dunit-os/blob/main/.github/contributors/CLAUDE.md).
Use the native SDK and compositor contracts, and distinguish host-side tests
from native runtime verification.

## WebKit architecture and qualification

Wing has two explicitly separate development profiles. The native target uses
WPE WebKit 2.54.5 inside the DunitOS guest (WebProcess, NetworkProcess and
Wing UI), with a CPU shared-memory content surface presented by the existing
Rust SDK window. The legacy Linux host bridge below remains a development
profile; it is not the native engine or a supported release fallback.

The [selected native integration and qualification record](engine/native-platform/wpe-selected-graceful-close/README.md)
documents the exact source, image/role hashes, and acceptance results. At the
recorded OS revision `4823dfa`, the controlled HTML/CSS/JavaScript load, input,
reload and graceful close passed with all three guest roles exiting zero. A
separate real Google HTTPS load and reload presented page pixels, but failed
its strict close gate: Network exited zero, Web received SIGABRT and UI
returned EIO. The abort location is not established. This is a genuine
native rendering milestone, **not a stable public browser release**.

The selected profile is a default-off developer build with one active WebKit
view, CPU rendering, an interpreter and a private scoped role lifecycle. Its
exact source patch chain is tracked here; the original compiled native roles,
paired images and raw captures must be supplied by their producers. See the
[reproduction and acceptance instructions](engine/native-platform/wpe-selected-graceful-close/README.md)
before attempting a new qualification run. The public HTTPS gate requires
KVM; a controlled local TCG run is a different test, not a substitute. Keep
both gates strict and distinguish a successful host test from a guest run.

The separate [native CPU media handoff](engine/native-platform/wpe-native-cpu-media-handoff/README.md)
records the actual locally qualified direct VP8/Opus playback, native PCM service,
muxed MediaSource fragments, pause/seek/EOS and orderly closure in CPU-only TCG.
Public Google/YouTube, independent tabs/history, downloads, persistence, GPU,
accessibility and a genuine bounded replacement remain separate gates. The actual
local result is not a public-site or release claim.

The shared shell model and chrome are in `src/model.rs`, `src/theme.rs`,
`src/view.rs` and `src/paint.rs`. The selected guest frontend is in
`engine/native-platform/embed/frontend`; `src/main.rs`, `src/web.rs` and
`src/frame.rs` are used by the legacy bridge profile.

## Running the legacy host engine

On Linux with WPE WebKit 2.0 installed, run the following in separate
terminals from the `wing` directory:

```sh
# Debian 13
sudo apt install python3 libwpewebkit-2.0-1 libwpebackend-fdo-1.0-1 libgles2
python3 engine/server.py

# Local test page
python3 -m http.server 19762 --bind 127.0.0.1 --directory engine/demo
```

The service listens only on 127.0.0.1:19761; the guest reaches it through
QEMU's host address 10.0.2.2. The bridge hosts one active WebKit view.
Switching to a tab with another URL reloads that URL instead of preserving
independent live WebKit sessions. Address navigation, links, JavaScript,
basic keyboard input, mouse clicks and scrolling are forwarded to the engine.
The shell keeps navigation history until it exits.

To try the local page in the browser, enter the explicit URL
`http://127.0.0.1:19762/` and click **See the night**.
`python3 engine/test.py` tests the real host WPE service and replaces its
active page; it is not a guest UI test.

This is an experimental bridge for one trusted local VM. It is not
authenticated, and the host can see the page content and input. Do not expose
the ports or use it for passwords or private data. A frame request can block
the interface for up to six seconds. The WebKit viewport is fixed at
1024 x 512; frames compressed to more than 1,000,000 bytes, guest audio,
smooth video playback and file downloads are not supported.

## Legacy host-bridge live images and verification

The demo builds separate dark and light Live ISOs for QEMU BIOS and ordinary
VGA, using Dunit-WM system profiles with Iris wallpaper. It adds Wing to
the application list, autostarts it and pins it in the dock alongside system
applications. The Terminal window is sized for the two-column dufetch
display. The distribution and its existing `gui_browser` are unchanged.

For contributor runtime verification, use the main OS QEMU harness rather
than manual QEMU commands. After building the ISO and starting the host
engine, a bounded GUI startup smoke can be run with:

```sh
python3 "$DUNIT_OS/tools/qemu_test.py" \
  --iso "$DUNIT_OS/build/wing/wing-dark.iso" \
  --accel tcg --cpus 2 --mem 1024M --qmp-transport stdio \
  --qemu-arg=-nic --qemu-arg=user,model=e1000 \
  --ready-marker "gui_server: desktop ready" \
  --require-marker "wing: SDK window ready" \
  --forbid-marker "[PANIC]" --forbid-marker "[USER-FAULT]" \
  --boot-timeout 120 --timeout 220 --settle 4
```

Use `wing-light.iso` for the light variant. The startup smoke proves only
that the native shell opens; actual WebKit page navigation and input require
their own guest test. The command above is a proposed verification
invocation, not a new test result.

In `theme = "system"` mode, the application reads the active desktop profile
and Dunit SDK colors. It refreshes the theme when focus returns or on F5.
Set `theme = "dark"` or `theme = "light"` in
`/persist/config/wing.toml`. The sidebar's theme switch remains available.
Dunit-WM draws the wallpaper and window frame. The old native appearance
and toolbar editor is removed; an internal WebKit settings page is not
implemented yet. Edit the TOML configuration to customize appearance.

## Legacy shell controls

The selected native profile currently limits tab actions to one view; the
legacy shell supports the controls below.

- Ctrl+T, Ctrl+Tab and Ctrl+W create, switch and close tabs.
- Ctrl+L opens the address field even when it is hidden from the toolbar.
  Alt+Left, Alt+Right and Alt+Home navigate.
- Ctrl+D toggles the current bookmark; Ctrl+B opens bookmarks and
  Ctrl+H opens history.
- When quick access is enabled, the central plus adds a shortcut.
  The tab-strip plus opens a tab.
- F5 or Ctrl+R reloads the active page and rereads
  `/persist/config/wing.toml`. The compact layout is in
  `assets/default.toml`; the sidebar and centered-search layout is in
  `assets/air.toml`. Copy the desired appearance fields to the profile while
  retaining your shortcuts and bookmarks. Bookmark, theme-switch, sidebar
  and shortcut changes are saved immediately. Obsolete native-settings menu
  entries in copied older profiles are discarded when parsing. TOML is
  serialized without comments. Invalid configuration is not
  overwritten and leaves the current configuration active; at initial
  startup, a parse failure selects defaults. Without persistent storage,
  Live settings last only until reboot.
- The side rail supports up to six actions; the address field can only be
  placed on the top toolbar. Limits are four quick shortcuts, 32 bookmarks
  and 24 tabs.

## Building the legacy host-bridge shell

For the separate selected native WPE build, follow its pinned source and
producer instructions linked above.

The original project documentation records verification with DunitOS
`d5b2f9cc5ac157a24132929414e6e201c3fa940e`, Dunit-WM
`12d77026e72b013d04a655b91c6554957f420747`, rustc nightly 1.103.0
(`543beefeb`) and QEMU 10.0.13. Required tools include the DunitOS build
dependencies, Rust nightly with rust-src, LLVM tools, NASM, LLD, GCC,
xorriso, mtools, dosfstools and Python 3.

From `wing/`:

```sh
git clone https://github.com/DunitOS/dunit-os.git ../dunit-os
export DUNIT_OS="$(realpath ../dunit-os)"
git -C "$DUNIT_OS" checkout d5b2f9cc5ac157a24132929414e6e201c3fa940e
git -C "$DUNIT_OS" submodule update --init --recursive

cargo test --manifest-path tests/Cargo.toml
tools/build.sh
(cd "$DUNIT_OS" && make iso-dwm)
tools/demo.sh
```

`tools/build.sh` stages the crate under `$DUNIT_OS/build/wing` to use the
SDK from that OS checkout, builds `core,alloc` for the Dunit userspace
target and verifies the ELF with `tools/check_userspace_elf.py`.
The resulting application is `build/wing/overlay/app/wing`, relative to
the OS root. `tools/demo.sh` produces `build/wing/wing-dark.iso`
and `build/wing/wing-light.iso` without an installer, using the
already-built kernel and DWM applications.
