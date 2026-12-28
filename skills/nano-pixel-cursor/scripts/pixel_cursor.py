"""Project a 3D porcelain cursor onto clean plates using Nano cursor tracks."""

import json
import math
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cv2 as cv
import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / "assets"
STYLE = json.loads((ASSETS / "style.json").read_text(encoding="utf-8"))
HZ = 60


def smooth(x, a, b):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def check_num(name, v, low=-math.inf, high=math.inf):
    if type(v) not in (float, int) or not math.isfinite(v) or not low <= v <= high:
        raise ValueError(f"{name} must be a finite number in [{low}, {high}], got {v!r}")
    return float(v)


@dataclass(frozen=True)
class Pose:
    x: float
    y: float
    shape: str = "arrow"
    press: float = 0.0
    opacity: float = 1.0
    scale: float = 1.0
    angle: float = 0.0


HIDDEN = Pose(0.5, 0.5, opacity=0)
RANGES = {
    "x": (-5, 6),
    "y": (-5, 6),
    "press": (0, 1),
    "opacity": (0, 1),
    "scale": (0.05, 5),
    "angle": (-3600, 3600),
}


class Track:
    """Keys use normalized plate coordinates. Numeric values are inherited. Shape steps on the key."""

    def __init__(self, data):
        if not isinstance(data, dict):
            raise TypeError("Track must be a JSON object")
        extra = data.keys() - {
            "keys",
            "duration",
            "size",
            "follow",
            "squeeze",
            "safe",
            "fps",
            "turn",
            "shadow",
            "select",
        }
        if extra:
            raise ValueError(f"Unknown track settings: {sorted(extra)}")
        self.duration = check_num("duration", data.get("duration"), 1e-6)
        self.size = check_num("size", data.get("size", 1), 0.1, 4)
        self.follow = check_num("follow", data.get("follow", 1), 0, 2)
        self.squeeze = check_num("squeeze", data.get("squeeze", 1), 0, 2)
        self.turn = check_num("turn", data.get("turn", 0.16667), 0, 1)
        self.shadow = check_num("shadow", data.get("shadow", 1), 0, 2)
        self.safe = data.get("safe", False)
        if type(self.safe) is not bool:
            raise ValueError("safe must be true or false")
        self.fps = check_num("fps", data.get("fps", HZ), 1, 240)
        self.times, self.states, self.easing = [], [], []
        keys = data.get("keys")
        if not isinstance(keys, list) or not keys:
            raise ValueError("Need at least one cursor key")
        state = vars(Pose(0.5, 0.5)).copy()
        self.changes = []
        self.transitions = []
        for i, k in enumerate(keys):
            if not isinstance(k, dict) or (not i and not {"x", "y"} <= k.keys()):
                raise ValueError("Keys must be objects. Supply x and y on the first key.")
            extra = k.keys() - state.keys() - {"t", "ease"}
            if extra:
                raise ValueError(f"Unknown fields on key {i}: {sorted(extra)}")
            t = check_num(f"keys[{i}].t", k.get("t"), 0, self.duration)
            if i and t <= self.times[-1]:
                raise ValueError(f"Key times must increase strictly, check key {i}")
            for field, limits in RANGES.items():
                if field in k:
                    state[field] = check_num(f"keys[{i}].{field}", k[field], *limits)
            if "shape" in k:
                state["shape"] = k["shape"]
            if state["shape"] == "grab":
                state["shape"] = "point"
            if state["shape"] not in ("point", "arrow"):
                raise ValueError(f"Unknown shape on key {i}. Choose point or arrow")
            ease = k.get("ease", "smooth")
            if ease not in ("smooth", "linear", "hold"):
                raise ValueError(f"Unknown incoming ease on key {i}")
            if self.states and self.states[-1].shape != state["shape"]:
                self.changes.append(t)
                self.transitions.append(state["shape"])
            self.times.append(t)
            self.states.append(Pose(**state))
            self.easing.append(ease)

        self.select = data.get("select", [])
        if self.select:
            if not isinstance(self.select, list) or len(self.select) != 3:
                raise ValueError("select requires [press, release, clear] times in seconds")
            start, stop, end = [check_num("select", n, 0, self.duration) for n in self.select]
            if not self.times[0] <= start < stop <= end <= self.duration:
                raise ValueError(
                    "select must begin on or after the first key and end within duration"
                )

    def pose(self, t):
        if t < 0 or t >= self.duration:
            return HIDDEN
        i = bisect_right(self.times, t + 1e-9)
        if not i:
            return HIDDEN
        a = self.states[i - 1]
        if i == len(self.times) or self.easing[i] == "hold":
            return a
        b = self.states[i]
        u = max(0.0, (t - self.times[i - 1]) / (self.times[i] - self.times[i - 1]))
        if self.easing[i] == "smooth":
            u = u**3 * (10 + u * (6 * u - 15))
        return Pose(
            **{n: getattr(a, n) + (getattr(b, n) - getattr(a, n)) * u for n in RANGES},
            shape=a.shape,
        )

    def turn_index(self, t):
        """Complete the flip at the requested shape key. Never anticipate the previous change."""
        shape = self.pose(t).shape
        j = bisect_right(self.changes, t + 1e-9)
        steps = STYLE["turn_steps"]
        if not self.turn or j >= len(self.changes):
            return steps if shape == "point" else 0
        end = self.changes[j]
        start = max(end - self.turn, self.changes[j - 1] if j else self.times[0])
        if t <= start:
            return steps if shape == "point" else 0
        k = smooth(t, start, end)
        return round(steps * (k if self.transitions[j] == "point" else (1 - k)))


def target(p):
    vis = (
        smooth(p.x, -0.07, 0.115)
        * (1 - smooth(p.x, 0.88, 1.06))
        * smooth(p.y, -0.04, 0.08)
        * (1 - smooth(p.y, 0.88, 1.03))
        * p.opacity
    )
    return np.array(((p.x - 0.5) * 0.051, (p.y - 0.5) * 0.04, 0.04 + 0.017 * p.press)) * vis


class Motion:
    """Seekable 60 Hz spring. Smoothing the camera never delays the fingertip."""

    def __init__(self, track):
        self.track = track
        self.s = np.zeros(3)
        self.v = np.zeros(3)
        self.samples = []

    def camera(self, t):
        tr = self.track
        if not tr.follow or t <= 0 or t >= tr.duration:
            return np.zeros(3)
        j = t * HZ
        n = math.floor(j)
        while len(self.samples) <= n + 1:
            k = len(self.samples)
            self.v = 0.54 * self.v + 0.113 * (target(tr.pose(k / HZ)) - self.s)
            self.s = self.s + self.v
            self.samples.append(self.s)
        window = smooth(j, 0, 11) * (1 - smooth(j, tr.duration * HZ - 13, tr.duration * HZ))
        return (self.samples[n] * (1 - (j - n)) + self.samples[n + 1] * (j - n)) * (
            window * tr.follow
        )


@lru_cache(maxsize=17)
def sprite(index):
    name = "arrow" if index == 0 else "point" if index == 16 else f"turn-{index:02}"
    path = ASSETS / (name + ".png")
    image = cv.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv.IMREAD_UNCHANGED)
    if image is None or image.ndim != 3 or image.shape[2] != 4 or image.shape[0] != image.shape[1]:
        raise ValueError(f"Invalid transparent sprite: {path}")
    a = image.astype(np.float32) / 255.0
    a[:, :, :3] *= a[:, :, 3:4]
    return a


@lru_cache(maxsize=35)
def mip(index, side):
    return cv.resize(sprite(index), (side, side), interpolation=cv.INTER_AREA)


def stamp(w, h, p, index, unit, shadow):
    """Return a premultiplied BGRA tile and its crop box. Project about the fixed contact point."""
    side = STYLE["side"] * unit * p.scale * (1 - 0.119 * p.press)
    n = min(sprite(index).shape[0], max(32, 32 * math.ceil(side * 1.7 / 32)))
    src = mip(index, n)
    pivot = np.array(STYLE["hotspot"]) * n / STYLE["canvas"] - 0.5
    m = cv.getRotationMatrix2D(tuple(pivot), -p.angle, side / n)
    # Pressing the shell shortens the local Y axis and broadens X, keeping the same pivot.
    m[:, :2] *= [1 + 0.036 * p.press, 1 - 0.037 * p.press]
    m[:, 2] = np.array([p.x * w, p.y * h]) - m[:, :2] @ pivot
    corners = np.array([[0, 0], [n, 0], [0, n], [n, n]], dtype=float) @ m[:, :2].T + m[:, 2]
    sigma = max(0.65, side * (0.038 - 0.019 * p.press))
    offset = side * (0.080 - 0.055 * p.press)
    margin = 4 * sigma + offset + 2
    left, top = np.maximum([0, 0], np.floor(corners.min(axis=0) - margin).astype(int))
    right, bottom = np.minimum([w, h], np.ceil(corners.max(axis=0) + margin).astype(int))
    if right <= left or bottom <= top:
        return None
    m[:, 2] -= [left, top]
    size = (int(right - left), int(bottom - top))
    tile = cv.warpAffine(src, m, size, flags=cv.INTER_LINEAR)
    if shadow:
        m[:, 2] += [-0.46 * offset, offset]
        a = cv.warpAffine(src[:, :, 3], m, size)
        q = max(1, math.floor(sigma / 3.0))
        if q > 1:
            a = cv.resize(
                a, (max(1, size[0] // q), max(1, size[1] // q)), interpolation=cv.INTER_AREA
            )
        a = cv.GaussianBlur(a, (0, 0), sigma / q, borderType=cv.BORDER_CONSTANT)
        if q > 1:
            a = cv.resize(a, size)
        a *= shadow * (0.34 + 0.11 * p.press) * (1.0 - tile[:, :, 3])
        tile[:, :, :3] += a[:, :, None] * np.array([0.16, 0.082, 0.061], dtype="f")
        tile[:, :, 3] += a
    return (slice(top, bottom), slice(left, right)), tile * p.opacity


class Cursor:
    def __init__(self, spec):
        self.track = spec if isinstance(spec, Track) else Track(spec)
        self.motion = Motion(self.track)
        self.wh = None

    def _prepare(self, w, h):
        self.wh = w, h
        self.unit = min(w, h) / 720
        self.X = np.arange(w, dtype=np.float32)[None, :]
        self.Y = np.arange(h, dtype=np.float32)[:, None]
        self.mask = (
            np.clip((0.85 - self.Y / h) / 0.14, 0, 1) if self.track.safe else np.ones_like(self.Y)
        )

    def _push(self, frame, p):
        # The original desk set uses elliptical compression, not a trailing smear.
        w, h = self.wh
        x, y = p.x * w, p.y * h
        rx = (51.33 + 14 * max(0.0, p.scale * self.track.size - 1)) * self.unit
        ry = rx * 51 / 77
        left, right = max(0, math.floor(x - 1.85 * rx)), min(w, math.ceil(x + 1.85 * rx) + 1)
        top, bottom = max(0, math.floor(y - 1.85 * ry)), min(h, math.ceil(y + 1.85 * ry) + 1)
        if left >= right or top >= bottom:
            return
        dx, dy = self.X[:, left:right] - x, self.Y[top:bottom] - y
        f = np.maximum(0, 1 - 0.32 * ((dx / rx) ** 2 + (dy / ry) ** 2)) ** 3
        f *= self.mask[top:bottom] * (p.opacity * (0.057 + 0.095 * p.press) * self.track.squeeze)
        mx = self.X[:, left:right] + f * dx
        my = self.Y[top:bottom] + f * dy
        frame[top:bottom, left:right] = cv.remap(
            frame,
            mx.astype("f", copy=False),
            my.astype("f", copy=False),
            cv.INTER_CUBIC,
            borderMode=cv.BORDER_REPLICATE,
        )

    def _follow(self, frame, camera):
        dx, dy, z = (float(v) for v in camera)
        if z < 0.00015:
            return frame
        w, h = self.wh
        cx, cy = (w - 1) * 0.5, (h - 1) * 0.5
        dx = np.clip(dx * w, -cx * z / (1 + z), cx * z / (1 + z))
        dy = np.clip(dy * h, -cy * z / (1 + z), cy * z / (1 + z))
        if not self.track.safe:
            inverse = np.array(
                [[1 / (1 + z), 0, cx * z / (1 + z) + dx], [0, 1 / (1 + z), cy * z / (1 + z) + dy]]
            )
            return cv.warpAffine(
                frame,
                inverse,
                (w, h),
                flags=cv.INTER_CUBIC | cv.WARP_INVERSE_MAP,
                borderMode=cv.BORDER_REPLICATE,
            )
        m = self.mask
        inv = 1 / (1 + m * z)
        mx = (self.X - cx) * inv + cx + m * np.float32(dx)
        my = (self.Y - cy) * inv + cy + m * np.float32(dy)
        return cv.remap(
            frame,
            mx,
            np.broadcast_to(my, (h, w)).copy(),
            cv.INTER_CUBIC,
            borderMode=cv.BORDER_REPLICATE,
        )

    def _tile(self, w, h, t, p):
        if p.opacity <= 0.0001:
            return None
        return stamp(
            w, h, p, self.track.turn_index(t), min(w, h) / 720 * self.track.size, self.track.shadow
        )

    def _marquee(self, frame, t):
        """Draw a paper-space selection with a pinned first corner and four square handles."""
        if not self.track.select:
            return
        start, stop, end = self.track.select
        if not start <= t < end:
            return
        a = self.track.pose(start)
        b = self.track.pose(min(t, stop))
        h, w = frame.shape[:2]
        left, right = sorted([round(a.x * w), round(b.x * w)])
        top, bottom = sorted([round(a.y * h), round(b.y * h)])
        unit = min(w, h) / 720
        margin = max(2, round(5 * unit))
        x0, y0 = max(0, left - margin - 3), max(0, top - margin - 3)
        x1, y1 = min(w, right + margin + 4), min(h, bottom + margin + 4)
        if x0 >= x1 or y0 >= y1:
            return
        src = np.zeros((y1 - y0, x1 - x0, 4), "uint8")
        first = (left - x0, top - y0)
        last = (right - x0, bottom - y0)
        edge = (36, 104, 76, 249)
        cv.rectangle(src, first, last, (53, 244, 197, 104), -1)
        cv.rectangle(src, first, last, edge, max(1, round(1.63 * unit)))
        for x in [first[0], last[0]]:
            for y in [first[1], last[1]]:
                cv.rectangle(
                    src,
                    (x - margin, y - margin),
                    (x + margin, y + margin),
                    (249, 248, 248, 255),
                    -1,
                )
                cv.rectangle(
                    src,
                    (x - margin, y - margin),
                    (x + margin, y + margin),
                    edge,
                    max(1, round(1.63 * unit)),
                )
        area = frame[y0:y1, x0:x1]
        if frame.shape[2] == 4:
            area[:] = src
        else:
            alpha = src[:, :, 3:4].astype("f") / 255.0
            area[:] = np.uint8(area * (1 - alpha) + src[:, :, :3] * alpha + 0.5)

    def overlay(self, w, h, t):
        """Straight alpha for downstream editors. No movement of the underlying plate."""
        result = np.zeros((h, w, 4), dtype="uint8")
        self._marquee(result, t)
        item = self._tile(w, h, t, self.track.pose(t))
        if item:
            region, tile = item
            if self.track.select:
                below = result[region].astype("f") / 255.0
                below[:, :, :3] *= below[:, :, 3:4]
                tile += below * (1 - tile[:, :, 3:4])
            alpha = tile[:, :, 3:4]
            tile[:, :, :3] /= np.maximum(alpha, 1e-6)
            result[region] = np.rint(255 * tile).clip(0, 255).astype("uint8")
        return result

    def render(self, bgr, t):
        if bgr.ndim != 3 or bgr.shape[2] != 3 or bgr.dtype != np.uint8:
            raise ValueError("Expected a uint8 H x W x 3 BGR frame")
        h, w = bgr.shape[:2]
        if self.wh != (w, h):
            self._prepare(w, h)
        p = self.track.pose(t)
        out = bgr.copy()
        self._marquee(out, t)
        if p.opacity > 0.0001:
            if self.track.squeeze:
                self._push(out, p)
            item = self._tile(w, h, t, p)
            if item:
                region, tile = item
                out[region] = np.rint(
                    out[region] * (1 - tile[:, :, 3:4]) + 255 * tile[:, :, :3]
                ).clip(0, 255)
        return self._follow(out, self.motion.camera(t))
