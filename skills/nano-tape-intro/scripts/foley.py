#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.23"]
# ///
"""Render deterministic mechanical sound effects. No recordings, dialogue, melody or sample library."""

import argparse
import wave
from pathlib import Path

import numpy as np

SR = 48000
STEP = SR // 30
END = 236


def design():
    rng = np.random.default_rng(519)
    mix = np.zeros((END * STEP, 2), np.float64)

    def noise(n, lo, hi):
        m = 1 << (max(n, 2) - 1).bit_length()
        f = np.fft.rfftfreq(m, 1 / SR)
        spectrum = np.fft.rfft(rng.normal(size=m))
        spectrum *= 1 / np.sqrt(1 + (f / hi) ** 6) / np.sqrt(1 + (lo / (f + 0.0001)) ** 6)
        a = np.fft.irfft(spectrum)[:n]
        return a / (float(np.std(a)) or 1)

    def add(frame, a, level, x=0):
        start = round(frame * STEP)
        le = min(len(a), len(mix) - start)
        if le <= 0:
            return
        pan = np.clip((x + 1) * np.pi / 4, 0, np.pi / 2)
        mix[start : start + le] += a[:le, None] * level * np.array([[np.cos(pan), np.sin(pan)]])

    def hit(frame, level=1, pan=0, pitch=1, body=1):
        # Short ceramic contact with a damped, lower housing resonance.
        t = np.arange(int(SR * 0.20)) / SR
        tap = noise(len(t), 1050 * pitch, 6900 * pitch) * np.exp(-t * 385) * 0.46
        tap += noise(len(t), 230 * pitch, 1470 * pitch) * np.exp(-t * 114) * 0.59
        tap += (
            np.sin(2 * np.pi * (984 * pitch * t + 210 * pitch * t * np.exp(-186 * t)))
            * np.exp(-t * 179)
            * 0.29
        )
        tap += (
            np.sin(2 * np.pi * (169 * pitch * t + 43 * t * np.exp(-103 * t)))
            * np.exp(-t * 50)
            * body
            * 0.77
        )
        tap *= 1 - np.exp(-t * 4300)
        add(frame, tap, level, pan)

    def passby(start, stop, level, pan, band=(70, 1600), peak=0.58):
        n = round((stop - start) * STEP)
        t = np.arange(n) / n
        g = np.sin(np.pi * t) ** 1.8 * np.exp(-(((t - peak) / 0.414) ** 2))
        a = noise(n, *band)
        b = noise(n, band[0] * 2, band[1] * 2)
        add(start, (a * 0.8 + b * 0.22 * t) * g, level * (0.42 if band[0] > 120 else 0.67), pan)

    def spring(frame, dur, level, pan, upper, lower):
        t = np.arange(round(dur * SR)) / SR
        k = 11 / dur
        phase = 2 * np.pi * (lower * t + (upper - lower) * (1 - np.exp(-t * k)) / k)
        env = (1 - np.exp(-t * 610)) * np.exp(-t * 7 / dur)
        a = np.sin(phase + 0.19 * np.sin(phase * 2.61)) * 0.79
        a += 0.29 * noise(len(t), 360, 2300)
        add(frame, a * env, level, pan)

    # Hover, first bite and release of the selection.
    passby(0.2, 23, 0.081, 0.26, (160, 2050), 0.46)
    hit(26.5, 0.39, -0.32, 1.58)
    hit(28.3, 0.125, -0.31, 1.62)
    passby(29, 52, 0.082, -0.1, (730, 4700))
    for i, k in enumerate((34, 37, 39, 41, 43, 45, 47, 49)):
        hit(k, 0.052 + i * 0.007, -0.38 + i * 0.11, 1.72, 0.17)
    hit(50.12, 0.28, 0.34, 1.43)
    passby(54, 64.4, 0.11, 0.68, (155, 2480))
    hit(60.4, 0.21, 0.54, 1.56)
    for j, f in enumerate([66, 98]):
        hit(f, 0.55, 0.48, 1.06)
        hit(f + 1.3, 0.23, 0.46, 1.39)
        stop = 79 if not j else 109
        passby(f + 1, stop + 0.8, 0.067, 0.38, (250, 1700))
        for k in (3.8, 6.8, 8.1, 9.2, 10.9):
            hit(f + k, 0.07, 0.41, 1.19, 0.35)
    # Elastic recoil, followed by the second pull under load.
    spring(79.8, 0.357, 0.42, 0.36, 543, 121)
    passby(79, 87, 0.19, 0.6, (255, 3800), 0.37)
    hit(84, 0.41, 0.77, 1.21)
    hit(86.9, 0.19, 0.74, 1.5)
    passby(84, 98, 0.086, 0.15, (91, 900))
    hit(108.8, 0.50, 0.22, 0.76, 1.48)
    passby(105, 127, 0.21, 0.25, (58, 890))
    for j in range(12):
        hit(110 + j * 1.24, 0.073, 0.42 - j * 0.03, 1.27 + j * 0.028, 0.63)
    passby(118, 133, 0.151, -0.17, (410, 2950))
    hit(127.1, 0.33, -0.08, 0.68, 1.27)
    passby(128, 144, 0.151, 0.15, (49, 780))
    passby(136, 151, 0.116, -0.2, (380, 2870))
    hit(144, 0.39, -0.1, 0.74, 1.38)
    spring(146.4, 0.231, 0.15, -0.21, 326, 142)
    for j in range(5):
        hit(147 + j * 0.92, 0.151 - j * 0.014, -0.38 + j * 0.14, 1.39, 0.53)
    # Sleeve, flight, guide rails and the two catches at the end of the slot.
    hit(157.9, 0.40, -0.24, 1.24)
    hit(159.1, 0.24, -0.25, 1.5)
    passby(156, 174, 0.118, -0.36, (126, 2250))
    passby(165, 188, 0.14, 0.12, (48, 890))
    hit(171, 0.324, -0.45, 0.87)
    hit(178.9, 0.35, 0.18, 0.59, 1.62)
    hit(185.1, 0.27, 0.38, 1.1)
    passby(184, 213, 0.108, 0.23, (134, 842), 0.77)
    for j in range(14):
        hit(193 + j * 1.4, 0.041 + j * 0.005, 0.22 - j * 0.012, 0.79, 0.43)
    hit(206.3, 0.311, 0.09, 0.84)
    hit(210.24, 0.57, 0.09, 0.58, 1.7)
    hit(214.65, 0.53, 0.06, 0.94, 1.3)
    hit(215.48, 0.311, 0.04, 1.45)
    hit(219.25, 0.33, 0.06, 1.13)
    passby(211, 235.92, 0.097, -0.03, (48, 540), 0.76)
    passby(215.2, 225.67, 0.068, 0.08, (1800, 6600), 0.31)
    hit(224, 0.19, 0, 1.63)
    t = np.arange(STEP * 20) / SR
    spool = np.sin(np.pi * t / t[-1]) ** 0.8
    wobble = 2 * np.pi * (56 * t + 79 * t * t - 0.87 * np.sin(t * 5.1))
    motor = 0.04 * np.sin(wobble) + 0.021 * np.sin(3.03 * wobble) + 0.023 * noise(len(t), 84, 632)
    add(216, motor * spool, 1.0)
    passby(227.1, 236, 0.11, 0, (114, 1650), 0.82)
    # Tiny, asymmetric reflections in the same small room.
    dry = mix.copy()
    for delay, gain in ((0.013, 0.104), (0.022, 0.075), (0.039, 0.037), (0.067, 0.022)):
        d = round(delay * SR)
        mix[d:] += dry[:-d, ::-1] * gain
    mix -= mix.mean(axis=0)
    mix[:480] *= np.linspace(0, 1, 480)[:, None]
    mix[-1728:] *= np.linspace(1, 0, 1728)[:, None]
    out = np.tanh(mix * 1.74)
    return np.int16(np.rint(out * (23524.0 / np.max(np.abs(out)))))


def write(path):
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(2)
        stream.setframerate(SR)
        stream.setsampwidth(2)
        stream.writeframes(design().astype("<i2").tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, required=True)
    target = parser.parse_args().output
    if target.exists() or target.suffix.lower() != ".wav":
        parser.error("Choose a new .wav path")
    target.parent.mkdir(exist_ok=True, parents=True)
    write(target)
