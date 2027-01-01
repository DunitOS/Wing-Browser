#!/usr/bin/env python3
"""Generate synthetic WebM test material, not third-party media."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="fresh fixture output directory")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out / "fixture.webm"
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "1",
        "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=15:duration=5",
        "-f", "lavfi", "-i", "sine=frequency=997:sample_rate=48000:duration=5",
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libvpx", "-b:v", "120k",
        "-deadline", "good", "-cpu-used", "0", "-pix_fmt", "yuv420p",
        "-c:a", "libopus", "-b:a", "48k", "-ac", "2", "-ar", "48000",
        "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact",
        "-flags:a", "+bitexact", "-shortest", str(out),
    ], check=True)
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out)
    ]))
    video, audio = sorted(probe["streams"], key=lambda s: s["codec_type"], reverse=True)
    if (video["codec_name"], video["width"], video["height"], video["r_frame_rate"]) != ("vp8", 160, 90, "15/1"):
        raise SystemExit("unexpected video stream")
    if (audio["codec_name"], audio["sample_rate"], audio["channels"]) != ("opus", "48000", 2):
        raise SystemExit("unexpected audio stream")
    if not 4.9 <= float(probe["format"]["duration"]) <= 5.2:
        raise SystemExit("unexpected media duration")
    for name in ("index.html", "check.js"):
        (args.out / name).write_bytes((Path(__file__).parent / name).read_bytes())
    print(f"Fixture verified: {out} (VP8 160x90 15 fps, Opus stereo 48 kHz, 5 s)")


if __name__ == "__main__":
    main()
