#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot and its very first sourdough.

Pure standard library only: hand-rolled raster drawing on a pixel buffer
and a hand-written PNG encoder (zlib + IHDR/IDAT/IEND chunks). No Pillow,
no external assets. Writes a 1024x1024 PNG to /output/entry.png, falling
back to ./entry.png. (Stdlib rewrite: the scoring box has no Pillow.)
"""
import binascii
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor, box-downscaled at the end
CW, CH = W * SS, H * SS    # canvas size in device pixels

INK = (66, 46, 36)
WALL = (253, 240, 220)
TILE = (238, 220, 192)
MINT = (140, 206, 196)
MINT_DARK = (94, 168, 158)
SHELL = (252, 248, 238)
FACE = (38, 66, 70)
CRUST = (206, 138, 62)
CRUST_DARK = (168, 102, 40)
CRUST_LIGHT = (224, 162, 84)
CRUMB = (250, 226, 178)
FLOUR = (255, 255, 252)
FLOUR_LINE = (222, 214, 198)
RED = (214, 96, 84)
YELLOW = (250, 205, 92)
GREEN = (140, 190, 120)
BROWN = (168, 116, 72)
STEEL = (196, 204, 208)
GLOW = (170, 245, 225)
CHEEK = (244, 150, 140)
WHITE = (255, 255, 255)


class Canvas:
    """Tiny RGB rasterizer: scanline fills, stamped thick lines/arcs."""

    def __init__(self, bg):
        self.buf = bytearray(bytes(bg) * (CW * CH))

    # -- primitives (all coordinates in 1024-space, scaled by SS) ----------
    def _span(self, y, x0, x1, color):
        """Fill device-pixel row y from x0 to x1 inclusive."""
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        i = (y * CW + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(color) * n

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self._span(y, int(x0 * SS), int(x1 * SS) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color, outline=None, width=5,
                y_min=None, y_max=None):
        if outline is not None:
            self.ellipse(cx, cy, rx, ry, outline, y_min=y_min, y_max=y_max)
            rx, ry = rx - width, ry - width
            if rx <= 0 or ry <= 0:
                return
        top = int((cy - ry) * SS)
        bot = int((cy + ry) * SS)
        for y in range(top, bot + 1):
            fy = (y + 0.5) / SS
            if y_min is not None and fy < y_min:
                continue
            if y_max is not None and fy > y_max:
                continue
            t = (fy - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, int((cx - dx) * SS), int((cx + dx) * SS), color)

    def circle(self, cx, cy, r, color, outline=None, width=4):
        self.ellipse(cx, cy, r, r, color, outline, width)

    def rrect(self, x0, y0, x1, y1, radius, color, outline=None, width=5):
        if outline is not None:
            self.rrect(x0, y0, x1, y1, radius, outline)
            x0, y0, x1, y1 = x0 + width, y0 + width, x1 - width, y1 - width
            radius = max(0, radius - width)
        r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def polygon(self, points, color, outline=None, width=5):
        ys = [p[1] for p in points]
        for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            fy = (y + 0.5) / SS
            nodes = []
            for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
                if (ay <= fy < by) or (by <= fy < ay):
                    nodes.append(ax + (fy - ay) / (by - ay) * (bx - ax))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, int(nodes[i] * SS), int(nodes[i + 1] * SS), color)
        if outline is not None:
            self.line(points + points[:1], outline, width)

    def line(self, points, color, width=6):
        r = width / 2
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            dist = math.hypot(bx - ax, by - ay)
            steps = max(1, int(dist / max(1.0, r * 0.6)))
            for i in range(steps + 1):
                t = i / steps
                self.circle(ax + (bx - ax) * t, ay + (by - ay) * t, r, color)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, color, width=6):
        steps = max(8, int(abs(end_deg - start_deg) / 3))
        pts = []
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, color, width)

    def rotated_ellipse(self, cx, cy, rx, ry, deg, color, outline=None,
                        width=6):
        """Filled ellipse rotated by deg, with an optional outline ring."""
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        reach = math.hypot(rx, ry) + width
        for y in range(int((cy - reach) * SS), int((cy + reach) * SS) + 1):
            fy = (y + 0.5) / SS
            dy = fy - cy
            # scan x coarsely then fill the inside run for this row
            x_lo = x_hi = None
            x = int((cx - reach) * SS)
            x_end = int((cx + reach) * SS)
            while x <= x_end:
                dx = (x + 0.5) / SS - cx
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                if u * u + v * v <= 1:
                    if x_lo is None:
                        x_lo = x
                    x_hi = x
                x += SS
            if x_lo is None:
                continue
            if outline is None:
                self._span(y, x_lo, x_hi, color)
            else:
                w = int(width * SS)
                self._span(y, x_lo, x_hi, outline)
                if x_hi - x_lo > 2 * w:
                    self._span(y, x_lo + w, x_hi - w, color)

    def puff(self, cx, cy, r, seed=0):
        """A cloud of flour: overlapping white circles."""
        rng = random.Random(seed)
        for _ in range(7):
            a = rng.uniform(0, math.tau)
            dist = rng.uniform(0, r * 0.55)
            rr = r * rng.uniform(0.45, 0.7)
            self.circle(cx + dist * math.cos(a),
                        cy + dist * math.sin(a) * 0.8, rr, FLOUR,
                        FLOUR_LINE, 3)
        self.circle(cx, cy, r * 0.55, FLOUR)

    # -- stroke font ---------------------------------------------------------
    def text(self, cx, cy, s, size, color=INK):
        """Centered text in a tiny hand-defined stroke font."""
        cw = size * 0.62
        total = cw * len(s) + size * 0.14 * (len(s) - 1)
        x = cx - total / 2
        width = max(3.0, size * 0.13)
        for ch in s:
            for stroke in GLYPHS.get(ch, []):
                pts = [(x + px * cw, cy - size / 2 + py * size)
                       for px, py in stroke]
                if len(pts) == 1:
                    self.circle(pts[0][0], pts[0][1], width * 0.7, color)
                else:
                    self.line(pts, color, width)
            x += cw + size * 0.14


def _arc_pts(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


# Glyphs as polylines in a unit box (x right, y down). Only what's needed:
# LOAF ACHIEVED! / FLOUR / OK!
GLYPHS = {
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.66), (0.76, 0.66)]],
    "C": [_arc_pts(0.52, 0.5, 0.46, 0.5, -55, -305)],
    "D": [[(0.05, 0), (0.05, 1)],
          [(0.05, 0), (0.45, 0)] + _arc_pts(0.45, 0.5, 0.5, 0.5, -90, 90)
          + [(0.05, 1)]],
    "E": [[(0.95, 0), (0.05, 0), (0.05, 1), (0.95, 1)],
          [(0.05, 0.5), (0.78, 0.5)]],
    "F": [[(0.95, 0), (0.05, 0), (0.05, 1)], [(0.05, 0.5), (0.78, 0.5)]],
    "H": [[(0.05, 0), (0.05, 1)], [(0.95, 0), (0.95, 1)],
          [(0.05, 0.5), (0.95, 0.5)]],
    "I": [[(0.5, 0), (0.5, 1)], [(0.15, 0), (0.85, 0)],
          [(0.15, 1), (0.85, 1)]],
    "K": [[(0.05, 0), (0.05, 1)], [(0.95, 0), (0.1, 0.52), (0.95, 1)]],
    "L": [[(0.08, 0), (0.08, 1), (0.95, 1)]],
    "O": [_arc_pts(0.5, 0.5, 0.47, 0.5, 0, 360, 24)],
    "R": [[(0.05, 0), (0.05, 1)],
          [(0.05, 0), (0.5, 0)] + _arc_pts(0.5, 0.27, 0.42, 0.27, -90, 90)
          + [(0.05, 0.54)],
          [(0.45, 0.54), (0.95, 1)]],
    "U": [[(0.05, 0), (0.05, 0.62)]
          + _arc_pts(0.5, 0.62, 0.45, 0.38, 180, 0)
          + [(0.95, 0)]],
    "V": [[(0, 0), (0.5, 1), (1, 0)]],
    "!": [[(0.5, 0), (0.5, 0.68)], [(0.5, 0.92)]],
    " ": [],
}


def draw_loaf(c):
    """The lopsided sourdough, tilted, held overhead."""
    cx, cy, tilt = 512, 228, -11
    c.rotated_ellipse(cx, cy, 292, 138, tilt, CRUST, INK, 6)
    # slumped side blob
    c.ellipse(cx + 196, cy + 66, 92, 72, CRUST)
    c.arc(cx + 196, cy + 66, 92, 72, -35, 155, INK, 6)
    # baked, lighter top
    c.rotated_ellipse(cx - 34, cy - 44, 196, 82, tilt, CRUST_LIGHT)
    # scoring slashes bursting open
    for x, y in ((356, 196), (488, 168), (620, 196)):
        c.line([(x - 54, y + 24), (x + 54, y - 24)], CRUMB, 27)
        c.line([(x - 54, y + 24), (x + 54, y - 24)], CRUST_DARK, 4)
    # flour dusting left on the crust
    rng = random.Random(11)
    for _ in range(46):
        x = rng.uniform(cx - 240, cx + 240)
        y = cy + rng.uniform(-95, 95) * (1 - abs(x - cx) / 320)
        c.ellipse(x, y, rng.uniform(5, 14), rng.uniform(3, 8),
                  (255, 252, 244))
    # a hopeful little ear of crust sticking up
    c.polygon([(492, 118), (528, 72), (556, 124)], CRUST_DARK, INK, 5)


def draw():
    c = Canvas(WALL)
    rng = random.Random(7)

    # --- kitchen ------------------------------------------------------------
    for x in range(0, W + 1, 128):                             # wall tiles
        c.line([(x, 0), (x, 800)], TILE, 3)
    for y in range(0, 801, 128):
        c.line([(0, y), (W, y)], TILE, 3)
    for row in range(3):                                       # checkered floor
        for col in range(8):
            if (row + col) % 2 == 0:
                c.rect(col * 128, 800 + row * 76,
                       col * 128 + 128, 876 + row * 76, (226, 196, 160))
    c.line([(0, 800), (W, 800)], INK, 5)
    # window with morning sun (top right)
    c.rrect(796, 56, 972, 252, 14, (196, 228, 240), INK, 5)
    c.circle(902, 118, 34, YELLOW, INK, 4)
    c.line([(884, 56), (884, 252)], INK, 5)
    c.line([(796, 154), (972, 154)], INK, 5)
    # shelf with jars (right)
    c.rrect(788, 430, 986, 452, 8, BROWN, INK, 4)
    for x, col in ((816, RED), (884, YELLOW), (944, GREEN)):
        c.rrect(x - 24, 372, x + 24, 430, 10, col, INK, 4)
        c.rrect(x - 16, 356, x + 16, 376, 6, (120, 84, 52), INK, 3)
    # hanging utensils (left)
    c.line([(52, 300), (196, 300)], INK, 6)
    c.line([(84, 300), (84, 372)], INK, 6)
    c.ellipse(84, 406, 26, 34, STEEL, INK, 5)                  # ladle
    c.line([(150, 300), (150, 380)], INK, 6)
    c.rrect(128, 380, 172, 452, 16, STEEL, INK, 5)             # spatula

    # --- spilled flour bag and bowl -----------------------------------------
    c.puff(168, 884, 74, seed=21)                              # spill pile
    c.polygon([(96, 700), (252, 724), (268, 856), (110, 872)],
              (238, 222, 196), INK, 5)                         # tipped bag
    c.polygon([(96, 700), (252, 724), (240, 772), (104, 752)], RED, INK, 4)
    c.text(182, 816, "FLOUR", 36)
    c.puff(258, 742, 34, seed=22)                              # pouring out
    c.ellipse(850, 826, 108, 86, MINT, INK, 5, y_min=826)      # mixing bowl
    c.ellipse(850, 826, 108, 30, MINT_DARK, INK, 4)
    c.puff(850, 800, 40, seed=23)                              # dough left behind
    c.line([(884, 796), (952, 700)], BROWN, 16)                # spoon handle

    # --- the robot ------------------------------------------------------------
    for x in (446, 546):                                       # legs and feet
        c.rrect(x, 776, x + 34, 856, 12, MINT_DARK, INK, 4)
        c.rrect(x - 22, 848, x + 62, 888, 16, RED, INK, 4)
    # arms raised high, holding the loaf overhead
    c.line([(392, 596), (296, 470), (318, 356)], INK, 50)
    c.line([(632, 596), (728, 470), (706, 356)], INK, 50)
    c.line([(392, 596), (296, 470), (318, 356)], MINT_DARK, 42)
    c.line([(632, 596), (728, 470), (706, 356)], MINT_DARK, 42)
    c.circle(296, 470, 30, MINT, INK, 4)                       # elbow joints
    c.circle(728, 470, 30, MINT, INK, 4)
    # body
    c.rrect(372, 540, 652, 812, 56, SHELL, INK, 5)
    c.rrect(377, 545, 647, 612, 50, MINT)                      # chest band
    c.line([(372, 612), (652, 612)], INK, 4)
    c.rrect(446, 640, 578, 756, 24, FACE, INK, 4)              # belly screen
    c.text(512, 688, "OK!", 44, (140, 240, 200))
    c.arc(512, 706, 34, 24, 15, 165, (140, 240, 200), 7)       # screen smile
    for i, col in enumerate((RED, YELLOW, GREEN)):             # buttons
        c.circle(466 + i * 46, 576, 15, col, INK, 3)
    # head
    c.circle(348, 440, 34, MINT, INK, 4)                       # ear dials
    c.circle(676, 440, 34, MINT, INK, 4)
    c.circle(348, 440, 14, RED, INK, 3)
    c.circle(676, 440, 14, RED, INK, 3)
    c.rrect(356, 312, 668, 560, 72, SHELL, INK, 5)
    c.rrect(388, 344, 636, 528, 56, FACE, INK, 4)              # face screen
    # eyes squeezed shut with joy, looking up at the loaf
    c.arc(460, 426, 36, 30, 180, 360, GLOW, 11)
    c.arc(564, 426, 36, 30, 180, 360, GLOW, 11)
    c.ellipse(433, 471, 29, 19, CHEEK)                         # cheeks
    c.ellipse(591, 471, 29, 19, CHEEK)
    c.ellipse(512, 475, 40, 37, (255, 240, 220), INK, 4, y_min=475)  # grin
    c.line([(512, 312), (512, 252)], INK, 8)                   # antenna
    c.circle(512, 238, 20, RED, INK, 4)
    # flour absolutely everywhere on the robot
    c.puff(420, 330, 40, seed=31)
    c.puff(612, 352, 34, seed=32)
    c.puff(402, 700, 38, seed=34)
    c.puff(630, 740, 42, seed=35)
    c.puff(296, 470, 30, seed=36)
    c.puff(728, 470, 30, seed=37)
    for _ in range(60):                                        # dust speckles
        c.circle(rng.uniform(360, 664), rng.uniform(320, 800),
                 rng.uniform(3, 8), FLOUR)

    # --- the loaf, held aloft -------------------------------------------------
    draw_loaf(c)
    c.puff(512, 128, 26, seed=33)                              # flour on top
    for hx in (318, 706):                                      # claw hands
        c.circle(hx, 348, 34, MINT, INK, 4)
        for dx in (-22, 0, 22):
            c.line([(hx + dx, 330), (hx + dx, 296)], INK, 9)
    c.puff(318, 330, 26, seed=41)
    c.puff(706, 330, 26, seed=42)
    # flour clouds still settling
    for i, (x, y, r) in enumerate([(210, 470, 40), (820, 560, 44),
                                   (180, 640, 34), (856, 680, 36),
                                   (512, 920, 58), (330, 946, 48),
                                   (700, 946, 48)]):
        c.puff(x, y, r, seed=50 + i)
    for i in range(18):                                        # falling dust
        c.puff(rng.uniform(120, 904), rng.uniform(120, 760),
               rng.uniform(10, 20), seed=80 + i)

    # --- the announcement -------------------------------------------------------
    c.polygon([(330, 150), (430, 330), (268, 196)], WHITE)
    c.rrect(36, 36, 368, 196, 42, WHITE, INK, 5)
    c.line([(330, 176), (430, 330)], INK, 5)
    c.line([(268, 192), (430, 330)], INK, 5)
    c.text(202, 90, "LOAF", 58)
    c.text(202, 152, "ACHIEVED!", 46)

    return c.buf


def downscale(buf):
    """Box-average the supersampled buffer down to W x H."""
    if SS == 1:
        return buf
    out = bytearray(W * H * 3)
    n = SS * SS
    half = n // 2
    for y in range(H):
        src_rows = [(y * SS + dy) * CW * 3 for dy in range(SS)]
        dst = y * W * 3
        for x in range(W):
            sx = x * SS * 3
            for ch in range(3):
                total = 0
                for row in src_rows:
                    base = row + sx + ch
                    for dx in range(SS):
                        total += buf[base + dx * 3]
                out[dst + x * 3 + ch] = (total + half) // n
    return out


def png_bytes(rgb):
    """Encode an RGB buffer as PNG with a hand-written chunk writer."""
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)                                   # filter: none
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    data = png_bytes(downscale(draw()))
    saved = []
    for path in ("/output/entry.png", "entry.png"):
        try:
            folder = os.path.dirname(path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(data)
            saved.append(path)
        except OSError:
            pass
    if not saved:
        raise SystemExit("could not write entry.png anywhere")
    print("wrote", ", ".join(saved), f"{W}x{H}", len(data), "bytes")


if __name__ == "__main__":
    main()
