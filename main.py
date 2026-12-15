#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded cushion, zero remorse shown.

Pure Pillow drawing, no external assets. Writes a 1024x1024 PNG to
/output/entry.png (and ./entry.png when possible, for local runs).
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

S = 2  # supersample, downscaled at the end for smooth edges
W = H = 1024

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


def font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size * S)
    return ImageFont.load_default(size=size * S)


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), WALL)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def box(self, b):
        return [v * S for v in b]

    def pts(self, points):
        return [(x * S, y * S) for x, y in points]

    def ellipse(self, b, fill, outline=INK, width=5):
        self.d.ellipse(self.box(b), fill=fill, outline=outline, width=width * S)

    def rrect(self, b, radius, fill, outline=INK, width=5):
        self.d.rounded_rectangle(
            self.box(b), radius=radius * S, fill=fill,
            outline=outline, width=width * S,
        )

    def poly(self, points, fill, outline=INK, width=5):
        self.d.polygon(self.pts(points), fill=fill)
        if outline:
            self.d.line(self.pts(points + points[:1]), fill=outline,
                        width=width * S, joint="curve")

    def line(self, points, fill=INK, width=6):
        self.d.line(self.pts(points), fill=fill, width=width * S, joint="curve")

    def arc(self, b, start, end, fill=INK, width=6):
        self.d.arc(self.box(b), start, end, fill=fill, width=width * S)

    def circle(self, cx, cy, r, fill, outline=INK, width=4):
        self.ellipse((cx - r, cy - r, cx + r, cy + r), fill, outline, width)

    def fluff(self, cx, cy, r, seed=0):
        """A cotton-wool puff: overlapping white circles."""
        rng = random.Random(seed)
        for _ in range(7):
            a = rng.uniform(0, math.tau)
            dist = rng.uniform(0, r * 0.55)
            rr = r * rng.uniform(0.45, 0.7)
            self.circle(cx + dist * math.cos(a), cy + dist * math.sin(a) * 0.8,
                        rr, FLUFF, FLUFF_LINE, 3)
        self.circle(cx, cy, r * 0.55, FLUFF, None, 1)

    def text(self, xy, s, size, fill=INK, anchor="mm"):
        self.d.text((xy[0] * S, xy[1] * S), s, font=font(size),
                    fill=fill, anchor=anchor)


def draw():
    c = Canvas()
    rng = random.Random(42)

    # --- room -------------------------------------------------------------
    c.d.rectangle(c.box((0, 770, W, H)), fill=FLOOR)
    for x in range(0, W + 1, 128):  # floorboards
        c.line([(x, 770), (x - 60, H)], (176, 119, 74), 3)
    c.line([(0, 770), (W, 770)], INK, 5)
    # crooked picture frame, knocked askew by the blast
    frame = Image.new("RGBA", (220 * S, 170 * S), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    fd.rounded_rectangle([4 * S, 4 * S, 216 * S, 166 * S], radius=8 * S,
                         fill=(255, 250, 238), outline=INK, width=7 * S)
    fd.ellipse([70 * S, 25 * S, 150 * S, 95 * S], fill=(250, 205, 92),
               outline=INK, width=4 * S)  # sun
    fd.polygon([(15 * S, 160 * S), (85 * S, 95 * S), (140 * S, 160 * S)],
               fill=(120, 180, 110))
    fd.polygon([(95 * S, 160 * S), (160 * S, 105 * S), (205 * S, 160 * S)],
               fill=(95, 160, 95))
    c.img.paste(frame.rotate(11, expand=True, resample=Image.BICUBIC),
                (742 * S, 52 * S),
                frame.rotate(11, expand=True, resample=Image.BICUBIC))
    c.d = ImageDraw.Draw(c.img, "RGBA")

    # --- sofa -------------------------------------------------------------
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

    # --- the dog, sitting proudly in the wreckage -------------------------
    # tail thumping innocently on the right
    c.line([(630, 700), (748, 764), (842, 712)], INK, 74)
    c.line([(630, 700), (748, 764), (842, 712)], GOLD, 62)
    c.fluff(852, 700, 30, seed=7)
    # haunches and body
    c.ellipse((318, 574, 486, 786), GOLD)
    c.ellipse((538, 574, 706, 786), GOLD)
    c.ellipse((372, 416, 652, 762), GOLD)
    c.ellipse((450, 492, 574, 716), CREAM, None, 1)           # chest
    for x in (452, 528):                                       # front legs
        c.rrect((x, 606, x + 46, 788), 20, GOLD)
        c.ellipse((x - 8, 766, x + 56, 812), GOLD)             # paws
        for tx in (x + 12, x + 30):
            c.line([(tx, 786), (tx, 804)], INK, 3)
    # ears behind the head
    c.ellipse((330, 214, 448, 492), GOLD_DARK)
    c.ellipse((576, 214, 694, 492), GOLD_DARK)
    # head, held high
    c.ellipse((368, 168, 656, 478), GOLD)
    c.ellipse((440, 330, 584, 468), CREAM, None, 1)           # muzzle
    c.rrect((478, 336, 546, 388), 24, (52, 38, 34))            # nose
    c.ellipse((494, 344, 520, 360), (120, 100, 96), None, 1)   # nose shine
    c.line([(512, 388), (512, 414)], INK, 5)
    c.arc((462, 392, 562, 452), 20, 130, INK, 6)               # smug smirk
    # half-lidded eyes, glancing sideways: "never seen that cushion"
    for ex in (426, 532):
        c.ellipse((ex, 272, ex + 66, 330), (255, 255, 255), INK, 4)
        c.circle(ex + 20, 300, 13, (52, 38, 34), None, 1)      # pupil, far left
        c.circle(ex + 15, 294, 4, (255, 255, 255), None, 1)
        c.d.pieslice(c.box((ex - 2, 258, ex + 68, 330)), 180, 360,
                     fill=GOLD)                                # heavy lid
        c.line([(ex - 2, 296), (ex + 68, 290)], INK, 6)
        c.arc((ex - 4, 232, ex + 70, 282), 195, 340, INK, 7)   # raised brow
    c.ellipse((396, 356, 448, 392), (244, 170, 140), None, 1)  # cheeks
    c.ellipse((576, 356, 628, 392), (244, 170, 140), None, 1)
    # collar and tag
    c.arc((420, 400, 604, 540), 25, 155, (206, 62, 56), 26)
    c.circle(512, 492, 20, (250, 205, 92), INK, 4)
    c.text((512, 494), "?", 30)
    # evidence worn as a hat
    c.fluff(512, 168, 46, seed=3)
    c.fluff(392, 300, 26, seed=4)
    c.fluff(560, 352, 18, seed=5)

    # --- fluff everywhere ---------------------------------------------------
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

    # --- the denial ---------------------------------------------------------
    c.poly([(392, 168), (428, 262), (330, 196)], (255, 255, 255), None, 1)
    c.rrect((36, 40, 472, 196), 44, (255, 255, 255))
    c.line([(392, 190), (428, 262)], INK, 5)
    c.line([(330, 192), (428, 262)], INK, 5)
    c.text((254, 92), "It was like that", 42)
    c.text((254, 150), "when I got here.", 42)

    return c.img.resize((W, H), Image.LANCZOS)


def main():
    img = draw()
    saved = []
    try:
        os.makedirs("/output", exist_ok=True)
        img.save("/output/entry.png")
        saved.append("/output/entry.png")
    except OSError:
        pass
    try:
        img.save("entry.png")
        saved.append("entry.png")
    except OSError:
        pass
    if not saved:
        raise SystemExit("could not write entry.png anywhere")
    print("wrote", ", ".join(saved), img.size)


if __name__ == "__main__":
    main()
