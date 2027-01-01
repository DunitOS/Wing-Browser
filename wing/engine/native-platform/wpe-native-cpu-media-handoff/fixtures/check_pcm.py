#!/usr/bin/env python3
"""Check a declared playback interval in a measured 48 kHz stereo WAV."""
import argparse
import math
import struct
import wave


def tone_amplitude(samples, rate, frequency):
    # Window the interval to reduce spectral leakage from capture boundaries.
    count = len(samples)
    real = imag = norm = 0.0
    for n, value in enumerate(samples):
        window = 0.5 - 0.5 * math.cos(2 * math.pi * n / (count - 1))
        radians = 2 * math.pi * frequency * n / rate
        real += value * window * math.cos(radians)
        imag += value * window * math.sin(radians)
        norm += window
    return 2 * math.hypot(real, imag) / norm


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wav")
    parser.add_argument("--at", type=float, required=True, help="start second of active playback")
    parser.add_argument("--duration", type=float, default=0.5, help="measurement interval in seconds")
    args = parser.parse_args()
    if args.at < 0 or not 0.25 <= args.duration <= 2:
        parser.error("a nonnegative start and 0.25–2 s duration are required")
    with wave.open(args.wav, "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getcomptype()) != (48000, 2, 2, "NONE"):
            raise SystemExit("FAIL: expected 48 kHz stereo signed 16-bit PCM")
        wav.setpos(round(args.at * 48000))
        count = round(args.duration * 48000)
        samples = list(struct.iter_unpack("<hh", wav.readframes(count)))
    if len(samples) != count:
        raise SystemExit("FAIL: capture is shorter than requested interval")
    for channel, values in enumerate(zip(*samples), 1):
        rms = math.sqrt(sum(v * v for v in values) / count)
        target = tone_amplitude(values, 48000, 997)
        other = max(tone_amplitude(values, 48000, f) for f in (733, 1253, 1994))
        if rms < 16 or target < 16 or target < 8 * max(other, 1) or target < rms:
            raise SystemExit(f"FAIL: channel {channel}, RMS={rms:.2f} target={target:.2f} other={other:.2f}")
        print(f"PASS: channel {channel}, 997 Hz={target:.1f}, RMS={rms:.1f}")
    print("PCM tone interval verified; this alone does not establish source or timing provenance.")


if __name__ == "__main__":
    main()
