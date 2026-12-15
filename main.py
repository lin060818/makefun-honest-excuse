#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded cushion, zero remorse.

Pure standard library only (math/os/random/zlib/struct): a tiny software
rasterizer over a bytearray pixel buffer plus a hand-rolled PNG encoder.
Writes a 1024x1024 PNG to /output/entry.png, falling back to ./entry.png.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2  # supersample factor, box-downsampled at the end for smooth edges

INK = (74, 48, 32)
WALL = (246, 231, 205)
FLOOR = (199, 141, 94)
SOFA = (43, 122, 114)
SOFA_DARK = (32, 95, 89)
SOFA_LIGHT = (74, 156, 146)
GOLD = (232, 169, 76)
GOLD_DARK = (196, 127, 46)
CREAM = (252, 238, 210)
FLUFF = (255, 255, 252)
FLUFF_LINE = (216, 208, 192)
WHITE = (255, 255, 255)

# 5x7 bitmap glyphs, only the letters the caption needs (drawn uppercase).
GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    " ": (".....",) * 7,
}


class Canvas:
    """RGB pixel buffer at SS resolution; all inputs in final-image coords."""

    def __init__(self):
        self.w = W * SS
        self.h = H * SS
        self.buf = bytearray(bytes(WALL) * (self.w * self.h))

    # -- low level ---------------------------------------------------------
    def _span(self, y, x0, x1, color):
        """Fill horizontal span [x0, x1) on row y (supersampled coords)."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        i = (y * self.w + x0) * 3
        self.buf[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def _rect_ss(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.h, y1)):
            self._span(y, x0, x1, color)

    def rect(self, box, color):
        x0, y0, x1, y1 = (round(v * SS) for v in box)
        self._rect_ss(x0, y0, x1, y1, color)

    def _ellipse_fill(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, round(cx - dx), round(cx + dx), color)

    def ellipse(self, box, fill, outline=INK, width=5):
        x0, y0, x1, y1 = (v * SS for v in box)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        if outline:
            self._ellipse_fill(cx, cy, rx, ry, outline)
            w = width * SS
            self._ellipse_fill(cx, cy, rx - w, ry - w, fill)
        else:
            self._ellipse_fill(cx, cy, rx, ry, fill)

    def circle(self, cx, cy, r, fill, outline=INK, width=4):
        self.ellipse((cx - r, cy - r, cx + r, cy + r), fill, outline, width)

    def _rrect_fill(self, x0, y0, x1, y1, r, color):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        for y in range(int(y0), int(y1)):
            yc = y + 0.5
            if yc < y0 + r:
                dy = y0 + r - yc
            elif yc > y1 - r:
                dy = yc - (y1 - r)
            else:
                dy = 0
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
            self._span(y, round(x0 + inset), round(x1 - inset), color)

    def rrect(self, box, radius, fill, outline=INK, width=5):
        x0, y0, x1, y1 = (v * SS for v in box)
        r = radius * SS
        if outline:
            self._rrect_fill(x0, y0, x1, y1, r, outline)
            w = width * SS
            self._rrect_fill(x0 + w, y0 + w, x1 - w, y1 - w,
                             max(0, r - w), fill)
        else:
            self._rrect_fill(x0, y0, x1, y1, r, fill)

    def poly(self, points, fill, outline=INK, width=5):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            yc = y + 0.5
            nodes = []
            for i in range(len(pts)):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % len(pts)]
                if (y_a <= yc < y_b) or (y_b <= yc < y_a):
                    nodes.append(x_a + (yc - y_a) * (x_b - x_a) / (y_b - y_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, round(nodes[i]), round(nodes[i + 1]), fill)
        if outline:
            self.line(points + points[:1], outline, width)

    def line(self, points, color=INK, width=6):
        r = width * SS / 2
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            ax, ay, bx, by = ax * SS, ay * SS, bx * SS, by * SS
            dist = math.hypot(bx - ax, by - ay)
            steps = max(1, int(dist / max(1.0, r * 0.6)))
            for i in range(steps + 1):
                t = i / steps
                self._ellipse_fill(ax + (bx - ax) * t, ay + (by - ay) * t,
                                   r, r, color)

    def arc(self, box, start, end, color=INK, width=6):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        sweep = math.radians(end - start)
        steps = max(2, int(abs(sweep) * max(rx, ry) / 3))
        pts = []
        for i in range(steps + 1):
            a = math.radians(start) + sweep * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, color, width)

    def pieslice(self, box, start, end, fill):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        pts = [(cx, cy)]
        steps = 40
        for i in range(steps + 1):
            a = math.radians(start + (end - start) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.poly(pts, fill, None)

    def fluff(self, cx, cy, r, seed=0):
        """A cotton-wool puff: overlapping white circles."""
        rng = random.Random(seed)
        for _ in range(7):
            a = rng.uniform(0, math.tau)
            dist = rng.uniform(0, r * 0.55)
            rr = r * rng.uniform(0.45, 0.7)
            self.circle(cx + dist * math.cos(a),
                        cy + dist * math.sin(a) * 0.8, rr, FLUFF, FLUFF_LINE, 3)
        self.circle(cx, cy, r * 0.55, FLUFF, None)

    def text(self, cx, cy, s, unit=4, color=INK):
        """Centered bitmap text; unit = final-image pixels per glyph cell."""
        advance = 6 * unit
        x = cx - (len(s) * advance - unit) / 2
        y = cy - 7 * unit / 2
        for ch in s.upper():
            glyph = GLYPHS.get(ch, GLYPHS[" "])
            for row, line in enumerate(glyph):
                for col, cell in enumerate(line):
                    if cell == "#":
                        self.rect((x + col * unit, y + row * unit,
                                   x + (col + 1) * unit, y + (row + 1) * unit),
                                  color)
            x += advance

    # -- output --------------------------------------------------------------
    def downsample(self):
        """Box-average SSxSS blocks down to W x H rows of RGB bytes."""
        rows = []
        buf, w = self.buf, self.w
        for y in range(H):
            row = bytearray(W * 3)
            base = (y * SS) * w * 3
            for x in range(W):
                i = base + x * SS * 3
                j = i + w * 3
                o = x * 3
                for ch in range(3):
                    row[o + ch] = (buf[i + ch] + buf[i + 3 + ch]
                                   + buf[j + ch] + buf[j + 3 + ch] + 2) // 4
            rows.append(bytes(row))
        return rows


def png_bytes(rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)  # filter type 0 per row
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def rotated(cx, cy, angle_deg, points):
    a = math.radians(angle_deg)
    cos_a, sin_a = math.cos(a), math.sin(a)
    return [(cx + x * cos_a - y * sin_a, cy + x * sin_a + y * cos_a)
            for x, y in points]


def draw():
    c = Canvas()
    rng = random.Random(42)

    # --- room ---------------------------------------------------------------
    c.rect((0, 770, W, H), FLOOR)
    for x in range(0, W + 1, 128):  # floorboards
        c.line([(x, 770), (x - 60, H)], (176, 119, 74), 3)
    c.line([(0, 770), (W, 770)], INK, 5)
    # crooked picture frame, knocked askew by the blast
    fx, fy = 852, 137
    frame = [(-110, -85), (110, -85), (110, 85), (-110, 85)]
    c.poly(rotated(fx, fy, 11, frame), (255, 250, 238), INK, 7)
    inner = [(-96, -71), (96, -71), (96, 71), (-96, 71)]
    c.poly(rotated(fx, fy, 11, inner), (255, 250, 238), None)
    sun = rotated(fx, fy, 11, [(0, -35)])[0]
    c.circle(sun[0], sun[1], 34, (250, 205, 92), INK, 4)
    c.poly(rotated(fx, fy, 11, [(-96, 71), (-25, 6), (30, 71)]),
           (120, 180, 110), None)
    c.poly(rotated(fx, fy, 11, [(-15, 71), (50, 16), (96, 71)]),
           (95, 160, 95), None)  # hills inside the crooked frame

    # --- sofa ---------------------------------------------------------------
    c.rrect((128, 348, 896, 700), 46, SOFA)                    # back
    for x in (300, 512, 724):                                  # back seams
        c.line([(x, 372), (x, 640)], SOFA_DARK, 4)
    c.rrect((150, 640, 874, 830), 34, SOFA_DARK)               # seat base
    c.rrect((62, 512, 216, 826), 52, SOFA)                     # arms
    c.rrect((808, 512, 962, 826), 52, SOFA)
    c.ellipse((86, 512, 192, 592), SOFA_LIGHT, INK, 4)
    c.ellipse((832, 512, 938, 592), SOFA_LIGHT, INK, 4)
    for x in (170, 820):                                       # legs
        c.rrect((x, 824, x + 34, 884), 8, (110, 72, 44))

    # burst cushion: two torn halves flopped either side of the dog
    c.poly([(196, 618), (392, 566), (420, 640), (366, 690), (408, 724),
            (300, 762), (196, 724)], SOFA_LIGHT)
    c.poly([(828, 618), (632, 566), (604, 640), (658, 690), (616, 724),
            (724, 762), (828, 724)], SOFA_LIGHT)
    for x, y in ((300, 650), (724, 650)):                      # cushion buttons
        c.circle(x, y, 11, SOFA_DARK, INK, 3)
    # stuffing erupting from both torn seams
    for i, (x, y, r) in enumerate([(398, 640, 44), (626, 640, 44),
                                   (360, 700, 38), (664, 700, 38)]):
        c.fluff(x, y, r, seed=100 + i)

    # --- the dog, sitting proudly in the wreckage ---------------------------
    c.line([(630, 700), (748, 764), (842, 712)], INK, 74)      # tail
    c.line([(630, 700), (748, 764), (842, 712)], GOLD, 62)
    c.fluff(852, 700, 30, seed=7)
    c.ellipse((318, 574, 486, 786), GOLD)                      # haunches
    c.ellipse((538, 574, 706, 786), GOLD)
    c.ellipse((372, 416, 652, 762), GOLD)                      # body
    c.ellipse((450, 492, 574, 716), CREAM, None)               # chest
    for x in (452, 528):                                       # front legs
        c.rrect((x, 606, x + 46, 788), 20, GOLD)
        c.ellipse((x - 8, 766, x + 56, 812), GOLD)             # paws
        for tx in (x + 12, x + 30):
            c.line([(tx, 786), (tx, 804)], INK, 3)
    c.ellipse((330, 214, 448, 492), GOLD_DARK)                 # ears
    c.ellipse((576, 214, 694, 492), GOLD_DARK)
    c.ellipse((368, 168, 656, 478), GOLD)                      # head, held high
    c.ellipse((440, 330, 584, 468), CREAM, None)               # muzzle
    c.rrect((478, 336, 546, 388), 24, (52, 38, 34))            # nose
    c.ellipse((494, 344, 520, 360), (120, 100, 96), None)      # nose shine
    c.line([(512, 388), (512, 414)], INK, 5)
    c.arc((462, 392, 562, 452), 20, 130, INK, 6)               # smug smirk
    # half-lidded eyes, glancing sideways: "never seen that cushion"
    for ex in (426, 532):
        c.ellipse((ex, 272, ex + 66, 330), WHITE, INK, 4)
        c.circle(ex + 20, 300, 13, (52, 38, 34), None)         # pupil, far left
        c.circle(ex + 15, 294, 4, WHITE, None)
        c.pieslice((ex - 2, 258, ex + 68, 330), 180, 360, GOLD)  # heavy lid
        c.line([(ex - 2, 296), (ex + 68, 290)], INK, 6)
        c.arc((ex - 4, 232, ex + 70, 282), 195, 340, INK, 7)   # raised brow
    c.ellipse((396, 356, 448, 392), (244, 170, 140), None)     # cheeks
    c.ellipse((576, 356, 628, 392), (244, 170, 140), None)
    c.arc((420, 400, 604, 540), 25, 155, (206, 62, 56), 26)    # collar
    c.circle(512, 492, 20, (250, 205, 92), INK, 4)             # tag
    c.text(512, 493, "?", unit=3)
    c.fluff(512, 168, 46, seed=3)                              # evidence hat
    c.fluff(392, 300, 26, seed=4)
    c.fluff(560, 352, 18, seed=5)

    # --- fluff everywhere -----------------------------------------------------
    for i in range(26):                                        # airborne puffs
        x, y = rng.uniform(60, 964), rng.uniform(90, 700)
        if 350 < x < 674 and 150 < y < 500:
            continue                                           # keep face clear
        c.fluff(x, y, rng.uniform(13, 30), seed=200 + i)
    for i, (x, y, r) in enumerate([                            # drifts
            (250, 806, 58), (512, 830, 72), (774, 806, 58),
            (150, 900, 64), (400, 928, 70), (650, 916, 66), (880, 900, 60),
            (512, 770, 60), (330, 760, 46), (694, 760, 46)]):
        c.fluff(x, y, r, seed=300 + i)
    c.fluff(140, 560, 34, seed=8)                              # on the arms
    c.fluff(884, 560, 34, seed=9)

    # --- the denial -----------------------------------------------------------
    c.poly([(392, 168), (428, 262), (330, 196)], WHITE, None)  # bubble tail
    c.rrect((36, 40, 472, 196), 44, WHITE)
    c.line([(392, 190), (428, 262)], INK, 5)
    c.line([(330, 192), (428, 262)], INK, 5)
    c.text(254, 92, "It was like that", unit=4)
    c.text(254, 150, "when I got here.", unit=4)

    return c


def main():
    data = png_bytes(draw().downsample())
    saved = []
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as fh:
            fh.write(data)
        saved.append("/output/entry.png")
    except OSError:
        pass
    try:
        with open("entry.png", "wb") as fh:
            fh.write(data)
        saved.append("entry.png")
    except OSError:
        pass
    if not saved:
        raise SystemExit("could not write entry.png anywhere")
    print("wrote", ", ".join(saved), (W, H), len(data), "bytes")


if __name__ == "__main__":
    main()
