# Native Skia SDK content surface

This source-only component combines the separately qualified Skia CPU profile
and single-window Dunit SDK witness. It is not a WebKit renderer, HTML
implementation, WPE process launcher, or production Wing integration.

`wing_skia_paint` wraps the caller-owned unpublished SDK ARGB8888 pixel rectangle
with a real Skia BGRA premultiplied raster surface. The header is excluded
from the surface; the callback is synchronous and the surface is destroyed
before the SDK publishes its frame. No second window, no second graphics
session, no intermediate raster copy, and no transfer of allocator ownership.
The drawing callback must not retain the canvas or create a snapshot that
escapes the draw. This initial direct-buffer path is x86-64 only.

Use the actual pinned native Skia and sealed mixed SDK artifacts from
`../skia-cpu` and `../wing-native-mixed` to run `build.sh`. The
witness checks each content and chrome pixel after real Skia draw/clip/
translate, and the existing SDK witness tests native draw, key, resize,
close and owner lifecycle. `check-screenshots.py` independently checks
native compositor screen captures. It does not imply webpage rendering,
GPU acceleration, or an end-to-end WPE WebKit port.

## Observed native run

The actual target ELF ran with 256 MiB in x86-64 QEMU on the published
Dunit kernel. The initial 320×200 content and resized 1022×608 content
matched every pixel in the unpresented SDK frame; the SDK chrome matched
all 6,400 and 20,440 pixels respectively. Physical A input, maximize,
repaint, close, C++ destructor and GUI client reap all passed. Independent
screen capture confirms the rectangle, with 73 darkened pixels in the
last two rows of the maximized screen where the desktop dock decoration
overlaps; no matching content or chrome pixels remain upon close.
The first attempt timed out at the harness's unrelated terminal-ready
marker; use the GUI ready marker shown below.

Run the linked binary using the existing single-window SDK fixture
(put it at the fixture app path, updating the launcher manifest), and
run the existing DunitOS QEMU harness with `--mem 256M --ready-marker
'gui_server: desktop ready' --boot-timeout 120 --timeout 230` and the
included markers. Resolve the three QMP screendump filenames into the
local test directory. Then run `python3 check-screenshots.py <test-directory>`.
See proof.json for exact hashes and bounded test coverage.
