# Local software media development witness

This independent development fixture uses only generated media. It does not
alter or replace the historical selected-native visual acceptance gates. The
current qualified WPE profile has media disabled; a failure there is expected.

Generate the five-second VP8/Opus WebM and stage the page in a fresh directory:

```sh
python3 generate.py /tmp/wing-media-fixture
```

Serve the directory through the existing authorized controlled local resource
path in a future native CPU-media development image. A physical click on the
button starts playback; require real metadata, advancing time, changing
decoded canvas pixels, pause and seek. Capture actual native SDK frames and
check the visual output independently. The JavaScript result is an additional
observable, not a replacement for native process/close checks.

For sound, configure virtual HDA through the official DunitOS harness and
capture PCM independently. Require stereo 48 kHz, a nonzero 997 Hz component
while playing, the correct duration, and no active sound after pause/close.
This fixture does not grant any device or network rights and cannot prove an
actual audio path. MSE, public HTTPS media, YouTube, and COOP process lifecycle
are separate gates. Never call this stock selected profile a full browser or
substitute host WebKit for native playback.

`check_pcm.py capture.wav --at 2.0 --duration 0.5` validates the measured
interval's format and tone on both channels. Choose the active interval using
the actual recorded playback timestamps. Independently validate the capture
origin, playback/pause timing, and silence after close. Passing a WAV decoded
on the host is only a self-check of this verifier; it cannot substitute for
a guest HDA capture.
