#!/usr/bin/env python3
"""Cat Crime Scene: Wordless Comedy.

A deterministic, stdlib-only procedural illustration.  A very proud,
very innocent orange cat sits beside an overturned flowerpot and a
spilled coffee cup.  The evidence (soil paw prints, a dirty paw and a
leaf stuck to the cat's head) tells the whole joke without a single
letter.  Renders /output/entry.png (1024x1024) when /output exists,
otherwise ./entry.png for local runs.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2  # supersampling factor for clean cartoon edges

# ---------------------------------------------------------------- palette
INK = (58, 38, 32)
WALL_TOP = (250, 231, 196)
WALL_BOT = (243, 210, 164)
FLOOR = (196, 138, 92)
FLOOR_DARK = (168, 112, 70)
BASEBOARD = (255, 248, 232)
RUG = (38, 128, 128)
RUG_IN = (52, 152, 148)
RUG_RING = (240, 198, 110)
CAT = (244, 151, 62)
CAT_LIGHT = (255, 183, 102)
CAT_DARK = (205, 105, 38)
CREAM = (255, 240, 214)
PINK = (244, 130, 140)
NOSE = (232, 96, 110)
TERRA = (196, 96, 58)
TERRA_DARK = (156, 68, 40)
TERRA_LIGHT = (222, 128, 82)
SOIL = (92, 58, 38)
SOIL_DARK = (66, 40, 26)
LEAF = (74, 160, 84)
LEAF_DARK = (46, 120, 62)
COFFEE = (96, 54, 30)
COFFEE_LIGHT = (140, 88, 50)
CUP = (250, 248, 240)
CUP_TEAL = (36, 140, 150)
GOLD = (246, 190, 70)
WHITE = (255, 255, 252)
CHALK = (255, 252, 240)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rot(px, py, cx, cy, deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    dx, dy = px - cx, py - cy
    return (cx + dx * c - dy * s, cy + dx * s + dy * c)


class Canvas:
    """Tiny scanline rasteriser on a supersampled RGB buffer."""

    def __init__(self):
        self.w = W * SS
        self.h = H * SS
        self.buf = bytearray(self.w * self.h * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(self.w - 1, int(round(x1)))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(color) * n

    def poly(self, pts, color):
        """Filled polygon via scanline intersections (logical coords)."""
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= yc < by) or (by <= yc < ay):
                    xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], color)

    def rect(self, x, y, w, h, color):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color)

    def ellipse_pts(self, cx, cy, rx, ry, deg=0, seg=72, a0=0.0, a1=360.0):
        pts = []
        steps = max(8, int(seg * abs(a1 - a0) / 360.0))
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append(rot(cx + rx * math.cos(a), cy + ry * math.sin(a),
                           cx, cy, deg))
        return pts

    def ellipse(self, cx, cy, rx, ry, color, deg=0):
        self.poly(self.ellipse_pts(cx, cy, rx, ry, deg), color)

    def circle(self, cx, cy, r, color):
        # direct scanline spans: far faster than a polygon for stamps
        cx, cy, r = cx * SS, cy * SS, r * SS
        y0 = max(0, int(math.floor(cy - r)))
        y1 = min(self.h - 1, int(math.ceil(cy + r)))
        for y in range(y0, y1 + 1):
            dy = y + 0.5 - cy
            if abs(dy) >= r:
                continue
            dx = math.sqrt(r * r - dy * dy)
            self.span(y, cx - dx, cx + dx, color)

    def line(self, p, q, width, color):
        """Thick segment with round caps."""
        dx, dy = q[0] - p[0], q[1] - p[1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.poly([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny),
                   (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)], color)
        self.circle(p[0], p[1], width / 2, color)
        self.circle(q[0], q[1], width / 2, color)

    def stroke(self, pts, width, color, closed=False):
        """Smooth thick stroke through points (Catmull-Rom sampling)."""
        if len(pts) < 2:
            return
        ext = [pts[0]] + list(pts) + [pts[-1]]
        if closed:
            ext = [pts[-1]] + list(pts) + [pts[0], pts[1]]
        samples = []
        for i in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[i:i + 4]
            steps = max(4, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 2.2))
            for j in range(steps):
                t = j / steps
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                samples.append((x, y))
        samples.append(pts[0] if closed else pts[-1])
        r = width / 2
        for x, y in samples:
            self.circle(x, y, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, deg=0):
        self.stroke(self.ellipse_pts(cx, cy, rx, ry, deg, 96, a0, a1),
                    width, color)

    def shape(self, pts, fill, outline=INK, ow=7):
        self.poly(pts, fill)
        if outline:
            # straight segment outlines: no spline overshoot at corners
            for i in range(len(pts)):
                self.line(pts[i], pts[(i + 1) % len(pts)], ow, outline)

    def blob(self, cx, cy, rx, ry, wobbles, color, outline=None, ow=6):
        raw = []
        for i, wob in enumerate(wobbles):
            a = 2 * math.pi * i / len(wobbles)
            raw.append((cx + rx * wob * math.cos(a),
                        cy + ry * wob * math.sin(a)))
        # smooth the wobble ring with a closed Catmull-Rom pass
        pts = []
        n = len(raw)
        for i in range(n):
            p0, p1 = raw[i - 1], raw[i]
            p2, p3 = raw[(i + 1) % n], raw[(i + 2) % n]
            for j in range(6):
                t = j / 6
                t2, t3 = t * t, t * t * t
                pts.append((
                    0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                    0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)))
        self.shape(pts, color, outline, ow)
        return pts

    def downsample(self):
        """Box-average the supersampled buffer to W x H RGB bytes."""
        out = bytearray(W * H * 3)
        buf, sw = self.buf, self.w
        for y in range(H):
            r0 = (2 * y) * sw * 3
            r1 = (2 * y + 1) * sw * 3
            o = y * W * 3
            for x in range(W):
                i0 = r0 + 6 * x
                i1 = r1 + 6 * x
                out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) // 4
                out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4] + 2) // 4
                out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5] + 2) // 4
                o += 3
        return bytes(out)


# ------------------------------------------------------------------- parts

def paw_print(c, cx, cy, scale, deg, color):
    """One incriminating paw print: big pad, three toes, dark rim."""
    def stamp(s, col):
        px, py = rot(cx, cy + 10 * s, cx, cy, deg)
        c.ellipse(px, py, 15 * s, 12.5 * s, col, deg)
        for dx, dy in [(-23, -10), (0, -19), (23, -10)]:
            tx, ty = rot(cx + dx * s, cy + dy * s, cx, cy, deg)
            c.ellipse(tx, ty, 7.5 * s, 9.5 * s, col, deg)
    stamp(scale * 1.22, SOIL_DARK)
    stamp(scale, color)


def leaf(c, cx, cy, length, width, deg, color=LEAF):
    pts = []
    for i in range(25):
        t = i / 24
        x = cx - length / 2 + length * t
        y = cy - width * math.sin(math.pi * t)
        pts.append(rot(x, y, cx, cy, deg))
    for i in range(24, -1, -1):
        t = i / 24
        x = cx - length / 2 + length * t
        y = cy + width * math.sin(math.pi * t) * 0.72
        pts.append(rot(x, y, cx, cy, deg))
    c.shape(pts, color, LEAF_DARK, 5)
    tip = rot(cx + length / 2, cy, cx, cy, deg)
    base = rot(cx - length / 2, cy, cx, cy, deg)
    c.line(base, tip, 4, LEAF_DARK)


def star(c, cx, cy, r, color=GOLD):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    c.poly(pts, color)


def draw_room(c):
    bands = 48
    for i in range(bands):
        y = 720 * i / bands
        c.rect(0, y, W, 720 / bands + 1, mix(WALL_TOP, WALL_BOT, i / bands))
    # soft sun patch on the wall, pre-blended against the wall tone
    c.poly([(60, 0), (430, 0), (240, 720), (0, 720)], (252, 238, 205))
    c.rect(0, 720, W, H - 720, FLOOR)
    for i, y in enumerate([772, 830, 892, 958]):
        c.line((0, y), (W, y), 5, FLOOR_DARK)
        for x in range(120 + (i % 2) * 180, W, 360):
            c.line((x, y - 52), (x - 14, y), 4, FLOOR_DARK)
    c.rect(0, 696, W, 30, BASEBOARD)
    c.line((0, 696), (W, 696), 5, (222, 198, 168))
    # rug staging the whole scene
    c.ellipse(512, 872, 478, 132, RUG)
    c.arc(512, 872, 478, 132, 0, 360, 8, (24, 96, 100))
    c.ellipse(512, 872, 428, 108, RUG_IN)
    c.arc(512, 872, 428, 108, 0, 360, 6, RUG_RING)
    for x in range(150, 900, 74):
        c.circle(x, 952, 7, RUG_RING)


def draw_crooked_frame(c):
    """A picture knocked crooked: silent witness number one."""
    cx, cy, deg = 772, 196, -9
    corners = [rot(x, y, cx, cy, deg) for x, y in
               [(652, 92), (892, 92), (892, 300), (652, 300)]]
    c.shape(corners, (150, 96, 58), INK, 7)
    inner = [rot(x, y, cx, cy, deg) for x, y in
             [(676, 116), (868, 116), (868, 276), (676, 276)]]
    c.poly(inner, (214, 238, 240))
    # little fish portrait inside, tilted with the frame
    fish = [(716, 206), (772, 168), (828, 196), (852, 164), (850, 228),
            (824, 204), (770, 238)]
    c.shape([rot(x, y, cx, cy, deg) for x, y in fish], CUP_TEAL, INK, 5)
    ex, ey = rot(742, 198, cx, cy, deg)
    c.circle(ex, ey, 7, WHITE)
    c.circle(ex, ey, 3.5, INK)
    for bx, by, br in [(712, 150, 9), (736, 132, 6), (806, 140, 7)]:
        px, py = rot(bx, by, cx, cy, deg)
        c.arc(px, py, br, br, 0, 360, 4, (120, 190, 200))


def draw_mess(c):
    # chalk outline around the scene of the crime
    for a0 in range(0, 360, 24):
        c.arc(758, 838, 258, 122, a0, a0 + 13, 9, CHALK)
    # ---- spilled coffee, foreground: a big glossy puddle
    c.blob(616, 946, 238, 50,
           [1.0, 0.82, 1.08, 0.9, 1.12, 0.86, 1.04, 0.92, 1.1, 0.84,
            1.02, 0.9], COFFEE, SOIL_DARK, 5)
    c.blob(586, 938, 132, 28,
           [1.0, 0.85, 1.1, 0.9, 1.05, 0.88, 1.0, 0.92], COFFEE_LIGHT)
    for x, y, r in [(402, 966, 14), (448, 986, 9), (876, 972, 12),
                    (906, 940, 8), (540, 988, 9)]:
        c.ellipse(x, y, r, r * 0.55, COFFEE)
    c.arc(556, 930, 58, 13, 195, 330, 7, (210, 156, 104))
    # tipped cup, mouth toward the puddle, handle up in the air
    c.ellipse(742, 958, 112, 22, (226, 214, 196))         # saucer
    c.arc(742, 958, 112, 22, 0, 360, 6, INK)
    c.arc(800, 906, 38, 46, -88, 102, 24, INK)            # handle outline
    c.arc(800, 906, 38, 46, -88, 102, 14, CUP)            # handle
    cup = [(658, 842), (792, 874), (772, 962), (646, 930)]
    c.shape(cup, CUP, INK, 8)
    c.poly([(658, 842), (792, 874), (786, 908), (652, 876)], CUP_TEAL)
    c.circle(724, 928, 17, PINK)                          # cup motif
    c.circle(724, 928, 8, GOLD)
    c.ellipse(652, 886, 30, 52, (120, 76, 46), 14)        # coffee inside
    c.arc(652, 886, 30, 52, 0, 360, 8, INK, 14)
    c.ellipse(626, 922, 20, 12, COFFEE, 24)               # last drip
    # ---- overturned flowerpot
    pot = [(612, 652), (806, 606), (806, 788), (612, 742)]
    c.shape(pot, TERRA, INK, 8)
    c.poly([(612, 652), (806, 606), (806, 646), (612, 692)], TERRA_LIGHT)
    c.poly([(612, 712), (806, 742), (806, 788), (612, 742)], TERRA_DARK)
    c.line((700, 632), (700, 762), 7, TERRA_DARK)
    c.ellipse(612, 697, 26, 48, TERRA_DARK)               # pot base
    c.arc(612, 697, 26, 48, 0, 360, 7, INK)
    c.ellipse(810, 697, 52, 96, TERRA_LIGHT)              # rim
    c.arc(810, 697, 52, 96, 0, 360, 8, INK)
    c.ellipse(812, 697, 36, 78, SOIL_DARK)                # soil in mouth
    # soil avalanche spilling out and down
    c.blob(884, 806, 104, 44,
           [1.0, 0.8, 1.1, 0.88, 1.06, 0.84, 1.0, 0.92], SOIL, SOIL_DARK, 5)
    c.blob(856, 782, 62, 30, [1.0, 0.85, 1.08, 0.9, 1.0, 0.88], SOIL_DARK)
    for x, y, r in [(806, 842, 16), (758, 858, 11), (918, 862, 13),
                    (700, 826, 9), (952, 822, 9), (842, 880, 8)]:
        c.circle(x, y, r, SOIL)
        c.circle(x - r * 0.3, y - r * 0.3, r * 0.35, (128, 90, 60))
    # the plant, sprawled dramatically
    c.stroke([(824, 700), (884, 716), (930, 768), (946, 824)], 13, LEAF_DARK)
    leaf(c, 902, 700, 118, 34, -38)
    leaf(c, 946, 762, 108, 30, 18)
    leaf(c, 884, 770, 96, 28, 52, (92, 178, 96))
    leaf(c, 966, 690, 88, 26, -72, (92, 178, 96))
    # one brave flower face-down in the soil
    for k in range(6):
        a = math.radians(60 * k + 12)
        c.ellipse(958 + 30 * math.cos(a), 856 + 24 * math.sin(a),
                  24, 17, PINK, 60 * k)
    c.circle(958, 856, 19, GOLD)
    c.arc(958, 856, 19, 19, 0, 360, 5, INK)
    # scattered leaves
    leaf(c, 668, 796, 72, 20, 24)
    leaf(c, 588, 846, 62, 18, -30, (92, 178, 96))


def draw_cat(c):
    cx = 362
    # haunches and proud upright body
    c.ellipse(238, 742, 104, 150, CAT, -14)
    c.ellipse(486, 742, 104, 150, CAT, 14)
    c.arc(238, 742, 104, 150, 96, 238, 8, INK, -14)
    c.arc(486, 742, 104, 150, -58, 84, 8, INK, 14)
    c.ellipse(cx, 648, 178, 238, CAT)
    c.arc(cx, 648, 178, 238, 118, 422, 8, INK)      # outer silhouette
    c.ellipse(cx, 676, 102, 178, CREAM)             # chest
    for x, y, deg in [(216, 606, -24), (210, 674, -18), (508, 606, 24),
                      (514, 674, 18)]:
        p = rot(x - 26, y, x, y, deg)
        q = rot(x + 26, y, x, y, deg)
        c.line(p, q, 15, CAT_DARK)
    # front legs, perfectly parallel, paws together like a saint
    for lx in (324, 400):
        c.line((lx, 700), (lx, 848), 74, INK)
        c.line((lx, 700), (lx, 848), 60, CAT_LIGHT)
    c.ellipse(322, 872, 52, 30, CREAM)
    c.arc(322, 872, 52, 30, 0, 360, 7, INK)
    c.ellipse(402, 872, 52, 30, CREAM)
    c.arc(402, 872, 52, 30, 0, 360, 7, INK)
    for lx in (322, 402):
        c.line((lx - 17, 856), (lx - 17, 884), 5, INK)
        c.line((lx + 17, 856), (lx + 17, 884), 5, INK)
    # ...except the right paw is covered in soil
    c.blob(416, 862, 34, 20, [1.0, 0.8, 1.1, 0.85, 1.0, 0.9], SOIL)
    for x, y, r in [(392, 842, 7), (428, 836, 6), (446, 856, 5)]:
        c.circle(x, y, r, SOIL)
    # hind paws splayed at the base, pink beans up
    for hx, deg in [(196, -24), (528, 24)]:
        c.ellipse(hx, 884, 66, 34, CAT_LIGHT, deg)
        c.arc(hx, 884, 66, 34, 0, 360, 7, INK, deg)
        for dx in (-30, 0, 30):
            tx, ty = rot(hx + dx, 876, hx, 884, deg)
            c.ellipse(tx, ty, 10, 13, PINK, deg)
    # collar and bell: a respectable citizen
    c.arc(cx, 486, 128, 62, 18, 162, 26, CUP_TEAL)
    c.circle(cx, 548, 26, GOLD)
    c.arc(cx, 548, 26, 26, 0, 360, 6, INK)
    c.line((cx - 18, 556), (cx + 18, 556), 6, INK)
    c.circle(cx - 8, 536, 7, WHITE)
    # ears
    for ex, flip in [(238, -1), (486, 1)]:
        ear = [(ex - 66 * flip, 268), (ex + 6 * flip, 118),
               (ex + 82 * flip, 238)]
        c.shape(ear, CAT, INK, 8)
        inner = [(ex - 34 * flip, 244), (ex + 4 * flip, 158),
                 (ex + 46 * flip, 226)]
        c.poly(inner, PINK)
    # head, chin high
    c.ellipse(cx, 340, 182, 156, CAT)
    c.arc(cx, 340, 182, 156, 0, 360, 8, INK)
    for sx in (cx - 52, cx, cx + 52):               # forehead stripes
        c.line((sx, 196), (sx, 238), 14, CAT_DARK)
    c.ellipse(cx, 408, 104, 66, CREAM)              # muzzle
    c.ellipse(232, 392, 30, 18, (250, 178, 150))    # blush
    c.ellipse(492, 392, 30, 18, (250, 178, 150))
    # wide innocent eyes, staring firmly AWAY from the mess
    for ex in (292, 432):
        c.ellipse(ex, 322, 42, 48, WHITE)
        c.arc(ex, 322, 42, 48, 0, 360, 7, INK)
        c.circle(ex - 22, 306, 17, INK)             # pupils up-left
        c.circle(ex - 28, 298, 6, WHITE)
        c.arc(ex, 268, 44, 26, 205, 335, 9, INK)    # raised brows
    # nose and the tiniest smug mouth
    c.shape([(cx - 20, 382), (cx + 20, 382), (cx, 404)], NOSE, INK, 5)
    c.stroke([(cx, 404), (cx - 4, 420), (cx - 26, 428)], 6, INK)
    c.stroke([(cx, 404), (cx + 6, 420), (cx + 30, 424)], 6, INK)
    c.circle(cx + 58, 386, 6, SOIL)                 # soil on the cheek
    c.circle(cx + 72, 398, 4, SOIL)
    # whiskers, unbothered
    for wy, tilt in [(386, -14), (406, 2), (426, 18)]:
        c.line((cx - 78, wy), (cx - 196, wy + tilt), 5, INK)
        c.line((cx + 78, wy), (cx + 196, wy + tilt), 5, INK)
    # halo of innocence, plus sparkles
    c.arc(cx, 128, 104, 30, 0, 360, 13, GOLD)
    c.arc(cx, 128, 104, 30, 180, 360, 13, (252, 214, 120))
    star(c, 150, 196, 26)
    star(c, 578, 168, 20)
    star(c, 548, 300, 15)
    # the leaf stuck to the head: exhibit A
    leaf(c, 472, 196, 104, 30, -32)
    # tail wrapped neatly across the front, as if butter wouldn't melt
    tail = [(528, 852), (478, 910), (370, 944), (252, 942), (180, 908)]
    c.stroke(tail, 48, INK)
    c.stroke(tail, 37, CAT)
    for x, y, deg in [(466, 906, 68), (366, 940, 90), (268, 938, 96)]:
        p = rot(x, y - 17, x, y, deg)
        q = rot(x, y + 17, x, y, deg)
        c.line(p, q, 13, CAT_DARK)
    c.circle(180, 908, 20, CREAM)
    c.arc(180, 908, 20, 20, 0, 360, 6, INK)


def draw_evidence(c):
    """Paw prints marching from the wreckage straight to the suspect."""
    # toes point the way the culprit walked: from the wreck to the cat
    trail = [(692, 812, 1.3, -104), (612, 786, 1.25, -92),
             (556, 824, 1.2, -112)]
    for x, y, s, deg in trail:
        paw_print(c, x, y, s, deg, (198, 140, 90))
    paw_print(c, 520, 946, 1.05, -96, (222, 176, 124))  # one through coffee
    # one blank yellow evidence tent (no number: wordless means wordless)
    tx, ty = 902, 952
    c.shape([(tx, ty - 46), (tx + 42, ty + 22), (tx - 42, ty + 22)],
            GOLD, INK, 6)
    c.poly([(tx, ty - 46), (tx + 42, ty + 22), (tx + 9, ty + 22)],
           (222, 164, 52))
    c.circle(tx - 7, ty + 2, 8, INK)


def render():
    c = Canvas()
    draw_room(c)
    draw_crooked_frame(c)
    draw_mess(c)
    draw_evidence(c)
    draw_cat(c)
    return c.downsample()


def write_png(path, rgb):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    rgb = render()
    if os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = os.path.join(os.getcwd(), "entry.png")
    size = write_png(out, rgb)
    print(f"wrote {out} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
