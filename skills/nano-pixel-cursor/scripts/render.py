#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.23", "opencv-python-headless>=4.8"]
# ///
"""Add a pivoting porcelain pixel cursor or export a transparent ProRes 4444 overlay."""

import argparse
import json
import os
import re
import shutil
import subprocess as sp
import tempfile
from fractions import Fraction
from pathlib import Path

import cv2 as cv
import numpy as np
from pixel_cursor import ASSETS, Cursor

STILLS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def probe(path):
    raw = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=start_time:stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,color_transfer,start_time:stream_side_data=rotation",
            "-of",
            "json",
            str(path),
        ]
    )
    info = json.loads(raw)
    streams = info["streams"]
    v = next((s for s in streams if s["codec_type"] == "video"), None)
    if not v:
        raise ValueError(f"No video stream: {path.name}")
    w, h = v["width"], v["height"]
    if any(s.get("rotation", 0) % 180 for s in v.get("side_data_list", [])):
        w, h = h, w
    sound = [s["codec_name"] for s in streams if s["codec_type"] == "audio"]
    # FFmpeg normalizes the second input against its container start. Keep
    # any audio pre-roll when the replacement raw video starts later.
    start = float(info.get("format", {}).get("start_time", 0))
    v["delay"] = max(0.0, float(v.get("start_time", start)) - start)
    return w, h, v, sound


def plates(path, w, h):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-threads",
        "3",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-",
    ]
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        try:
            while True:
                data = proc.stdout.read(w * h * 3)
                if not data:
                    break
                if len(data) != w * h * 3:
                    raise RuntimeError("Truncated video frame")
                yield np.frombuffer(data, dtype=np.uint8).reshape((h, w, 3))
            if proc.wait():
                raise RuntimeError("FFmpeg could not decode the input")
        finally:
            if proc.poll() is None:
                proc.stdout.close()
                proc.terminate()


def make_output(src, audio, w, h, fps, args, delay):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra" if args.alpha else "bgr24",
        "-s",
        f"{w}x{h}",
        "-framerate",
        str(fps),
    ]
    if audio and not args.mute and delay:
        cmd += ["-itsoffset", f"{delay:.9f}"]
    cmd += ["-i", "pipe:0"]
    if audio and not args.mute:
        cmd += ["-i", str(src), "-map", "0:v:0", "-map", "1:a"]
        for index, codec in enumerate(audio):
            if codec in ("aac", "mp3", "alac", "ac3", "eac3"):
                cmd += [f"-c:a:{index}", "copy"]
            else:
                cmd += [f"-c:a:{index}", "aac", f"-b:a:{index}", "256k"]
    else:
        cmd += ["-map", "0:v:0", "-an"]
    video_filter = "pad=ceil(iw/2)*2:ceil(ih/2)*2,scale=in_range=full:out_range=limited:out_color_matrix=bt709,format="
    if args.alpha:
        cmd += [
            "-vf",
            video_filter + "yuva444p10le",
            "-c:v",
            "prores_ks",
            "-profile:v",
            "4444",
            "-alpha_bits",
            "16",
            "-vendor",
            "apl0",
        ]
    else:
        cmd += ["-vf", video_filter + "yuv420p", "-c:v", "libx264", "-crf", "15", "-preset", "fast"]
    return cmd + [
        "-fps_mode",
        "passthrough",
        "-threads",
        "4",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-map_metadata",
        "-1",
        "-movflags",
        "+faststart",
    ]


def render(args):
    for tool in ["ffprobe", "ffmpeg"]:
        if not shutil.which(tool):
            raise RuntimeError(f"Missing {tool} on PATH")
    dst = args.output.expanduser().resolve()
    track = args.track.expanduser().resolve()
    src = args.input.expanduser().resolve() if args.input else None
    if dst in (src, track) or dst.is_relative_to(ASSETS):
        raise ValueError("Write to a different file outside the bundled assets")
    if dst.exists() and not args.replace:
        raise ValueError("Output exists, choose a new file or use --replace")
    if dst.suffix.lower() not in (".mp4", ".mov"):
        raise ValueError("Choose .mp4 or .mov")
    if args.alpha and dst.suffix.lower() != ".mov":
        raise ValueError("--alpha requires a .mov output")
    spec = json.loads(track.read_text(encoding="utf-8-sig"))
    if not isinstance(spec, dict):
        raise TypeError("Track must be a JSON object")
    for name in ["size", "squeeze", "follow", "turn", "shadow"]:
        if getattr(args, name) is not None:
            spec[name] = getattr(args, name)
    if args.safe is not None:
        spec["safe"] = args.safe
    rig = Cursor(spec)
    audio = []
    fps = Fraction(str(args.fps or rig.track.fps)).limit_denominator(100000)
    is_video = False
    demo = not args.alpha and not src
    if args.alpha:
        match = re.fullmatch(r"(\d+)[xX](\d+)", args.alpha)
        if not match:
            raise ValueError("Use --alpha WIDTHxHEIGHT, e.g. 1920x1080")
        w, h = map(int, match.groups())
        if min(w, h) < 2 or max(w, h) > 8192 or w % 2 or h % 2:
            raise ValueError("Use even overlay dimensions from 2 to 8192")
        print("Transparent layer only. Camera movement and plate compression are disabled.")
    elif demo:
        import console

        src = ASSETS / "console.webp"
        w, h = 1920, 1080
    else:
        w, h, v, audio = probe(src)
        is_video = src.suffix.lower() not in STILLS
        if is_video:
            if args.fps:
                raise ValueError("Input video keeps its original frame rate. Omit --fps.")
            if v.get("color_transfer") in ("smpte2084", "arib-std-b67"):
                raise ValueError(
                    "Select an SDR source, or use --alpha with the original HDR footage in your editor"
                )
            fps = Fraction(v["r_frame_rate"])
            if v.get("avg_frame_rate", "0/0") not in ("0/0", "0/1"):
                avg = Fraction(v["avg_frame_rate"])
                if abs(avg - fps) > 0.005:
                    raise ValueError("Use a constant-frame-rate source or export --alpha")
                fps = avg
    if not 1 <= fps <= 240:
        raise ValueError("FPS must be between 1 and 240")
    cv.setNumThreads(2)
    total = max(1, round(rig.track.duration * float(fps)))
    # A custom plate or track should never inherit the demo clicks.
    sound_source = src
    if demo and track == ASSETS / "demo.json":
        sound_source = ASSETS / "player.wav"
        audio = ["pcm_s16le"]
    command = make_output(sound_source, audio, w, h, fps, args, v["delay"] if is_video else 0.0)
    if is_video:
        frames = plates(src, w, h)
        expected = int(v["nb_frames"]) if str(v.get("nb_frames")).isdecimal() else None
    else:
        plate = None
        if not args.alpha:
            gen = plates(src, w, h)
            try:
                plate = next(gen, None)
                if plate is None:
                    raise RuntimeError("Empty image")
            finally:
                gen.close()
        frames = (plate for _ in range(total))
        expected = total
    dst.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with tempfile.TemporaryDirectory(dir=dst.parent, prefix=".nano-pixel-") as tmp:
        partial = Path(tmp) / ("cursor" + dst.suffix.lower())
        with sp.Popen(command + [str(partial)], stdin=sp.PIPE) as enc:
            try:
                for image in frames:
                    t = count / float(fps)
                    if args.alpha:
                        out = rig.overlay(w, h, t)
                    else:
                        base = console.draw(image, rig.track.pose(t), t) if demo else image
                        out = rig.render(base, t)
                    enc.stdin.write(out.tobytes())
                    count += 1
            finally:
                frames.close()
                enc.stdin.close()
            if enc.wait() or not count:
                raise RuntimeError("FFmpeg could not write the output")
        if expected is not None and count != expected:
            raise RuntimeError(f"Decoded {count} frames, expected {expected}")
        ow, oh, stream, out_audio = probe(partial)
        if int(stream.get("nb_frames", -1)) != count or (ow, oh) != (w + w % 2, h + h % 2):
            raise RuntimeError("Output dimensions or frame count changed")
        if not args.mute and len(audio) != len(out_audio):
            raise RuntimeError("Audio stream count changed")
        if dst.exists() and not args.replace:
            raise ValueError("Another job wrote this output")
        os.replace(partial, dst)
    print(
        f"{dst} | {ow}x{oh} | {fps} fps | {count} frames | {count / float(fps):.3f}s | audio: {out_audio}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "-i",
        "--input",
        type=Path,
        help="Clean image or constant-rate SDR video. Default: built-in player.",
    )
    mode.add_argument(
        "--alpha", metavar="WIDTHxHEIGHT", help="Transparent cursor and shadow on a ProRes 4444 MOV"
    )
    parser.add_argument(
        "-t", "--track", type=Path, default=ASSETS / "demo.json", help="JSON keyframes in seconds"
    )
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--fps", help="Frame rate for stills and overlays, e.g. 30 or 30000/1001")
    parser.add_argument("--size", type=float, help="Icon scale, 0.1–4")
    parser.add_argument("--follow", type=float, help="Camera gain, 0–2")
    parser.add_argument("--squeeze", type=float, help="Local plate compression, 0–2")
    parser.add_argument("--turn", type=float, help="Flip length in seconds, 0–1")
    parser.add_argument("--shadow", type=float, help="Shadow amount, 0–2")
    parser.add_argument(
        "--safe", action=argparse.BooleanOptionalAction, default=None, help="Protect lower captions"
    )
    parser.add_argument("--mute", action="store_true", help="Exclude original or demo audio")
    parser.add_argument("--replace", action="store_true", help="Allow replacing the named output")
    try:
        render(parser.parse_args())
    except (
        OSError,
        ValueError,
        TypeError,
        RuntimeError,
        ZeroDivisionError,
        sp.CalledProcessError,
        cv.error,
    ) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
