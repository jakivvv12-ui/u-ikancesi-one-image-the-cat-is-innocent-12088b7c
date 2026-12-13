#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A grey cat sits primly, paws together, pupils drifting up toward the
goldfish that has landed on its head. Its tipped bowl and the spilled
puddle beside it tell the rest of the story.

Pure-stdlib flat-shape rasterizer: draws at 2x, box-downsamples to
1024x1024, encodes a deterministic PNG. No randomness, no clock.
"""

import math
import os
import struct
import zlib

SS = 2            # supersampling factor
OUT = 1024        # final size
W = H = OUT * SS  # working canvas

buf = bytearray(W * H * 3)


def span(y, x0, x1, rgb):
    """Fill one horizontal run on row y (canvas pixels)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W, x1)
    if x1 <= x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(rgb) * (x1 - x0)


def ellipse(cx, cy, rx, ry, rgb):
    """Filled ellipse; coords in 1024-space."""
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry) + 1
    for y in range(y0, y1):
        t = (y - cy) / ry
        if -1.0 <= t <= 1.0:
            hw = rx * math.sqrt(1.0 - t * t)
            span(y, int(cx - hw), int(cx + hw) + 1, rgb)


def circle(cx, cy, r, rgb):
    ellipse(cx, cy, r, r, rgb)


def polygon(pts, rgb):
    """Filled polygon via scanline; pts in 1024-space."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = int(min(ys)), int(max(ys)) + 1
    n = len(p)
    for y in range(y0, y1):
        xs = []
        for i in range(n):
            x1, y1e = p[i]
            x2, y2e = p[(i + 1) % n]
            if (y1e <= y < y2e) or (y2e <= y < y1e):
                xs.append(x1 + (y - y1e) * (x2 - x1) / (y2e - y1e))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, int(xs[i]), int(xs[i + 1]) + 1, rgb)


def thick_line(x0, y0, x1, y1, w, rgb):
    """Capsule stroke: stamp circles along the segment."""
    d = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(d / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2.0, rgb)


def arc(cx, cy, rx, ry, a0, a1, w, rgb):
    """Elliptical arc stroke, angles in degrees (0 = +x, CCW positive)."""
    steps = max(8, int(abs(a1 - a0) / 3))
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + rx * math.cos(a), cy - ry * math.sin(a), w / 2.0, rgb)


def rot_ellipse_pts(cx, cy, rx, ry, deg, n=48):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2.0 * math.pi * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return pts


def drop(cx, cy, r, rgb):
    """Water droplet: circle with a pointed top."""
    circle(cx, cy + r * 0.35, r * 0.85, rgb)
    polygon([(cx - r * 0.7, cy + r * 0.35), (cx + r * 0.7, cy + r * 0.35),
             (cx, cy - r * 1.15)], rgb)


# ---------------------------------------------------------------- palette
WALL = (244, 231, 205)
SPOT = (251, 242, 220)
FLOOR = (223, 191, 150)
SHADOW = (203, 170, 126)
CAT = (138, 147, 164)
CAT_D = (108, 117, 136)
BELLY = (206, 212, 223)
PINK = (240, 168, 174)
NOSE = (232, 138, 148)
INK = (42, 44, 54)
WHITE = (255, 255, 255)
FISH = (255, 140, 26)
FISH_L = (255, 178, 86)
FISH_D = (238, 108, 10)
GLASS = (198, 222, 230)
GLASS_D = (138, 174, 190)
GLASS_IN = (158, 194, 210)
WATER = (108, 179, 224)
WATER_L = (146, 202, 242)
LEAF = (88, 168, 88)
LEAF_D = (64, 138, 68)


def draw():
    # ---- room
    polygon([(0, 0), (1024, 0), (1024, 1024), (0, 1024)], WALL)
    polygon([(0, 700), (1024, 700), (1024, 1024), (0, 1024)], FLOOR)
    ellipse(450, 520, 345, 400, SPOT)          # soft spotlight
    ellipse(455, 925, 265, 42, SHADOW)         # cat shadow
    ellipse(775, 920, 200, 34, SHADOW)         # bowl shadow

    # ---- spilled water + the bowl's plant (kept clear of the cat)
    ellipse(805, 908, 185, 36, WATER)
    ellipse(660, 922, 80, 20, WATER)
    ellipse(765, 900, 62, 14, WATER_L)
    thick_line(745, 905, 815, 892, 7, LEAF_D)  # plant stem
    ellipse(760, 886, 23, 11, LEAF)
    ellipse(792, 880, 25, 12, LEAF)
    ellipse(820, 888, 21, 10, LEAF)

    # ---- tipped fishbowl, rolled onto its side, mouth toward the cat
    ellipse(822, 775, 128, 104, GLASS_D)       # outline
    ellipse(822, 775, 117, 93, GLASS)          # glass body
    ellipse(728, 768, 34, 86, GLASS_D)         # rim ring
    ellipse(728, 768, 24, 74, GLASS_IN)        # empty opening
    ellipse(728, 768, 12, 52, GLASS_D)
    arc(845, 738, 82, 60, 30, 135, 11, WHITE)  # glass highlight
    circle(712, 862, 9, WATER)
    circle(700, 886, 7, WATER)
    circle(880, 878, 8, WATER)

    # ---- cat body
    ellipse(300, 800, 112, 135, CAT)           # haunches
    ellipse(610, 800, 112, 135, CAT)
    ellipse(455, 655, 205, 255, CAT)           # torso
    ellipse(455, 705, 118, 172, BELLY)         # belly patch

    # tail curled neatly round the front, tip resting by the paws
    arc(455, 825, 248, 108, 188, 352, 44, CAT)
    arc(300, 898, 55, 24, 205, 320, 12, CAT_D)
    arc(395, 920, 55, 20, 205, 320, 12, CAT_D)
    ellipse(412, 905, 40, 30, CAT)             # front paws, neatly together
    ellipse(498, 905, 40, 30, CAT)
    thick_line(412, 888, 412, 902, 5, CAT_D)   # toe lines
    thick_line(498, 888, 498, 902, 5, CAT_D)

    # ---- ears, then head
    polygon([(338, 268), (306, 118), (418, 192)], CAT)
    polygon([(572, 268), (604, 118), (492, 192)], CAT)
    polygon([(344, 238), (328, 152), (392, 196)], PINK)
    polygon([(566, 238), (582, 152), (518, 196)], PINK)
    circle(455, 362, 152, CAT)

    # forehead stripes
    thick_line(420, 238, 420, 268, 11, CAT_D)
    thick_line(455, 232, 455, 264, 11, CAT_D)
    thick_line(490, 238, 490, 268, 11, CAT_D)

    # ---- face: prim, pupils drifting up toward the fish
    ellipse(388, 372, 21, 27, WHITE)
    ellipse(522, 372, 21, 27, WHITE)
    circle(392, 360, 12, INK)
    circle(526, 360, 12, INK)
    circle(396, 355, 4, WHITE)
    circle(530, 355, 4, WHITE)
    arc(388, 352, 26, 20, 25, 155, 7, CAT_D)   # raised brows
    arc(522, 352, 26, 20, 25, 155, 7, CAT_D)
    polygon([(442, 414), (468, 414), (455, 430)], NOSE)
    arc(441, 432, 15, 11, 180, 335, 6, INK)    # tiny cat mouth
    arc(469, 432, 15, 11, 205, 360, 6, INK)
    ellipse(348, 428, 19, 11, (244, 192, 196))  # faint blush
    ellipse(562, 428, 19, 11, (244, 192, 196))
    for s in (-1, 1):                          # whiskers
        bx = 455 + s * 42
        thick_line(bx, 418, bx + s * 105, 402, 5, WHITE)
        thick_line(bx, 432, bx + s * 110, 434, 5, WHITE)
        thick_line(bx, 446, bx + s * 100, 462, 5, WHITE)

    # ---- the goldfish, landed on the cat's head
    ellipse(482, 224, 82, 13, CAT_D)                                    # contact shadow
    polygon([(398, 186), (340, 140), (352, 182), (340, 228), (398, 218)],
            FISH_D)                                                     # forked tail
    polygon(rot_ellipse_pts(482, 182, 104, 50, -10), FISH)             # body
    polygon(rot_ellipse_pts(492, 196, 78, 31, -10), FISH_L)            # belly
    polygon([(458, 140), (498, 118), (512, 148)], FISH_D)              # dorsal
    ellipse(514, 212, 17, 9, FISH_D)                                    # fin
    circle(546, 170, 15, WHITE)                                         # eye
    circle(548, 176, 8, INK)                                            # pupil looks down
    arc(570, 190, 13, 10, 200, 330, 5, FISH_D)                          # grumpy mouth
    drop(432, 256, 10, WATER_L)                                         # drips
    drop(508, 266, 8, WATER_L)


def downsample():
    """2x2 box filter from the working canvas to OUT x OUT RGB rows."""
    rows = []
    for y in range(OUT):
        row = bytearray(OUT * 3)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(OUT):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            o = 3 * x
            row[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            row[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            row[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    raw = b"".join(b"\x00" + r for r in rows)
    comp = zlib.compress(raw, 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes(downsample())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
