"""Rebuild the two original HappyWan cursor meshes, the pivot rig and transparent views.

Run from Blender 5.x with --background --factory-startup --python-exit-code 1
--python build_cursor.py -- /new/output/directory [--no-render]. The destination
is independent of the installed package. No external files, fonts or add-ons.
"""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Each cell is a tile in the original 14 mm / 14.4 mm grid.
FINGER = {
    **{r: [(0, 1)] for r in range(1, 5)},
    5: [(0, 1), (3, 4), (6, 7)],
    **{r: [(0, 1), (3, 4), (6, 7), (9, 10)] for r in range(6, 9)},
    9: [(-4, -3), (0, 10)],
    10: [(-4, -2), (0, 10)],
    11: [(-3, -1), (0, 10)],
    12: [(-2, 10)],
    13: [(-2, 10)],
    14: [(-1, 10)],
    15: [(0, 9)],
    16: [(1, 9)],
    17: [(1, 8)],
}
SHAFT = ["#" * n for n in range(1, 12)] + [
    "######",
    "###.###",
    "##..###",
    "#....###",
    ".....###",
    "......###",
    "......###",
    ".......#",
]
HAND = {(x, y) for y, pairs in FINGER.items() for a, b in pairs for x in range(a, b + 1)}
ARROW = {(x, y + 1) for y, row in enumerate(SHAFT) for x, char in enumerate(row) if char == "#"}
SIDES = [(0, 1), (1, 0), (0, -1), (-1, 0)]
STEPS = 16
EDGE = 416
PIVOT = (160, 52)


def perimeter(cells):
    return {(x + u, y + v) for x, y in cells for u, v in SIDES} - cells


def material(name, rgb, metal, rough, emission=0, coat=0):
    mat = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    p = mat.node_tree.nodes.get("Principled BSDF")
    color = tuple((v / 255.0) ** 2.2 for v in bytes.fromhex(rgb)) + (1.0,)
    p.inputs["Base Color"].default_value = color
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Emission Color"].default_value = color
    p.inputs["Emission Strength"].default_value = emission
    return mat


def add(name, data, parent=None):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    if data is None:
        o.empty_display_size = 0.025
    return o


def cells(name, tiles, origin, pitch, z0, z1, mat, parent, bevel, inset=0):
    # Weld shared cell faces. Only white ceramic caps have a recessed grout line.
    vertices, faces = {}, []

    def index(x, y, z):
        xyz = (round(((x - origin) * pitch) / 1000.0, 7), round(-y * pitch / 1000.0, 7), z / 1000.0)
        return vertices.setdefault(xyz, len(vertices))

    d = inset / pitch
    for x, y in sorted(tiles):
        box = [(x + d, y + 1 - d), (x + 1 - d, y + 1 - d), (x + 1 - d, y + d), (x + d, y + d)]
        lo, hi = ([index(i, j, z) for i, j in box] for z in [z0, z1])
        faces.extend([lo[::-1], hi])
        for k, (dx, dy) in enumerate(SIDES):
            if inset or (x + dx, y + dy) not in tiles:
                n = (k + 1) % 4
                faces.append([lo[k], lo[n], hi[n], hi[k]])
    data = bpy.data.meshes.new(name)
    data.from_pydata(list(vertices), [], faces)
    data.update()
    data.materials.append(mat)
    obj = add(name, data, parent)
    modifier = obj.modifiers.new("Rounded rim", "BEVEL")
    modifier.width, modifier.segments = bevel / 1000, 3
    modifier.limit_method, modifier.harden_normals = "ANGLE", True
    obj.modifiers.new("Polished faces", "WEIGHTED_NORMAL")
    return obj


def build():
    root = add("HOTSPOT • animate me", None)
    finger, arrow = (add(n, None, root) for n in ["Hand • 14 mm", "Arrow • 14.4 mm"])
    black = material("ABS • carbon", "202338", 0.16, 0.43)
    ink = material("Graphite edge", "34364a", 0.21, 0.315)
    tile = material("Porcelain", "f4f2f7", 0.035, 0.256, 0.065, 0.19)
    enamel = material("White enamel", "faf9f8", 0.05, 0.28, 0.041)
    outline = perimeter(HAND) | {(2, 4), (5, 4), (8, 5), (8, 6), (-2, 9)}
    cells("Hand • shell", HAND | outline, 1, 14, -25, -8, black, finger, 0.39)
    cells("Hand • rim", outline, 1, 14, -8.01, 0, ink, finger, 0.39)
    cells("Hand • porcelain keys", HAND, 1, 14, -8.31, -4.63, tile, finger, 0.264, 0.48)
    full = (
        ARROW
        | perimeter(ARROW)
        | {(0, 0), (1, 1), (10, 12), (9, 12), (8, 12), (7, 12), (3, 13), (8, 19)}
    )
    cells("Arrow • shell", full, -0.03, 14.4, -24, -6, black, arrow, 0.79)
    cells("Arrow • rim", full - ARROW, -0.03, 14.4, -6, 0.68, ink, arrow, 0.79)
    cells("Arrow • enamel", ARROW, -0.03, 14.4, -6.08, -1.83, enamel, arrow, 0.79)
    # The same pin holds both models. The hidden side collapses in local space.
    for j in range(STEPS + 1):
        f = j / STEPS
        side = abs(f * 2.0 - 1.0)
        tilt = 1 - side
        for obj, visible, rx, ry in [
            (finger, f > 0.5, -16, 87 * tilt - 8 * side),
            (arrow, f <= 0.5, -12, -87 * tilt - 8 * side),
        ]:
            # Switch at the edge, not while two full faces are visible.
            size = 1.0 if visible else 0.00001
            obj.location = (0, 0, (0.012 - 0.009 * tilt) if visible else -0.02)
            obj.rotation_euler = tuple(map(math.radians, (rx * side, ry, 0)))
            obj.scale = (size, size, size * (1 - 0.34 * tilt))
            for path in ("location", "rotation_euler", "scale"):
                obj.keyframe_insert(data_path=path, frame=j + 1)
    return root


def studio(s):
    s.world = bpy.data.worlds.new("Paper studio")
    if bpy.app.version < (5, 0, 0):
        s.world.use_nodes = True
    bg = s.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.72, 0.77, 0.91, 1.0)
    bg.inputs[1].default_value = 0.48
    camera = add("Orthographic • fixed pivot", bpy.data.cameras.new("Lens"))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = EDGE / 1000.0
    camera.location = ((EDGE / 2 - PIVOT[0]) / 1000.0, (PIVOT[1] - EDGE / 2) / 1000.0, 1.54)
    s.camera = camera
    for name, pos, power, width, color in [
        ("Softbox", (0.63, 0.48, 1.32), 69.0, 0.94, (1.0, 0.967, 0.936)),
        ("Rim", (-0.68, 0.08, 0.65), 30.0, 0.5, (0.75, 0.8, 1.0)),
        ("Bounce", (0.15, -0.8, 0.29), 14.0, 0.47, (0.87, 0.92, 1.0)),
    ]:
        lamp = add(name, bpy.data.lights.new(name, "AREA"))
        lamp.data.energy, lamp.data.size, lamp.data.color = power, width, color
        lamp.location = pos
        lamp.rotation_euler = (
            (Vector(pos) - Vector((0.03, -0.12, 0))).to_track_quat("Z", "Y").to_euler()
        )
    s.view_settings.view_transform = "Khronos PBR Neutral"
    s.view_settings.exposure = -1.06
    r = s.render
    r.engine, r.film_transparent = "CYCLES", True
    r.resolution_percentage, r.fps = 100, 60
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.use_persistent_data = True
    s.cycles.samples = 24
    s.cycles.device = "CPU"
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.cycles.adaptive_threshold = 0.055
    s.frame_start, s.frame_end = 1, STEPS + 1
    s.timeline_markers.new("ARROW", frame=1)
    s.timeline_markers.new("FLIP", frame=1 + STEPS // 2)
    s.timeline_markers.new("POINT", frame=STEPS + 1)
    r.resolution_x = r.resolution_y = 832
    r.filepath = "//sprites/####"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--frames", help="Comma-separated atlas indices (0 through 16)")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    dest = args.destination.expanduser().resolve()
    dest.mkdir(exist_ok=True, parents=True)
    frames = list(range(STEPS + 1)) if not args.frames else [int(v) for v in args.frames.split(",")]
    if min(frames) < 0 or max(frames) > STEPS:
        parser.error("Frame indices must be between 0 and 16")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    root = build()
    studio(scene)
    scene.frame_set(STEPS + 1)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    scene["hotspot_px_at_416"] = list(PIVOT)
    scene["usage"] = "Frame 1 = arrow, 9 = pivot, 17 = finger. Move HOTSPOT to place the tip."
    bpy.context.preferences.filepaths.save_version = 0
    target = dest / "pixel-cursor.blend"
    if not target.exists():
        bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    if args.no_render:
        return
    for i in frames:
        file = dest / ("arrow.png" if i == 0 else "point.png" if i == STEPS else f"turn-{i:02}.png")
        if file.exists():
            continue
        scene.frame_set(i + 1)
        scene.render.resolution_x = scene.render.resolution_y = 832 if i in (0, STEPS) else 416
        scene.render.filepath = str(file)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
