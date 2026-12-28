#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.23","opencv-python-headless>=4.8","pillow>=10.0"]
# ///
"""Run from a checkout with uv run --script tests/smoke.py. All outputs are temporary."""

import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "skills"
TAPE = ROOT / "nano-tape-intro"
PIXEL = ROOT / "nano-pixel-cursor"
sys.path.insert(0, str(PIXEL / "scripts"))
from pixel_cursor import Cursor, Track


def probe(file):
    args = ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(file)]
    return json.loads(sp.check_output(args))["streams"]


def render(skill, output, *args):
    cmd = [sys.executable, "-B", skill / "scripts/render.py", "-o", output, *args]
    sp.run(cmd, check=True)
    return probe(output)


def at(file, i):
    stream = cv.VideoCapture(str(file))
    try:
        stream.set(cv.CAP_PROP_POS_FRAMES, i)
        ok, frame = stream.read()
        assert ok, file
        return frame
    finally:
        stream.release()


class TestMotion(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="nano-smoke-")
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)

    def test_hotspot_and_input_guards(self):
        for name in ("select", "demo", "pull", "contact-sheet", "insert"):
            track = Track(json.loads((PIXEL / f"assets/{name}.json").read_text()))
            self.assertEqual(track.pose(track.duration).opacity, 0)
        spec = {
            "duration": 1,
            "keys": [
                {"t": 0, "x": 0.5, "y": 0.5},
                {"t": 0.4, "shape": "point"},
                {"t": 0.6, "press": 1},
            ],
        }
        rig = Cursor(spec)
        for t in (0.4, 0.6):
            alpha = rig.overlay(640, 360, t)[:, :, 3]
            self.assertEqual(alpha[0, 0], 0)
            self.assertGreater(alpha[178:186, 317:324].max(), 180)
        self.assertEqual(rig.track.turn_index(0), 0)
        self.assertEqual(rig.track.turn_index(0.4), 16)
        with self.assertRaises(ValueError):
            Track({"duration": 1, "keys": [{"t": 0.1, "x": 0.4, "y": 0.6}, {"t": 0.1}]})

    def test_transparent_export(self):
        out = self.tmp / "框选.mov"
        (stream,) = render(
            PIXEL, out, "--alpha", "640x360", "--fps", "30", "-t", PIXEL / "assets/select.json"
        )
        self.assertEqual((stream["profile"], stream["nb_frames"]), ("4444", "81"))
        self.assertTrue(stream["pix_fmt"].startswith("yuva444p"))
        raw = sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(52 / 30),
                "-i",
                out,
                "-frames:v",
                "1",
                "-vf",
                "alphaextract",
                "-pix_fmt",
                "gray",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        alpha = np.frombuffer(raw, np.uint8).reshape(360, 640)
        self.assertEqual(alpha[0, 0], 0)
        self.assertTrue(90 <= alpha[180, 320] <= 120)
        self.assertGreater(alpha.max(), 245)

    def test_bundled_video_and_masks(self):
        for name, count in [("stage", 274), ("occlusion", 183), ("demo", 136)]:
            (stream,) = probe(TAPE / f"assets/{name}.mp4")
            self.assertEqual(
                (
                    stream["width"],
                    stream["height"],
                    stream["r_frame_rate"],
                    int(stream["nb_frames"]),
                ),
                (1920, 1080, "30/1", count),
            )
        a = at(TAPE / "assets/occlusion.mp4", 43)
        self.assertTrue(a.min() < 4 and a.max() > 251)

    def test_sound_mix(self):
        def wave_mix(name, *args):
            wav = self.tmp / (name + ".wav")
            sp.run([sys.executable, "-B", TAPE / "scripts/foley.py", "-o", wav, *args], check=True)
            with wave.open(str(wav), "rb") as f:
                self.assertEqual(
                    (f.getnchannels(), f.getsampwidth(), f.getframerate()), (2, 2, 48000)
                )
                return (
                    np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, 2).astype(float)
                )

        plain = wave_mix("intro")
        demo = wave_mix("demo", "--with-demo")
        softer = wave_mix("softer", "--sfx-db", "-6")
        less = wave_mix("less", "--touch-db", "-12")
        hot = wave_mix("hot", "--touch-db", "12", "--deck-db", "9")
        self.assertEqual((len(plain), len(demo)), (236 * 1600, 372 * 1600))
        self.assertTrue(np.all(plain[-1] == 0))
        self.assertTrue(np.array_equal(plain[:-480], demo[: len(plain) - 480]))
        self.assertLess(np.max(np.abs(softer - plain * 10 ** (-6 / 20))), 1)
        self.assertLess(np.max(np.abs(hot)), 29500)
        self.assertGreater(
            np.max(np.abs(plain[26 * 1600 : 52 * 1600] - less[26 * 1600 : 52 * 1600])), 5000
        )
        self.assertGreater(np.max(abs(demo[236 * 1600 :])), 10000)

    def test_default_opening(self):
        out = self.tmp / "demo.mp4"
        picture, audio = render(TAPE, out, "--height", "540")
        self.assertEqual((picture["nb_frames"], picture["r_frame_rate"]), ("372", "30/1"))
        self.assertEqual(audio["sample_rate"], "48000")
        self.assertAlmostEqual(float(audio["duration"]), 12.4, delta=0.023)
        # Interactions on the bundled player continue after the title sequence.
        raw = sp.check_output(
            ["ffmpeg", "-v", "error", "-i", out, "-vn", "-ac", "1", "-f", "f32le", "-"]
        )
        self.assertGreater(np.max(np.abs(np.frombuffer(raw, "<f4")[236 * 1600 :])), 0.1)
        sample = TAPE / "assets/demo.mp4"
        # The first full frame must be 38 frames into the clip, never a restart.
        for n in (274, 311, 371):
            actual = at(out, n)
            ref = cv.resize(at(sample, n - 236), (960, 540), interpolation=cv.INTER_AREA)
            self.assertLess(np.mean(cv.absdiff(actual, ref)), 7)
        for name in ("happywan", "create"):
            render(
                TAPE,
                self.tmp / (name + ".png"),
                "--config",
                TAPE / f"assets/{name}.json",
                "--frame",
                "155",
                "--height",
                "540",
            )
        a, b = [cv.imread(str(self.tmp / (name + ".png"))) for name in ("happywan", "create")]
        self.assertGreater(np.mean(cv.absdiff(a[:170], b[:170])), 6)
        self.assertTrue(np.array_equal(a[270:], b[270:]))

    def test_source_audio_and_full_length(self):
        # A single transient at 800 ms, a nonzero trim and a time-varying source.
        wav = self.tmp / "click.wav"
        samples = np.zeros(96000, dtype="<i2")
        samples[38400:38408] = 16000
        with wave.open(str(wav), "wb") as f:
            f.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            f.writeframes(samples.tobytes())
        clip = self.tmp / "素材.mp4"
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=640x360:rate=30:duration=2",
                "-i",
                wav,
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                clip,
            ],
            check=True,
        )
        cursor = self.tmp / "pointer.mp4"
        p, a = render(PIXEL, cursor, "-i", clip, "-t", PIXEL / "assets/select.json")
        self.assertEqual(p["nb_frames"], "60")
        self.assertEqual(a["codec_name"], "aac")

        def audio_packets(path):
            return sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    path,
                    "-map",
                    "0:a:0",
                    "-c:a",
                    "copy",
                    "-f",
                    "data",
                    "-",
                ]
            )

        self.assertEqual(audio_packets(clip), audio_packets(cursor))
        final = self.tmp / "full.mp4"
        video, audio = render(
            TAPE, final, "-i", cursor, "--start", "0.5", "--no-sfx", "--full", "--height", "540"
        )
        self.assertEqual(video["nb_frames"], str(236 + 45))
        self.assertAlmostEqual(float(audio["duration"]), (236 + 45) / 30, delta=0.023)
        signal = np.frombuffer(
            sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    final,
                    "-vn",
                    "-f",
                    "f32le",
                    "-ac",
                    "1",
                    "-ar",
                    "48000",
                    "-",
                ]
            ),
            dtype="<f4",
        )
        self.assertLess(abs(np.argmax(abs(signal)) - (236 * 1600 + 14400)), 100)


if __name__ == "__main__":
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    unittest.main(verbosity=2)
