"""Typeset one line at a time. Project glyphs, not a flat screen overlay, in the filmed camera."""

import json
import math
import os
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import ImageFont

ASSETS = Path(__file__).resolve().parents[1] / "assets"
MOTION = json.loads((ASSETS / "motion.json").read_text(encoding="utf-8"))
SIZES = {"before": (748, 181, -0.026), "after": (547, 197, 0.02), "title": (858, 162, -0.033)}


@dataclass
class Glyph:
    x: float
    y: float
    w: float
    h: float
    alpha: np.ndarray


def candidates(role, asian):
    home = Path.home()
    if asian:
        for p in ("AlibabaPuHuiTi-3-95-ExtraBold.ttf", "AlibabaPuHuiTi-3-85-Bold.ttf"):
            yield home / "Library" / "Fonts" / p, 0
        yield Path("/System/Library/Fonts/PingFang.ttc"), 2
        yield Path("/System/Library/Fonts/STHeiti Medium.ttc"), 0
        yield Path("/System/Library/Fonts/Supplemental/Songti.ttc"), 1
        yield Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "msyhbd.ttc", 0
        yield Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"), 2
        yield Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"), 0
        yield Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"), 2
        yield home / ".local/share/fonts/NotoSansSC-Bold.ttf", 0
    yield Path("/System/Library/Fonts/Avenir Next.ttc"), 9 if role == "before" else 0
    yield Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"), 0
    yield Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "arialbd.ttf", 0
    yield Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), 0
    yield Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"), 0
    yield Path("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"), 0


def signature(ft, ch):
    mask = ft.getmask(ch, mode="L")
    return mask.size, bytes(mask)


def font_for(text, role, custom):
    cjk = any(unicodedata.east_asian_width(ch) in ("F", "W") for ch in text)
    choices = [custom] if custom else candidates(role, cjk)
    for file, index in choices:
        if not file.is_file():
            continue
        try:
            probe = ImageFont.truetype(str(file), 80, index=index)
        except OSError:
            continue
        tofu = signature(probe, chr(0x10FFFF))
        if any(
            signature(probe, ch) == tofu or not probe.getmask(ch).getbbox()
            for ch in set(text)
            if not ch.isspace()
        ):
            continue
        print(f"  {role}: {file.name} [{index}]", file=sys.stderr)
        return ImageFont.truetype(str(file), 560, index=index)
    raise ValueError(
        f"找不到能完整显示「{text}」的字体。请用 --font 指定包含这些字的粗体 TTF/OTF/TTC，可选 --font-index。"
    )


def typeset(text, role, custom=None):
    font = font_for(text, role, custom)
    width, height, spacing = SIZES[role]
    pen = 0.0
    shapes = []
    for ch in text:
        if not ch.isspace():
            mask, offset = font.getmask2(ch, mode="L", anchor="ls")
            data = np.asarray(mask, dtype="uint8").reshape((mask.size[1], mask.size[0]))
            left, top, w, h = cv.boundingRect(data)
            if w * h == 0:
                raise ValueError("Empty glyph: " + ch)
            shapes.append(
                (
                    pen + offset[0] + left,
                    offset[1] + top,
                    data[top : top + h, left : left + w].copy(),
                )
            )
        pen += font.getlength(ch) + font.size * spacing
        if ch == "W" and role == "title":
            pen -= font.size * 0.043
    left = min(g[0] for g in shapes)
    right = max(g[0] + g[2].shape[1] for g in shapes)
    top = min(g[1] for g in shapes)
    bottom = max(g[1] + g[2].shape[0] for g in shapes)
    midx, midy = (left + right) / 2, (top + bottom) / 2
    stretch = 1.30 if role == "after" else 1.0
    sy = min(width / (right - left) / stretch, height / (bottom - top))
    sx = sy * stretch
    if role == "after" and len(shapes) == 2:
        sx = min(width / (right - left), sy * 1.36)
    result = []
    for x, y, data in shapes:
        h, w = data.shape
        pixel_scale = min(1, max(0.04, 3.1 * max(sx, sy)))
        if pixel_scale < 0.95:
            data = cv.resize(
                data,
                (max(1, round(w * pixel_scale)), max(1, round(h * pixel_scale))),
                interpolation=cv.INTER_AREA,
            )
        result.append(Glyph((x + w / 2 - midx) * sx, (midy - y - h / 2) * sy, w * sx, h * sy, data))
    if (bottom - top) * sy < 62:
        print(f"  {role} 字符较多，缩小至一行。建议在小屏检查可读性。", file=sys.stderr)
    return result


def line(text, role, custom=None):
    if (
        not isinstance(text, str)
        or not text.strip()
        or len(text) > 32
        or any(unicodedata.category(c).startswith("C") for c in text)
    ):
        raise ValueError(f"{role} 需要 1–32 个可见字符，只支持单行")
    text = text.strip()
    if custom is None:
        built = json.loads((ASSETS / "examples" / "titles.json").read_text(encoding="utf-8"))
        entry = built.get(role, {}).get(text)
        if entry:
            pic = cv.imdecode(
                np.frombuffer((ASSETS / "examples" / entry["file"]).read_bytes(), np.uint8), 0
            )
            if pic is None:
                raise ValueError("Cannot read example lettering")
            return [
                Glyph(x, y, w, h, pic[:ph, start : start + pw])
                for x, y, w, h, start, pw, ph in entry["glyphs"]
            ]
    return typeset(text, role, custom)


def smooth(v, a=0, b=1):
    x = min(1, max(0, (v - a) / (b - a)))
    return x * x * (3 - 2 * x)


def bell(x, m, s):
    return math.exp(-(((x - m) / s) ** 2))


def bounce(t, start, length=15.41, damp=5.42, period=2.64):
    k = max(0, min(1, (t - start) / length))
    angle = math.pi * period
    return 1 - math.exp(-k * damp) * (math.cos(k * angle) + damp * math.sin(k * angle) / angle) * (
        1 - smooth(k, 0.71, 1)
    )


def rotation(rx, ry, rz):
    x, y, z = map(math.radians, (rx, ry, rz))
    c, s = math.cos, math.sin
    return (
        np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]])
        @ np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]])
        @ np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]])
    )


def place(g, pose, proj):
    x, y, z, sx, sy, rx, ry, rz, shear = pose
    rot = rotation(rx, ry, rz)
    points = np.array([[-0.5, 0.5], [0.5, 0.5], [0.5, -0.5], [-0.5, -0.5]]) * [g.w, g.h]
    points[:, 0] += shear * points[:, 1]
    world = points @ [rot[:, 0] * sx, rot[:, 1] * sy] + np.array([x, y, z])
    front = world @ proj[:, :3].T + proj[:, 3]
    offset = proj[:, :3] @ rot[:, 2]
    return front, offset


def project(positions, z=0.0):
    front, offset = positions
    clip = front + offset[None, :] * z
    return np.float32(clip[:, :2] / clip[:, 2:3] - 0.5)


def warp_glyph(canvas, alpha, quad):
    h, w = alpha.shape
    th, tw = canvas.shape
    x, y, cw, ch = cv.boundingRect(quad)
    l, t = max(0, x - 1), max(0, y - 1)
    r, b = min(tw, x + cw + 2), min(th, y + ch + 2)
    if l >= r or t >= b or abs(cv.contourArea(quad)) < 0.75:
        return
    src = np.float32([[-0.5, -0.5], [w - 0.5, -0.5], [w - 0.5, h - 0.5], [-0.5, h - 0.5]])
    m = cv.getPerspectiveTransform(src, quad - np.float32([l, t]))
    sample = cv.warpPerspective(alpha, m, (r - l, b - t), flags=cv.INTER_LINEAR)
    dst = canvas[t:b, l:r]
    cv.max(dst, sample, dst=dst)


def mask_layer(shape, glyphs, z):
    a = np.zeros(shape, dtype="uint8")
    for g, coord in glyphs:
        warp_glyph(a, g.alpha, project(coord, z))
    return a


def shifted(a, x, y):
    return cv.warpAffine(a, np.float32([[1, 0, x], [0, 1, y]]), (a.shape[1], a.shape[0]))


def soften(a, r):
    if r < 0.26:
        return a
    if r < 3:
        return cv.GaussianBlur(a, (0, 0), r)
    small = cv.resize(
        a, (max(1, a.shape[1] // 3), max(1, a.shape[0] // 3)), interpolation=cv.INTER_AREA
    )
    return cv.resize(cv.GaussianBlur(small, (0, 0), r / 3), (a.shape[1], a.shape[0]))


def tint(image, alpha, bgr, amount=1.0):
    box = cv.boundingRect(alpha)
    if not box[2]:
        return
    x, y, w, h = box
    roi = image[y : y + h, x : x + w]
    a = alpha[y : y + h, x : x + w, None].astype("f") * (amount / 255.0)
    roi[:] = np.clip(roi + (np.float32(bgr) - roi) * a + 0.5, 0, 255).astype("uint8")


def bounds(glyphs, depth, w, h, pad):
    pts = np.vstack([project(m, z) for g, m in glyphs for z in [0, -depth]])
    lo = np.floor(pts.min(0) - pad).astype(int)
    hi = np.ceil(pts.max(0) + pad).astype(int)
    left, top = np.maximum(lo, 0)
    right, bottom = np.minimum(hi, [w, h])
    if left >= right or top >= bottom:
        return None

    def local(q):
        p, d = q
        return p - p[:, 2:3] * [left, top, 0], d - d[2] * np.array([left, top, 0])

    return np.s_[top:bottom, left:right], [(g, local(m)) for g, m in glyphs]


def plate_text(image, covered, word, info, role, scale):
    # The rolling split is in local paper coordinates. The hand, strap and case occlude both inks.
    split = info["split"]
    dark = role == "before"
    if (dark and split > 412) or (not dark and split < -406):
        return
    proj = np.array(info["plane"])
    proj[:2] *= scale
    t = info["t"]
    glyphs = []
    for i, g in enumerate(word):
        if dark:
            deform = bell(t, 32.6 + i * 0.67, 2.36)
            pose = (g.x, g.y - 3.1 * deform, 6.22, 1, 1 - 0.045 * deform, 0, 0, 0, 0)
        else:
            rise = bounce(t, 42 + 5 * i / max(1, len(word) - 1), 16, 4.2, 2.89)
            pose = (
                g.x,
                g.y + 7.8 * (rise - 1),
                10.6,
                1,
                0.91 + 0.09 * rise,
                0,
                0,
                1.6 * (1 - rise),
                0.167,
            )
        glyphs.append((g, place(g, pose, proj)))
    box = bounds(glyphs, 9, *image.shape[1::-1], 26 * scale)
    if box is None:
        return
    region, local = box
    base = image[region]
    work = base.copy()
    a = mask_layer(base.shape[:2], local, 0)
    thickness = mask_layer(base.shape[:2], local, -5.4)
    shadow = soften(shifted(thickness, -3.6 * scale, 6.5 * scale), 5.8 * scale)
    tint(work, shadow, (21, 15, 18), 0.45)
    if dark:
        tint(work, thickness, (22, 14, 18))
        tint(work, a, (9, 4, 7))
    else:
        tint(work, shifted(thickness, 6.2 * scale, 6.8 * scale), (217, 249, 244), 0.94)
        tint(work, thickness, (42, 36, 26))
        tint(work, a, (22, 16, 6))
    limit = covered[region]
    if -405 < split < 406:
        # A line in paper space projects to a line even as the paper tilts away.
        h = np.linalg.inv(proj[:, [0, 1, 3]])
        l = h[0] - split * h[2]
        y, x = np.ogrid[region[0], region[1]]
        distance = (l[0] * (x + 0.5) + l[1] * (y + 0.5) + l[2]) / math.hypot(l[0], l[1])
        mix = np.clip(0.5 + distance / (max(1.0, 2.5 * scale)), 0, 1)
        limit = np.uint8(limit * (mix if dark else 1 - mix) + 0.5)
    opacity = limit[:, :, None].astype("f") / 255.0
    base[:] = np.uint8(base + (work.astype("f") - base) * opacity + 0.5)


def title(image, covered, word, info, scale):
    t = info["t"]
    if t <= 88.62:
        return
    proj = np.array(info["plane"])
    proj[:2] *= scale
    glyphs = []
    for i, g in enumerate(word):
        start = 88.62 + 2.464 * i / max(1, len(word) - 1)
        e = bounce(t, start)
        if e < 0.002:
            continue
        spring = min(1, e * 1.7)
        sy = 1 + 0.19 * bell(t, start + 3.83, 2.66) - 0.071 * bell(t, start + 10, 2.01)
        sx = 1 - 0.22 * bell(t, start + 4.28, 3.52)
        pos = (
            g.x * (0.47 + 0.53 * e),
            g.y - 106 + 386 * e + 122 * smooth(t, 105, 118),
            43.4 + 17 * e,
            sx * spring,
            sy * spring,
            72 * (e - 1),
            9 * (1 - e),
            -8 * (1 - e),
            0,
        )
        glyphs.append((g, place(g, pos, proj)))
    if not glyphs:
        return
    box = bounds(glyphs, 88, *image.shape[1::-1], 12 * scale)
    if box is None:
        return
    region, local = box
    base = image[region]
    shape = base.shape[:2]
    front = mask_layer(shape, local, 0)
    # Integrate the projected 88 mm ceramic and lavender side walls at screen resolution.
    extent = max(
        float(np.max(np.linalg.norm(project(m) - project(m, -88), axis=1))) for _, m in local
    )
    n = min(48, max(3, math.ceil(extent / 1.5)))
    body = np.zeros_like(front)
    face = np.zeros_like(front)
    for z in np.linspace(-88, 0, n + 1)[:-1]:
        layer = mask_layer(shape, local, z)
        cv.max(body, layer, dst=body)
        if z >= -43:
            cv.max(face, layer, dst=face)
    cv.max(body, front, dst=body)
    cv.max(face, front, dst=face)
    blur = scale * (0.67 + min(8.0, 0.53 * max(0, t - 102)) + 1.39 * bell(t, 92, 2.49))
    rim = cv.dilate(body, np.ones((3, 3), np.uint8)) if scale > 0.65 else body
    highlight = cv.subtract(front, shifted(front, -1.4 * scale, 1.3 * scale))
    # Combine premultiplied layers before softening so the rim never produces dark fringes.
    rgb = body[:, :, None] * np.float32([0.73, 0.47, 0.44])
    rgb += face[:, :, None] * np.float32([0.13, 0.28, 0.29])
    rgb += front[:, :, None] * np.float32([0.116, 0.184, 0.186])
    rgb += highlight[:, :, None] * np.float32([0.022, 0.058, 0.058])
    rgb = np.uint8(np.clip(rgb + 0.5, 0, 255))
    alpha = soften(cv.addWeighted(body, 0.73, rim, 0.27, 0), blur)
    rgb = soften(rgb, blur)
    occ = covered[region][:, :, None].astype("f") / 255.0
    base[:] = np.uint8(
        np.clip(
            base * (1.0 - occ * (alpha[:, :, None] / np.float32(255.0))) + rgb * occ + 0.5, 0, 255
        )
    )


class Letterpress:
    def __init__(self, before, after, main, font=None, font_index=0):
        custom = (Path(font).expanduser(), font_index) if font else None
        self.words = {
            role: line(text, role, custom) for role, text in zip(SIZES, (before, after, main))
        }

    def draw(self, frame, mask, i):
        """Modify an unlettered frame in place. White in the matte means type is visible."""
        info = MOTION.get(str(i))
        if not info or not mask.size:
            return
        scale = frame.shape[1] / 1920
        if i < 130:
            plate_text(frame, mask, self.words["before"], info, "before", scale)
            plate_text(frame, mask, self.words["after"], info, "after", scale)
        elif 143 <= i < 185:
            title(frame, mask, self.words["title"], info, scale)
