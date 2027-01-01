# Isolated native Wing CPU media test (developer candidate)

No guest pass is asserted by this source. This test is intentionally local:
plain HTTP on the isolated E1000 documentation subnet, not DNS, TLS, MSE,
real YouTube, a public proxy, Linux compatibility or hardware acceleration.

**Prerequisites.** A separate DunitOS developer checkout at
`4823dfa57f34622b99f161e6bfdd88cf4be26b46` already carrying the earlier
isolated-Wing-visual patch. Baseline SHA256 of `tools/qemu_test.py`:
`94a0261549e784c8709990b753236225388c7a9f38be1e97623be06f087e610a`;
of `tools/net_wing_visual_transport.py`:
`7ce8d1165ff55ec5d67c54c265fb6ba65bbd8dc48542c7acb06e74d4b24e2725`.
Use a separate checkout: the old visual acceptance runner pins its own
unmodified harness hashes. Do not update or relax those historical checks.
The media patch changes only host-side test tooling and its fixed assets;
no kernel/network/device/access/boot/image configuration changes.

Supply a separately built and sealed native **media-enabled** Wing developer
ISO, including native CPU WPE/GStreamer/Web/Network/UI, the authorized PCM
service startup and real Web role endpoint. Independently validate the
ISO-to-role build receipts, actual PID1 service grants and reaps, mixer
service/device ownership, and GPU-disabled profile. This fixture does
not manufacture those identities or confer those rights. The old visual-only
image cannot qualify. Any change in its native graceful-lifecycle contract
requires its own explicit reviewed gate; never remove a failed marker.
Selected desktop readiness is the real DWM GUI marker as in the visual profile.

**Inputs.** Wing checkout `75f16aef9150f7cc2136fa4e02e2eeec716e2b48`,
`wing/engine/native-platform/wpe-selected-graceful-close/acceptance-guard/`
provides hash-checked official launcher, serial, SDK and graceful helpers.
The synthetic source is exactly `dev-media-fixture/generate.py`
(SHA256 `33619f641e6fa5bec74cc23c57d9ef5a57710719ef96a47a12eac80a9216d82b`);
two runs on FFmpeg 7.1.6 produced identical 119287-byte WebM,
`b4d58e81e96ca0466f96d9549d815e1a599edec507675c004cffc80fd63e3080`.
Five seconds, 75 VP8 160x90 frames and stereo Opus 48 kHz, synthetic 997 Hz.
The pinned page and JS are purpose-built to hold observable actual video frames.

**Use (only when the new ISO exists).** From the patched Dunit checkout,
set absolute paths `GUARD`, `ISO`, `OUT` and independently produced
`EXPECTED_ISO_SHA256`. OUT must not have any previous output. Host requires
Python with NumPy and FFmpeg; no host web browser. Launcher index must come
from the actual desktop catalog (0 on the earlier selected reference).

    python3 tools/wing_media_gate.py prepare "$GUARD" "$OUT" --iso "$ISO" --iso-sha256 "$EXPECTED_ISO_SHA256" --launcher-index 0
    python3 tools/qemu_test.py --iso "$ISO" --image-profile minimal --accel tcg \
        --mem 3072M --cpus 4 --vga std --qmp-transport stdio --net-wing-media \
        --markers-file "$OUT/markers.json" --workdir "$OUT/harness" \
        --boot-timeout 180 --timeout 780 --post-boot-delay 0 --cmd-timeout 30 \
        --json >"$OUT/harness.json" 2>"$OUT/harness.stderr"
    python3 tools/wing_media_gate.py verify "$GUARD" "$OUT" >"$OUT/local-media-receipt.json"

Only the regular official `tools/qemu_test.py` boots the guest. The peer owns
the isolated E1000 route and fixed virtual Intel HDA WAV sink. Do not pass your
own HDA, NIC or GPU options. If firmware is elsewhere, only separate raw
`--qemu-arg=-L --qemu-arg=ABS_FIRMWARE_DIRECTORY` is permitted. If the
harness or any verifier fails, retain raw artifacts, identify the first failing
layer and do not claim playback. No screenshots of a host browser or source
media are accepted as guest evidence.

**Verification.** A real physical-click sequence starts, pauses, resumes,
seeks and plays the element to its genuine EOS; it requires decoder metadata,
advancing media time and changed decoded canvas pixels. Require exact native
UI/network process identities, URI, reload, per-phase title and acknowledged
frame callbacks. Clean DWM, Web and Network reaps remain mandatory.

The network peer accepts exactly two index and two script requests (initial
navigation and real reload), 1–8 bounded GET or single closed/open-ended byte
ranges of the single WebM, and up to four optional fixed 204 icons. Full
actual TCP-acknowledged byte coverage, correct origin, clean EOF, request,
response, aggregate byte, frame and flow caps are mandatory. One segment is
paced per advertised unscaled TCP receive window/ACK. No DNS, TAP, SLIRP,
forwarding, arbitrary file, URL, host, port or request destination.

The visual gate finds the actual CSS border in three QMP P6 captures, compares
the enclosed video content against 75 independently decoded reference frames
and requires different correctly timed matches. Source references are not
guest screenshots. Click geometry is for the qualified 1920x1080 display and
1440x771 CSS viewport (fixed button hit at physical 750,455).

The HDA gate requires correct stereo signed PCM, three correctly ordered
intervals containing 997 Hz in both channels, appropriate durations, and quiet
verified pauses/EOS/close. Fourteen byte-offset samples bracket genuine guest
frame/seek/termination milestones and 3.5s host holds. QEMU WAV can omit
inactive time; zero new bytes means no PCM emitted to the emulator sink
during the observed hold, not recorded wall-time silence or physical output.
No wall-clock A/V-sync, GPU, public-network or broader site support claim.

**Host-only regressions.** From this checkout:

    cd tools
    OPENBLAS_NUM_THREADS=1 python3 -B -m unittest -v test_net_wing_media_transport_host test_wing_media_gate test_net_wing_visual_transport_host
    node --check wing_media_fixture/check.js

These run actual framed localhost positive/negative tests and synthetic
visual/PCM classifier controls only. They are never a substitute for the
real guest run.
