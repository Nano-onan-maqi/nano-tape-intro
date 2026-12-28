#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.23", "opencv-python-headless>=4.8", "pillow>=10.0"]
# ///
"""Compose the Nano VHS opener with local footage, editable lettering and adjustable tactile effects."""

import argparse
import contextlib
import json
import math
import os
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

import cv2 as cv
import foley
import numpy as np
from lettering import ASSETS, MOTION, Letterpress, bell

FPS, PLAY, WIDE, END = 30, 236, 274, 372
MATTE_END = 183
STILLS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
DEFAULT = {
    "before": "replay",
    "after": "回放",
    "title": "Nano Play",
    "fit": "cover",
    "focus_x": 0.5,
    "focus_y": 0.5,
    "start": 0.0,
    "height": 1080,
    "full": False,
    "sfx": True,
    **{k + "_db": 0.0 for k in foley.KEYS},
    "source_audio": True,
    "font_index": 0,
    "input": None,
    "font": None,
}


def options(args):
    """File names in JSON are relative to that JSON. Command line values take precedence."""
    data = DEFAULT.copy()
    if args.config:
        cfg_path = args.config.expanduser().resolve()
        cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
        if not isinstance(cfg, dict):
            raise TypeError("Config must be a JSON object")
        extra = cfg.keys() - data.keys()
        if extra:
            raise ValueError(f"Unknown config keys: {sorted(extra)}")
        for name in ("input", "font"):
            if cfg.get(name):
                cfg[name] = cfg_path.parent / Path(cfg[name]).expanduser()
        data.update(cfg)
    for key in DEFAULT:
        v = getattr(args, key, None)
        if v is not None:
            data[key] = v
    for name in ("input", "font"):
        if data[name] is not None:
            data[name] = Path(data[name]).expanduser().resolve()
            if not data[name].is_file():
                raise ValueError(f"Missing {name}: {data[name]}")
    for name in ("start", "focus_x", "focus_y"):
        v = data[name]
        if (
            type(v) not in (float, int)
            or not math.isfinite(v)
            or v < 0
            or (name != "start" and v > 1)
        ):
            raise ValueError(f"Invalid {name}: {v}")
    for name in foley.KEYS:
        foley.gain(data, name)
    for name in ("full", "sfx", "source_audio"):
        if type(data[name]) is not bool:
            raise TypeError(f"{name} must be true or false")
    if data["fit"] not in ("cover", "contain"):
        raise ValueError("fit must be cover or contain")
    if data["height"] not in (540, 720, 1080) or type(data["height"]) is not int:
        raise ValueError("height must be 540, 720 or 1080")
    if type(data["font_index"]) is not int or data["font_index"] < 0:
        raise ValueError("Invalid font_index")
    if args.mute:
        data["sfx"] = data["source_audio"] = False
    data["input"] = data["input"] or ASSETS / "demo.mp4"
    return argparse.Namespace(**data)


def inspect(path):
    raw = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=start_time:stream=codec_type,nb_frames,codec_name,r_frame_rate,duration,width,height,color_transfer,start_time",
            "-of",
            "json",
            str(path),
        ]
    )
    info = json.loads(raw)
    streams = info["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    if not video:
        raise ValueError(f"No video or image: {path.name}")
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    start = float(info.get("format", {}).get("start_time", 0))
    video["delay"] = max(0.0, float(video.get("start_time", start)) - start)
    return video, audio


def decoder(path, w, h, filters, *, gray=False, start=0, limit=None):
    """A bounded raw pipe. Early close is intentional for short clips and frame proofs."""
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-threads", "2", "-filter_threads", "2"]
    if start > 0:
        cmd += ["-ss", f"{start:.9f}"]
    cmd += ["-i", str(path), "-map", "0:v:0", "-an", "-sn", "-vf", filters]
    if limit:
        cmd += ["-frames:v", str(limit)]
    cmd += [
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "gray" if gray else "bgr24",
        "-",
    ]
    shape = (h, w) if gray else (h, w, 3)
    count = w * h * (1 if gray else 3)
    sent = 0
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        try:
            while True:
                raw = proc.stdout.read(count)
                if not raw:
                    break
                if len(raw) != count:
                    raise RuntimeError(f"Truncated frame: {path.name}")
                sent += 1
                yield np.frombuffer(raw, np.uint8).reshape(shape)
            if proc.wait():
                raise RuntimeError(f"Cannot decode: {path.name}")
        finally:
            if limit and sent == limit:
                if proc.wait():
                    raise RuntimeError(f"Cannot decode: {path.name}")
            elif proc.poll() is None:
                proc.stdout.close()
                proc.terminate()


def source_filter(cfg, w, h, still):
    # Square pixels, then one continuous stream through the monitor and full frame.
    xs, ys = cfg.focus_x, cfg.focus_y
    prefix = "" if still else "fps=30:round=near,"
    normal = "scale=round(iw*if(gt(sar\\,0)\\,sar\\,1)):ih,setsar=1,"
    scale = f"scale={w}:{h}:flags=lanczos:force_original_aspect_ratio="
    if cfg.fit == "cover":
        layout = scale + f"increase,crop={w}:{h}:(iw-ow)*{xs}:(ih-oh)*{ys}:exact=1"
    else:
        layout = scale + f"decrease,pad={w}:{h}:(ow-iw)*{xs}:(oh-ih)*{ys}:color=0x080912"
    return prefix + normal + layout + ",setsar=1,format=bgr24"


def monitor(stage, source, i):
    if not PLAY <= i < WIDE:
        raise ValueError("Monitor projection only exists from frame 236 through 273")
    h, w = source.shape[:2]
    quad = np.float32(MOTION[str(i)]["screen"]) * np.float32([w / 1920, h / 1080]) - 0.5
    hold = max(0, min(1, (i - 244) / (WIDE - 244 - 0.6)))
    v = 1.0 - hold**3 * (10 + hold * (-15 + hold * 6))
    pic = source.copy()
    if v > 0.001:
        # Model scan lines on the picture surface, fading before the flat-screen handoff.
        pic[::3] = cv.convertScaleAbs(pic[::3], alpha=1 - 0.079 * v)
        pic = cv.convertScaleAbs(pic, alpha=1 + 0.081 * bell(i, 236.44, 1.83), beta=1.6 * v)
        y, x = np.mgrid[-1.0:1.0:90j, -1.0:1.0:160j].astype("f")
        lobe = np.exp(-(((x + 0.39 + 0.64 * y) * 2.23) ** 2)) * (0.81 - 0.23 * y) * v * 0.112
        strip = cv.resize(np.uint8(lobe[:, :, None] * np.float32([162, 104, 84])), (w, h))
        cv.add(pic, strip, dst=pic)
    corners = np.float32([[-0.5, -0.5], [w - 0.5, -0.5], [w - 0.5, h - 0.5], [-0.5, h - 0.5]])
    m = cv.getPerspectiveTransform(corners, quad)
    projected = cv.warpPerspective(
        pic,
        m,
        (w, h),
        flags=cv.INTER_LINEAR if i < 254 else cv.INTER_CUBIC,
        borderMode=cv.BORDER_REPLICATE,
    )
    mask = np.zeros((h, w), np.uint8)
    cv.fillConvexPoly(mask, np.int32(np.rint(quad * 16)), 255, cv.LINE_AA, 4)
    cv.GaussianBlur(mask, (5, 5), max(0.48, (0.77 + 0.48 * bell(i, 236, 2)) * w / 1920), dst=mask)
    alpha = cv.cvtColor(mask, cv.COLOR_GRAY2BGR)
    return cv.add(
        cv.multiply(stage, 255 - alpha, scale=1 / 255.0),
        cv.multiply(projected, alpha, scale=1 / 255.0),
    )


def need(seq, name, i):
    image = next(seq, None)
    if image is None:
        raise RuntimeError(f"Missing {name} at frame {i}")
    return image


def frames(cfg, rig, still, only=None):
    h = cfg.height
    w = h * 16 // 9
    if only is not None and not 0 <= only < END:
        raise ValueError("Frame proofs take an opening frame number from 0 to 371")
    first = 0 if only is None else only
    with contextlib.ExitStack() as stack:

        def reader(*a, **kw):
            return stack.enter_context(contextlib.closing(decoder(*a, **kw)))

        plate = reader(
            ASSETS / "stage.mp4",
            w,
            h,
            f"scale={w}:{h}:flags=lanczos,format=bgr24",
            start=first / FPS,
            limit=1 if only is not None else WIDE,
        )
        matte = reader(
            ASSETS / "occlusion.mp4",
            w,
            h,
            f"scale={w}:{h}:flags=bicubic,format=gray",
            gray=True,
            start=first / FPS,
            limit=1 if only is not None else MATTE_END,
        )
        limit = None if cfg.full else END - PLAY
        if only is not None:
            limit = max(1, only - PLAY + 1)
        if still:
            limit = 1
        clip = reader(
            cfg.input, w, h, source_filter(cfg, w, h, still), start=cfg.start, limit=limit
        )
        previous = None
        consumed = 0
        i = first
        if only is not None and only > PLAY and not still:
            for _ in range(only - PLAY):
                frame = next(clip, None)
                if frame is None:
                    break
                previous = frame
                consumed += 1
        while True:
            if i < WIDE:
                stage = need(plate, "blank plate", i).copy()
                if i < MATTE_END:
                    mask = need(matte, "depth mask", i)
                    rig.draw(stage, mask, i)
                if i < PLAY:
                    yield stage
            if i >= PLAY:
                pic = next(clip, None)
                if pic is None:
                    if previous is None:
                        raise ValueError(
                            "No frames at this start time. Check --start and the input."
                        )
                    if cfg.full and i > WIDE and only is None:
                        break
                    if not still and consumed == i - PLAY:
                        print(
                            f"Short input ({consumed} frames). Holding the last frame to fill the requested duration."
                        )
                    pic = previous
                else:
                    previous = pic
                    consumed += 1
                yield monitor(stage, pic, i) if i < WIDE else pic
            i += 1
            if only is not None or (not cfg.full and i >= END):
                break


def video_command(path, w, h):
    return [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        f"{w}x{h}",
        "-framerate",
        "30",
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        "scale=in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p,setsar=1",
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-threads",
        "4",
        "-preset",
        "fast",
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
        str(path),
    ]


def mux(temp, video, cfg, source_audio, count):
    """The source starts at frame 236. Demo interactions play only on the demo plate."""
    use_audio = bool(cfg.source_audio and source_audio)
    if not use_audio and not cfg.sfx:
        return video
    output = temp / "mixed.mp4"
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(video)]
    filters = []
    labels = []
    samples = count * 1600
    if cfg.sfx:
        cue = temp / "machine.wav"
        foley.write(cue, gains=vars(cfg), demo=cfg.input == ASSETS / "demo.mp4", start=cfg.start)
        cmd += ["-i", str(cue)]
        filters.append(f"[1:a]apad,atrim=end_sample={samples}[fx]")
        labels.append("[fx]")
    if use_audio:
        idx = 1 + int(cfg.sfx)
        if cfg.start:
            cmd += ["-ss", f"{cfg.start:.9f}"]
        cmd += ["-i", str(cfg.input)]
        filters.append(
            f"[{idx}:a:0]aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo,"
            f"adelay={PLAY * 1600}S:all=1,apad,atrim=end_sample={samples},asetpts=N/SR/TB[source]"
        )
        labels.append("[source]")
    if len(labels) > 1:
        filters.append(
            "".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest[out]"
        )
        labels = ["[out]"]
    cmd += [
        "-filter_complex",
        ";".join(filters),
        "-map",
        "0:v:0",
        "-map",
        labels[0],
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-ar",
        "48000",
        "-t",
        f"{count / FPS:.9f}",
        "-map_metadata",
        "-1",
        "-movflags",
        "+faststart",
        str(output),
    ]
    sp.run(cmd, check=True)
    return output


def render(args):
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"Missing {tool} on PATH")
    cfg = options(args)
    dst = args.output.expanduser().resolve()
    if dst.is_relative_to(ASSETS) or dst in (
        cfg.input,
        cfg.font,
        args.config and args.config.expanduser().resolve(),
    ):
        raise ValueError("Use a separate output path outside assets")
    if dst.exists() and not args.replace:
        raise ValueError("Output exists. Choose another name or use --replace")
    ext = ".mp4" if args.frame is None else ".png"
    if dst.suffix.lower() != ext:
        raise ValueError(f"Choose a {ext} output")
    still = cfg.input.suffix.lower() in STILLS
    if still and (cfg.start or cfg.full):
        raise ValueError("Stills use 12.4 seconds. Omit --start and --full.")
    video, audio = inspect(cfg.input)
    if not still:
        # Both streams seek from the first displayed picture, even with audio pre-roll.
        cfg.start += video["delay"]
    if video.get("color_transfer") in ("smpte2084", "arib-std-b67"):
        raise ValueError("Use a tone-mapped SDR input")
    h = cfg.height
    w = h * 16 // 9
    cv.setNumThreads(2)
    rig = Letterpress(cfg.before, cfg.after, cfg.title, cfg.font, cfg.font_index)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent, prefix=".nano-tape-") as folder:
        temp = Path(folder)
        with contextlib.closing(frames(cfg, rig, still, args.frame)) as stream:
            if args.frame is None:
                silent = temp / "picture.mp4"
                count = 0
                with sp.Popen(video_command(silent, w, h), stdin=sp.PIPE) as proc:
                    try:
                        for image in stream:
                            proc.stdin.write(image.tobytes())
                            count += 1
                            if count in (130, 183, 236, 274) or count % 300 == 0:
                                print(f"Composed {count} frames", flush=True)
                    finally:
                        proc.stdin.close()
                    if proc.wait():
                        raise RuntimeError("FFmpeg encoding failed")
                result = mux(temp, silent, cfg, audio, count)
                out, sound = inspect(result)
                if (
                    (out["width"], out["height"]) != (w, h)
                    or out["r_frame_rate"] != "30/1"
                    or int(out["nb_frames"]) != count
                ):
                    raise RuntimeError("Output geometry or timing changed")
                if not cfg.full and count != END:
                    raise RuntimeError("Incorrect opening length")
                if bool(sound) != bool(cfg.sfx or (cfg.source_audio and audio)):
                    raise RuntimeError("Unexpected audio state")
                if sound and abs(float(sound["duration"]) - count / FPS) > 0.025:
                    raise RuntimeError("Audio and video duration mismatch")
                summary = f"{count} frames | {count / FPS:.3f}s | {'AAC' if sound else 'silent'}"
            else:
                result = temp / "proof.png"
                ok, b = cv.imencode(".png", next(stream))
                if not ok:
                    raise RuntimeError("Unable to render proof")
                result.write_bytes(b.tobytes())
                summary = f"F{args.frame}"
        if dst.exists() and not args.replace:
            raise ValueError("Another job wrote this output")
        os.replace(result, dst)
    print(f"{dst} | {w}x{h} | {summary}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-i", "--input", type=Path, help="Video or still. Default: bundled pixel-cursor demo"
    )
    parser.add_argument("-o", "--output", required=True, type=Path)
    parser.add_argument("--config", type=Path, help="JSON preset. CLI values override this file")
    parser.add_argument("--before", help="First line on the registration paper")
    parser.add_argument("--after", help="Highlighted replacement word")
    parser.add_argument("--title", help="Title springing out from behind the tape")
    parser.add_argument("--start", type=float, help="Input video offset in seconds")
    parser.add_argument("--fit", choices=("cover", "contain"))
    parser.add_argument(
        "--focus-x", type=float, help="Horizontal crop or padding alignment, 0 through 1"
    )
    parser.add_argument(
        "--focus-y", type=float, help="Vertical crop or padding alignment, 0 through 1"
    )
    parser.add_argument(
        "--font", type=Path, help="Optional local TTF, OTF or TTC with all required glyphs"
    )
    parser.add_argument("--font-index", type=int, help="Font face in a TTC")
    parser.add_argument("--height", type=int, choices=(540, 720, 1080))
    parser.add_argument(
        "--frame", type=int, help="Render one proof to .png, zero-based frame 0–371"
    )
    parser.add_argument(
        "--full",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Keep the remaining video beyond the opening",
    )
    parser.add_argument(
        "--sfx",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Elastic sound effects, on by default",
    )
    foley.gain_flags(parser)
    parser.add_argument(
        "--source-audio",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Input audio from frame 236, on by default",
    )
    parser.add_argument("--mute", action="store_true", help="No audio, including sound effects")
    parser.add_argument("--replace", action="store_true", help="Allow replacing the named output")
    try:
        render(parser.parse_args())
    except (OSError, ValueError, TypeError, RuntimeError, sp.CalledProcessError, cv.error) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
