"""The moving controls on the included demo, separate from the actual cursor compositor."""

from functools import lru_cache

import cv2 as cv
import numpy as np
from pixel_cursor import ASSETS


@lru_cache(maxsize=3)
def piece(name):
    image = cv.imdecode(np.frombuffer((ASSETS / (name + ".png")).read_bytes(), np.uint8), -1)
    alpha = image[:, :, 3:] / np.float32(255)
    return np.float32(image[:, :, :3]) * alpha, 1 - alpha


def place(frame, name, x, y, shrink=1.0):
    color, back = piece(name)
    if shrink != 1:
        color = cv.resize(color, None, fx=shrink, fy=shrink, interpolation=cv.INTER_AREA)
        back = cv.resize(back, (color.shape[1], color.shape[0]))[:, :, None]
    h, w = color.shape[:2]
    left, top = round(x - w / 2), round(y - h / 2)
    region = frame[top : top + h, left : left + w]
    region[:] = np.rint(color + region * back).clip(0, 255).astype("uint8")


def draw(plate, p, t):
    """Move the play cap and track knob with the same normalized coordinates as the demo keys."""
    frame = plate.copy()
    pressed = p.press if t < 1.5 else 0
    running = 1.1 <= t < 4.12
    knob = 0.381 if t < 2.19 else p.x if t <= 3.25 else 0.757
    # Reset while the arrow leaves, ready for another loop.
    u = max(0, min(1, (t - 4.12) / 0.37))
    knob += (0.381 - knob) * u * u * (3 - 2 * u)
    knob = min(0.825, max(0.344, knob))
    x = round(knob * 1920)
    if running:
        cv.circle(frame, (289, 758), 8, (88, 245, 211), -1, cv.LINE_AA)
    place(frame, "pause" if running else "play", 386, 532 + 7 * pressed, 1 - 0.05 * pressed)
    cv.line(frame, (651, 695), (x, 695), (242, 157, 134), 12, cv.LINE_AA)
    place(
        frame,
        "slider",
        x,
        704 + 6 * (p.press if t > 1.8 else 0),
        1 - 0.065 * (p.press if t > 1.8 else 0),
    )
    phase = max(0, min(t - 1.1, 3.02)) * (1 - u * u * (3 - 2 * u))
    gain = max(0, min(1, phase * 6, (4.27 - t) * 6))
    for i in range(91):
        xx = round(662 + i * 10.28)
        theta = 0.196 * i - 6.8 * phase
        y = 4 + round(
            (0.44 + 0.56 * abs(np.sin(0.58 * theta + 0.37)))
            * (16 + 27 * abs(np.cos(theta)) + 10 * np.sin(theta * 3.41))
            * (0.51 + 0.49 * gain)
        )
        color = (97, 244, 207) if xx <= x else (239, 161, 151)
        cv.line(frame, (xx, 473 - y), (xx, 473 + y), color, 5, cv.LINE_AA)
    return frame
