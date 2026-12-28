#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.23"]
# ///
"""Mix the four tactile cues for the opener, optionally including the bundled player demo."""

import argparse
import wave
from pathlib import Path

import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / "assets"
RATE = 48000
SAMPLES = 236 * 1600
STEMS = ("touch", "tape", "deck", "motion")
KEYS = (*STEMS, "sfx")


def gain_flags(parser):
    for key in KEYS:
        parser.add_argument(
            "--" + key + "-db",
            type=float,
            metavar="DB",
            help=f"{'All effects' if key == 'sfx' else key.title()} gain in dB (-60 to +12, default 0)",
        )


def gain(options, name):
    value = options.get(name + "_db")
    if value is None:
        return 1.0
    if type(value) not in (float, int) or not -60 <= value <= 12:
        raise ValueError(f"{name}_db must be between -60 and +12 dB")
    return 10 ** (value / 20)


def read(name):
    file = ASSETS / "foley" / (name + ".wav")
    n = 136 * 1600 if name == "player" else SAMPLES
    with wave.open(str(file), "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes()) != (
            RATE,
            2,
            2,
            n,
        ):
            raise ValueError(f"Expected stereo 16-bit {RATE} Hz WAV with {n} samples in {file}")
        return np.frombuffer(wav.readframes(n), "<i2").reshape(n, 2).astype(np.float64)


def write(path, *, gains=None, demo=False, start=0.0):
    """The room tone crosses the edit only in the untrimmed demonstration."""
    gains = gains or {}
    mix = sum(read(k) * gain(gains, k) for k in STEMS)
    # A 10 ms cosine fade avoids a hard edge when joining arbitrary media.
    fade = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, RATE // 100))[:, None]
    skip = round(start * RATE)
    if not demo or skip:
        mix[-len(fade) :] *= fade
    if demo:
        player = read("player")[skip:]
        if skip:
            n = min(len(fade), len(player))
            player[:n] *= 1 - fade[:n]
        mix = np.concatenate((mix, player))
    mix *= gain(gains, "sfx")
    peak = np.max(np.abs(mix))
    if peak > 0.90 * 32767:
        mix *= 0.90 * 32767 / peak
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(np.rint(mix).astype("<i2").tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument(
        "--with-demo", action="store_true", help="Include the final 136 demo frames"
    )
    parser.add_argument("--replace", action="store_true", help="Allow replacing the named output")
    gain_flags(parser)
    args = parser.parse_args()
    dest = args.output.expanduser().resolve()
    if dest.suffix.lower() != ".wav" or dest.is_relative_to(ASSETS):
        parser.error("Choose a .wav file outside the bundled assets")
    if dest.exists() and not args.replace:
        parser.error("Output exists, choose a new file or use --replace")
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        write(dest, gains=vars(args), demo=args.with_demo)
    except (OSError, ValueError, wave.Error) as e:
        parser.error(str(e))
    print(dest)


if __name__ == "__main__":
    main()
