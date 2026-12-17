#!/usr/bin/env python3
"""The world's most useless alarm clock vs. an impossibly sleepy orange cat.

A single caption-free picture, drawn from scratch with the Python standard
library only (no third-party packages, no fonts, no text anywhere in the
image).  The scene is rendered at twice the final size and box-downsampled
for smooth edges, then encoded as a 1024x1024 PNG at /output/entry.png.
The output is fully deterministic: same code, same bytes, every run.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor while drawing
W = SIZE * SS        # canvas width/height in device pixels

# ---------------------------------------------------------------- palette
INK = (74, 44, 42)          # warm dark brown outlines
WALL_TOP = (168, 216, 214)  # soft mint
WALL_BOT = (222, 240, 228)
FLOOR = (244, 205, 164)
FLOOR_LINE = (226, 178, 132)
RUG = (146, 120, 196)       # violet rug
RUG_RING = (178, 156, 222)
RUG_DOT = (255, 214, 120)
CAT = (247, 149, 54)        # orange
CAT_DARK = (219, 110, 30)   # stripes
CAT_LIGHT = (255, 190, 110)
CREAM = (255, 240, 214)
PINK = (244, 128, 150)
BLUSH = (250, 160, 140)
TEAL = (38, 166, 170)       # alarm clock body
TEAL_DARK = (24, 128, 134)
RED = (232, 72, 72)         # bells / megaphone
RED_DARK = (196, 48, 56)
YELLOW = (255, 201, 60)
FACE = (255, 250, 235)
WHITE = (255, 255, 255)
BUBBLE = (150, 205, 235)
SWEAT = (110, 190, 240)
SHADOW = (210, 180, 150)
WOOD = (176, 118, 74)
GREY = (150, 152, 160)

canvas = bytearray(W * W * 3)


def _row_span(y, x0, x1, color):
    """Fill one device-pixel row between x0 and x1 (inclusive) with color."""
    if y < 0 or y >= W:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    canvas[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def fill_rect(x, y, w, h, color):
    x0, y0 = int(x * SS), int(y * SS)
    x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
    for yy in range(y0, y1 + 1):
        _row_span(yy, x0, x1, color)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    """Filled ellipse, optionally rotated by rot radians."""
    cosr, sinr = math.cos(rot), math.sin(rot)
    reach = math.hypot(rx, ry) + 2
    y_lo = int((cy - reach) * SS)
    y_hi = int((cy + reach) * SS)
    for yy in range(y_lo, y_hi + 1):
        dy = yy / SS - cy
        # Solve ((dx*cos+dy*sin)/rx)^2 + ((-dx*sin+dy*cos)/ry)^2 <= 1 for dx.
        a = (cosr / rx) ** 2 + (sinr / ry) ** 2
        b = 2.0 * dy * sinr * cosr * (1.0 / rx ** 2 - 1.0 / ry ** 2)
        c = (dy * sinr / rx) ** 2 + (dy * cosr / ry) ** 2 - 1.0
        disc = b * b - 4.0 * a * c
        if disc < 0:
            continue
        root = math.sqrt(disc)
        dx0 = (-b - root) / (2.0 * a)
        dx1 = (-b + root) / (2.0 * a)
        _row_span(yy, int((cx + dx0) * SS), int((cx + dx1) * SS), color)


def outlined_ellipse(cx, cy, rx, ry, color, rot=0.0, outline=7.0):
    ellipse(cx, cy, rx + outline, ry + outline, INK, rot)
    ellipse(cx, cy, rx, ry, color, rot)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    """Scanline-filled polygon; points are (x, y) in image coordinates."""
    ys = [p[1] for p in points]
    y_lo, y_hi = int(min(ys) * SS), int(max(ys) * SS)
    n = len(points)
    for yy in range(y_lo, y_hi + 1):
        y = yy / SS
        hits = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            _row_span(yy, int(hits[i] * SS), int(hits[i + 1] * SS), color)


def stamp(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def thick_line(p1, p2, width, color):
    """A capsule: circles stamped along the segment."""
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(1, int(dist / max(2.0, width * 0.22)))
    for i in range(steps + 1):
        t = i / steps
        stamp(p1[0] + (p2[0] - p1[0]) * t,
              p1[1] + (p2[1] - p1[1]) * t, width / 2.0, color)


def thick_path(points, width, color):
    for i in range(len(points) - 1):
        thick_line(points[i], points[i + 1], width, color)


def bezier(p0, p1, p2, p3, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        x = u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0]
        y = u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]
        pts.append((x, y))
    return pts


def arc_points(cx, cy, rx, ry, start_deg, end_deg, steps=48):
    pts = []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts


def outlined_polygon(points, color, outline=7.0):
    thick_path(points + [points[0]], outline * 2.0, INK)
    polygon(points, color)


def droplet(cx, cy, size, color, tilt=0.0):
    """A teardrop: circle with a tapered top, leaned by tilt radians."""
    pts = []
    for i in range(25):
        a = math.pi * i / 12.0
        r = size * (0.55 + 0.45 * math.sin(a / 2.0)) if a < math.pi else size
        x = size * math.sin(a) * 0.72
        y = -size * math.cos(a) * (1.35 if a < math.pi * 0.5 else 0.85)
        pts.append((cx + x * math.cos(tilt) - y * math.sin(tilt),
                    cy + x * math.sin(tilt) + y * math.cos(tilt)))
    polygon(pts, color)


def star(cx, cy, r, color):
    pts = []
    for i in range(8):
        a = math.pi * i / 4.0 - math.pi / 2.0
        rad = r if i % 2 == 0 else r * 0.38
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    polygon(pts, color)


# ------------------------------------------------------------------- scene
def draw_background():
    # Wall: gentle vertical gradient, one device row at a time.
    wall_h = int(768 * SS)
    for yy in range(wall_h):
        t = yy / wall_h
        color = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                      for i in range(3))
        _row_span(yy, 0, W - 1, color)
    fill_rect(0, 768, SIZE, SIZE - 768, FLOOR)
    fill_rect(0, 758, SIZE, 12, FLOOR_LINE)
    for x in range(60, SIZE, 170):            # floor boards
        thick_line((x, 800), (x - 46, 1024), 5, FLOOR_LINE)
    # A round window with a rising sun: it is morning, allegedly.
    outlined_ellipse(858, 168, 118, 118, (255, 244, 205), outline=10)
    circle(820, 138, 44, YELLOW)                       # sun
    ellipse(820, 138, 30, 30, (255, 219, 110))
    ellipse(902, 214, 62, 24, WHITE)                   # clouds
    ellipse(806, 238, 54, 21, WHITE)
    thick_line((858, 56), (858, 280), 9, INK)          # window cross
    thick_line((746, 168), (970, 168), 9, INK)
    thick_path(arc_points(858, 168, 118, 118, 0, 360), 13, INK)
    # Bunting of sleepy stars on the left wall.
    thick_path(bezier((36, 70), (180, 150), (330, 150), (470, 66)), 5, INK)
    for cx, cy, r in ((110, 112, 20), (205, 128, 24), (300, 126, 20), (392, 104, 17)):
        star(cx, cy, r, YELLOW)


def draw_rug():
    ellipse(628, 872, 392, 118, SHADOW)
    outlined_ellipse(628, 856, 384, 116, RUG, outline=8)
    thick_path(arc_points(628, 856, 330, 92, 0, 360), 10, RUG_RING)
    thick_path(arc_points(628, 856, 262, 66, 0, 360), 8, RUG_RING)
    for cx, cy in ((330, 850), (470, 912), (760, 916), (920, 848), (628, 936)):
        circle(cx, cy, 11, RUG_DOT)


def draw_cat():
    # Tail first, curling around the front of the rug like a scarf.
    tail = bezier((880, 760), (980, 860), (820, 952), (560, 940))
    thick_path(tail, 86, INK)
    thick_path(tail, 68, CAT)
    for t in (0.18, 0.42, 0.66):
        i = int(t * (len(tail) - 1))
        x, y = tail[i]
        thick_line((x - 8, y - 30), (x + 10, y + 30), 17, CAT_DARK)
    tip = tail[-1]
    stamp(tip[0], tip[1], 34, CREAM)

    # The great orange mound of a body.
    outlined_ellipse(700, 636, 318, 246, CAT, rot=-0.06, outline=9)
    ellipse(716, 726, 186, 132, CREAM, rot=-0.05)          # belly
    # Short tabby stripes dropping from the curve of the back.
    for cx, cy in ((742, 424), (838, 462), (912, 540)):
        thick_path(bezier((cx, cy), (cx + 16, cy + 38),
                          (cx + 22, cy + 66), (cx + 14, cy + 96)), 21, CAT_DARK)
    # A hind paw flopped out, utterly relaxed.
    outlined_ellipse(872, 820, 104, 52, CAT, rot=0.28, outline=8)
    for dx in (-46, -6, 34):
        thick_line((872 + dx, 792), (880 + dx, 828), 8, INK)
    ellipse(916, 842, 34, 22, PINK, rot=0.28)              # paw pad

    # Head, resting sideways, blissfully asleep.
    hx, hy = 462, 566
    # Ears (one flopped flat under a paw, see below).
    outlined_polygon([(hx - 128, hy - 96), (hx - 168, hy - 224), (hx - 30, hy - 168)], CAT, 8)
    polygon([(hx - 116, hy - 118), (hx - 140, hy - 196), (hx - 58, hy - 156)], PINK)
    outlined_polygon([(hx + 44, hy - 164), (hx + 150, hy - 226), (hx + 140, hy - 84)], CAT, 8)
    polygon([(hx + 66, hy - 150), (hx + 128, hy - 198), (hx + 122, hy - 108)], PINK)
    outlined_ellipse(hx, hy, 196, 176, CAT, outline=9)
    ellipse(hx, hy + 66, 128, 92, CREAM)                   # muzzle patch
    # Forehead stripes.
    for dx in (-62, 0, 62):
        thick_path(bezier((hx + dx - 8, hy - 168), (hx + dx, hy - 128),
                          (hx + dx + 4, hy - 104), (hx + dx + 2, hy - 82)), 17, CAT_DARK)
    # Closed, contented eyes: two happy arcs.
    thick_path(arc_points(hx - 84, hy - 6, 44, 30, 15, 165), 13, INK)
    thick_path(arc_points(hx + 84, hy - 6, 44, 30, 15, 165), 13, INK)
    # Tiny nose and a smug little smile.
    outlined_polygon([(hx - 24, hy + 34), (hx + 24, hy + 34), (hx, hy + 62)], PINK, 5)
    thick_path(bezier((hx, hy + 62), (hx - 6, hy + 86), (hx - 44, hy + 92), (hx - 62, hy + 72)), 10, INK)
    thick_path(bezier((hx, hy + 62), (hx + 6, hy + 86), (hx + 44, hy + 92), (hx + 62, hy + 72)), 10, INK)
    ellipse(hx + 34, hy + 96, 20, 13, PINK, rot=0.4)       # tongue tip
    # Blush and whiskers.
    ellipse(hx - 132, hy + 52, 34, 19, BLUSH, rot=-0.2)
    ellipse(hx + 132, hy + 52, 34, 19, BLUSH, rot=0.2)
    for side in (-1, 1):
        for dy, bend in ((-6, -16), (22, 2), (50, 22)):
            thick_path(bezier((hx + side * 96, hy + 44 + dy),
                              (hx + side * 168, hy + 38 + dy + bend),
                              (hx + side * 216, hy + 40 + dy + bend),
                              (hx + side * 252, hy + 34 + dy + bend * 1.4)), 7, INK)
    # A sleep mask pushed up onto the forehead: this cat is not getting up.
    thick_path(bezier((hx - 178, hy - 96), (hx - 90, hy - 150), (hx + 90, hy - 150), (hx + 178, hy - 96)), 34, INK)
    thick_path(bezier((hx - 178, hy - 96), (hx - 90, hy - 150), (hx + 90, hy - 150), (hx + 178, hy - 96)), 22, RUG)
    outlined_ellipse(hx - 62, hy - 132, 58, 34, RUG, rot=0.18, outline=7)
    outlined_ellipse(hx + 62, hy - 132, 58, 34, RUG, rot=-0.18, outline=7)
    star(hx - 62, hy - 132, 15, YELLOW)
    star(hx + 62, hy - 132, 15, YELLOW)
    # Front paws tucked under the chin.
    outlined_ellipse(hx - 96, hy + 196, 92, 42, CAT, rot=0.1, outline=8)
    outlined_ellipse(hx + 74, hy + 202, 92, 42, CAT_LIGHT, rot=-0.06, outline=8)
    for cx in (hx - 96, hx + 74):
        for dx in (-34, 4, 40):
            thick_line((cx + dx, hy + 176), (cx + dx + 4, hy + 208), 8, INK)

    # Sleep bubbles drifting up from the nose, growing as they rise.
    for cx, cy, r in ((hx - 36, hy - 30, 13), (hx - 78, hy - 104, 20),
                      (hx - 66, hy - 196, 29), (hx - 118, hy - 292, 40)):
        thick_path(arc_points(cx, cy, r, r, 0, 360), 8, BUBBLE)
        circle(cx - r * 0.34, cy - r * 0.36, max(4.0, r * 0.2), WHITE)


def draw_clock():
    cx, cy, r = 196, 664, 112
    # Shadow and scrambling legs (on tiptoe, leaning into the effort).
    ellipse(cx + 8, 918, 128, 26, SHADOW)
    thick_path(bezier((cx - 52, cy + 92), (cx - 86, 848), (cx - 92, 886), (cx - 108, 902)), 30, INK)
    thick_path(bezier((cx - 52, cy + 92), (cx - 86, 848), (cx - 92, 886), (cx - 108, 902)), 18, TEAL_DARK)
    thick_path(bezier((cx + 56, cy + 92), (cx + 96, 838), (cx + 128, 862), (cx + 146, 846)), 30, INK)
    thick_path(bezier((cx + 56, cy + 92), (cx + 96, 838), (cx + 128, 862), (cx + 146, 846)), 18, TEAL_DARK)
    outlined_ellipse(cx - 118, 908, 48, 22, RED, rot=0.08, outline=7)    # shoes
    outlined_ellipse(cx + 162, 842, 46, 21, RED, rot=-0.5, outline=7)

    # Left arm windmilling a little hand bell overhead.
    thick_path(bezier((cx - 96, cy - 6), (cx - 168, cy - 60), (cx - 176, cy - 140), (cx - 150, cy - 196)), 34, INK)
    thick_path(bezier((cx - 96, cy - 6), (cx - 168, cy - 60), (cx - 176, cy - 140), (cx - 150, cy - 196)), 21, TEAL)
    stamp(cx - 148, cy - 200, 24, YELLOW)                                # glove hand
    thick_line((cx - 148, cy - 204), (cx - 118, cy - 244), 13, WOOD)     # bell handle
    dome = arc_points(cx - 104, cy - 238, 52, 58, 180, 360)              # bell dome
    outlined_polygon(dome + [(cx - 44, cy - 232), (cx - 164, cy - 232)], YELLOW, 7)
    ellipse(cx - 122, cy - 272, 17, 24, (255, 226, 140), rot=-0.4)       # shine
    stamp(cx - 104, cy - 224, 13, RED_DARK)                              # clapper
    for rr in (74, 108):                                                 # ringing arcs
        thick_path(arc_points(cx - 104, cy - 258, rr, rr, 200, 325), 10, RED)

    # Twin alarm bells on top, hammer flailing between them.
    thick_line((cx - 66, cy - 92), (cx - 104, cy - 148), 17, INK)
    thick_line((cx + 66, cy - 92), (cx + 104, cy - 148), 17, INK)
    outlined_ellipse(cx - 118, cy - 158, 56, 40, RED, rot=-0.55, outline=8)
    outlined_ellipse(cx + 118, cy - 158, 56, 40, RED, rot=0.55, outline=8)
    ellipse(cx - 132, cy - 172, 20, 11, (255, 150, 150), rot=-0.55)
    ellipse(cx + 104, cy - 172, 20, 11, (255, 150, 150), rot=0.55)
    thick_line((cx, cy - 104), (cx + 34, cy - 176), 13, INK)             # hammer
    stamp(cx + 40, cy - 182, 19, GREY)
    for sx, sy in ((cx - 186, cy - 196), (cx + 188, cy - 200), (cx, cy - 226)):
        star(sx, sy, 17, YELLOW)                                         # clang sparks

    # Body and face.
    outlined_ellipse(cx, cy, r, r, TEAL, outline=9)
    outlined_ellipse(cx, cy, r - 24, r - 24, FACE, outline=6)
    for i in range(12):                                                  # tick dots, no numerals
        a = math.pi * i / 6.0
        big = i % 3 == 0
        circle(cx + (r - 42) * math.sin(a), cy - (r - 42) * math.cos(a),
               7 if big else 4.5, TEAL_DARK)
    # Clock hands pointing at a very reasonable hour, ignored completely.
    thick_line((cx, cy - 34), (cx, cy - 58), 11, INK)
    thick_line((cx, cy - 34), (cx + 30, cy - 20), 11, INK)
    stamp(cx, cy - 34, 9, RED)
    # Strained face: squeezed-shut eyes, shouting mouth, raised brows.
    thick_path([(cx - 58, cy + 2), (cx - 34, cy + 16), (cx - 58, cy + 30)], 11, INK)
    thick_path([(cx + 58, cy + 2), (cx + 34, cy + 16), (cx + 58, cy + 30)], 11, INK)
    thick_path(bezier((cx - 62, cy - 14), (cx - 44, cy - 26), (cx - 26, cy - 24), (cx - 16, cy - 12)), 9, INK)
    thick_path(bezier((cx + 62, cy - 14), (cx + 44, cy - 26), (cx + 26, cy - 24), (cx + 16, cy - 12)), 9, INK)
    outlined_ellipse(cx + 6, cy + 58, 27, 34, RED_DARK, outline=6)       # open mouth
    ellipse(cx + 6, cy + 76, 17, 12, PINK)                               # tongue
    ellipse(cx - 66, cy + 52, 17, 11, BLUSH)
    ellipse(cx + 72, cy + 52, 17, 11, BLUSH)
    # Sweat flying off in every direction.
    droplet(cx - 132, cy - 66, 17, SWEAT, tilt=-0.7)
    droplet(cx + 138, cy - 84, 15, SWEAT, tilt=0.8)
    droplet(cx - 150, cy + 30, 14, SWEAT, tilt=-1.1)
    droplet(cx + 146, cy + 44, 13, SWEAT, tilt=1.0)

    # Right arm hoisting a megaphone far bigger than itself, aimed at the cat.
    thick_path(bezier((cx + 92, cy + 22), (cx + 140, cy + 58), (cx + 158, cy + 96), (cx + 150, cy + 128)), 34, INK)
    thick_path(bezier((cx + 92, cy + 22), (cx + 140, cy + 58), (cx + 158, cy + 96), (cx + 150, cy + 128)), 21, TEAL)
    mx, my = cx + 128, cy + 96                                           # megaphone throat
    cone = [(mx, my - 26), (mx + 168, my - 118), (mx + 186, my + 66), (mx + 14, my + 44)]
    outlined_polygon(cone, RED, 8)
    band = [(mx + 96, my - 72), (mx + 128, my - 90), (mx + 140, my + 52), (mx + 108, my + 40)]
    polygon(band, YELLOW)
    outlined_ellipse(mx + 178, my - 26, 30, 94, RED_DARK, rot=0.1, outline=8)
    ellipse(mx + 178, my - 26, 17, 74, (140, 30, 40), rot=0.1)
    stamp(cx + 150, cy + 130, 23, YELLOW)                                # gripping glove
    thick_path(bezier((mx + 6, my + 40), (mx + 30, my + 92), (mx + 84, my + 96), (mx + 96, my + 58)), 12, INK)
    # Sound waves rolling out of the megaphone toward the cat's covered ear.
    for rr, wd in ((52, 13), (96, 13), (142, 12)):
        thick_path(arc_points(mx + 196, my - 26, rr, rr * 1.12, -52, 52), wd, RED)
    # ...and bouncing harmlessly off a wall of sleep bubbles.
    for bx, by, br in ((mx + 330, my - 150, 26), (mx + 366, my - 60, 20), (mx + 322, my + 26, 16)):
        thick_path(arc_points(bx, by, br, br, 0, 360), 8, BUBBLE)
        circle(bx - br * 0.34, by - br * 0.36, max(4.0, br * 0.2), WHITE)


def draw_props():
    # Evidence of previous attempts, abandoned on the floor.
    # A dented cymbal, face down.
    outlined_ellipse(120, 972, 74, 24, YELLOW, outline=7)
    ellipse(120, 962, 30, 13, (230, 170, 40))
    thick_line((88, 950), (112, 966), 6, INK)
    # An empty coffee cup, drained in desperation.
    outlined_polygon([(884, 946), (952, 946), (942, 1002), (894, 1002)], WHITE, 7)
    thick_path(arc_points(962, 972, 22, 20, -80, 80), 10, INK)
    ellipse(918, 948, 33, 8, WOOD)
    droplet(918, 922, 10, SWEAT, tilt=0.2)


def render():
    draw_background()
    draw_rug()
    draw_cat()
    draw_props()
    draw_clock()


# ------------------------------------------------------------------ output
def downsample():
    """Box-downsample the supersampled canvas to SIZE x SIZE RGB rows."""
    rows = []
    stride = W * 3
    for y in range(SIZE):
        top = (2 * y) * stride
        bot = top + stride
        row = bytearray(SIZE * 3)
        for x in range(SIZE):
            i = top + 6 * x
            j = bot + 6 * x
            o = 3 * x
            row[o] = (canvas[i] + canvas[i + 3] + canvas[j] + canvas[j + 3] + 2) >> 2
            row[o + 1] = (canvas[i + 1] + canvas[i + 4] + canvas[j + 1] + canvas[j + 4] + 2) >> 2
            row[o + 2] = (canvas[i + 2] + canvas[i + 5] + canvas[j + 2] + canvas[j + 5] + 2) >> 2
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def main():
    render()
    data = png_bytes(downsample())
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as fh:
            fh.write(data)
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = os.path.join("output", "entry.png")
        with open(path, "wb") as fh:
            fh.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), SIZE, SIZE))


if __name__ == "__main__":
    main()
