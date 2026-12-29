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

## WebKit architecture

The DunitOS application sends URLs and input events through the SDK's
`BrowserClient` to the isolated `browser_netd` service. A local Linux host
process renders real pages using WPE WebKit 2.0 and WPEBackend-fdo. The host
bridge returns compressed BGRA shared-memory frames, which the guest decodes
and draws into the Dunit-WM window. The client runs natively on DunitOS;
WebKit currently runs on the QEMU host. A standalone WebKit port to the
DunitOS ABI is not included in this repository.

The shell's model, window/input loop, appearance, rendering and frame
transport are separated in `src/model.rs`, `src/main.rs`, `src/theme.rs`,
`src/view.rs` / `src/paint.rs`, and `src/web.rs` / `src/frame.rs`,
respectively.

## Running the host engine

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

## Live images and verification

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

## Controls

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

## Building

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
