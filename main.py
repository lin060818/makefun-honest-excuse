#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot and its very first sourdough.

Pure Pillow drawing, no external assets. Writes a 1024x1024 PNG to
/output/entry.png (and ./entry.png when possible, for local runs).
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

S = 2  # supersample, downscaled at the end for smooth edges
W = H = 1024

INK = (66, 46, 36)
WALL = (253, 240, 220)
TILE = (238, 220, 192)
MINT = (140, 206, 196)
MINT_DARK = (94, 168, 158)
SHELL = (252, 248, 238)
FACE = (38, 66, 70)
CRUST = (206, 138, 62)
CRUST_DARK = (168, 102, 40)
CRUMB = (250, 226, 178)
FLOUR = (255, 255, 252)
FLOUR_LINE = (222, 214, 198)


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

    def puff(self, cx, cy, r, seed=0):
        """A cloud of flour: overlapping white circles."""
        rng = random.Random(seed)
        for _ in range(7):
            a = rng.uniform(0, math.tau)
            dist = rng.uniform(0, r * 0.55)
            rr = r * rng.uniform(0.45, 0.7)
            self.circle(cx + dist * math.cos(a), cy + dist * math.sin(a) * 0.8,
                        rr, FLOUR, FLOUR_LINE, 3)
        self.circle(cx, cy, r * 0.55, FLOUR, None, 1)

    def text(self, xy, s, size, fill=INK, anchor="mm"):
        self.d.text((xy[0] * S, xy[1] * S), s, font=font(size),
                    fill=fill, anchor=anchor)


def make_loaf():
    """The lopsided sourdough, drawn on its own layer so it can tilt."""
    loaf = Image.new("RGBA", (620 * S, 380 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(loaf)

    def bx(b):
        return [v * S for v in b]

    # main body, one side slumped lower than the other
    d.ellipse(bx((40, 70, 580, 350)), fill=CRUST, outline=INK, width=6 * S)
    d.ellipse(bx((420, 200, 598, 358)), fill=CRUST)
    d.arc(bx((420, 200, 598, 358)), -30, 160, fill=INK, width=6 * S)
    d.ellipse(bx((90, 60, 470, 250)), fill=(224, 162, 84))     # baked top
    # scoring slashes bursting open
    for x, y in ((180, 140), (300, 112), (418, 140)):
        d.line([(x - 52) * S, (y + 22) * S, (x + 52) * S, (y - 22) * S],
               fill=CRUMB, width=26 * S)
        d.line([(x - 52) * S, (y + 22) * S, (x + 52) * S, (y - 22) * S],
               fill=CRUST_DARK, width=4 * S)
    # flour dusting left on the crust
    rng = random.Random(11)
    for _ in range(46):
        x, y = rng.uniform(90, 540), rng.uniform(80, 300)
        r = rng.uniform(4, 13) * S
        d.ellipse([x * S - r, y * S - r * 0.6, x * S + r, y * S + r * 0.6],
                  fill=(255, 252, 244, 200))
    # a hopeful little ear of crust sticking up
    d.polygon([(316 * S, 82 * S), (350 * S, 40 * S), (378 * S, 88 * S)],
              fill=CRUST_DARK, outline=INK, width=5 * S)
    return loaf.rotate(13, expand=True, resample=Image.BICUBIC)


def draw():
    c = Canvas()
    rng = random.Random(7)

    # --- kitchen ------------------------------------------------------------
    for x in range(0, W + 1, 128):                             # wall tiles
        c.line([(x, 0), (x, 800)], TILE, 3)
    for y in range(0, 801, 128):
        c.line([(0, y), (W, y)], TILE, 3)
    # checkered floor
    for row in range(3):
        for col in range(8):
            if (row + col) % 2 == 0:
                c.d.rectangle(c.box((col * 128, 800 + row * 76,
                                     col * 128 + 128, 876 + row * 76)),
                              fill=(226, 196, 160))
    c.line([(0, 800), (W, 800)], INK, 5)
    # window with morning sun (top right, clear of the loaf)
    c.rrect((796, 56, 972, 252), 14, (196, 228, 240))
    c.circle(902, 118, 34, (250, 205, 92), INK, 4)
    c.line([(884, 56), (884, 252)], INK, 5)
    c.line([(796, 154), (972, 154)], INK, 5)
    # shelf with jars (right)
    c.rrect((788, 430, 986, 452), 8, (168, 116, 72))
    for x, col in ((816, (214, 96, 84)), (884, (250, 205, 92)),
                   (944, (140, 190, 120))):
        c.rrect((x - 24, 372, x + 24, 430), 10, col)
        c.rrect((x - 16, 356, x + 16, 376), 6, (120, 84, 52))
    # hanging utensils (left)
    c.line([(52, 300), (196, 300)], INK, 6)
    c.line([(84, 300), (84, 372)], INK, 6)
    c.ellipse((58, 372, 110, 440), (196, 204, 208))           # ladle
    c.line([(150, 300), (150, 380)], INK, 6)
    c.rrect((128, 380, 172, 452), 16, (196, 204, 208))        # spatula

    # --- spilled flour bag and bowl -----------------------------------------
    c.puff(168, 884, 74, seed=21)                              # spill pile
    c.poly([(96, 700), (252, 724), (268, 856), (110, 872)],
           (238, 222, 196))                                    # tipped bag
    c.poly([(96, 700), (252, 724), (240, 772), (104, 752)], (214, 96, 84))
    c.text((182, 812), "FLOUR", 34)
    c.puff(258, 742, 34, seed=22)                              # pouring out
    c.d.pieslice(c.box((742, 742, 958, 912)), 0, 180,
                 fill=MINT, outline=INK, width=5 * S)         # mixing bowl
    c.ellipse((742, 796, 958, 856), MINT_DARK)
    c.puff(850, 800, 40, seed=23)                              # dough left behind
    c.line([(884, 796), (952, 700)], (168, 116, 72), 16)       # spoon handle

    # --- the robot ------------------------------------------------------------
    # legs and feet, planted wide with pride
    for x in (446, 546):
        c.rrect((x, 776, x + 34, 856), 12, MINT_DARK)
        c.rrect((x - 22, 848, x + 62, 888), 16, (214, 96, 84))
    # arms raised high, holding the loaf overhead
    c.line([(392, 596), (296, 470), (318, 356)], MINT_DARK, 44)
    c.line([(632, 596), (728, 470), (706, 356)], MINT_DARK, 44)
    c.line([(392, 596), (296, 470), (318, 356)], INK, 4)
    c.line([(632, 596), (728, 470), (706, 356)], INK, 4)
    c.circle(296, 470, 30, MINT)                               # elbow joints
    c.circle(728, 470, 30, MINT)
    # body
    c.rrect((372, 540, 652, 812), 56, SHELL)
    c.rrect((372, 540, 652, 612), 56, MINT)                    # chest band
    c.rrect((446, 640, 578, 756), 24, FACE)                    # belly screen
    c.text((512, 686), "OK!", 44, fill=(140, 240, 200))
    c.arc((478, 700, 546, 748), 15, 165, (140, 240, 200), 7)   # screen smile
    for i, col in enumerate(((214, 96, 84), (250, 205, 92), (140, 190, 120))):
        c.circle(466 + i * 46, 576, 15, col, INK, 3)           # buttons
    # head
    c.circle(348, 440, 34, MINT)                               # ear dials
    c.circle(676, 440, 34, MINT)
    c.circle(348, 440, 14, (214, 96, 84), INK, 3)
    c.circle(676, 440, 14, (214, 96, 84), INK, 3)
    c.rrect((356, 312, 668, 560), 72, SHELL)
    c.rrect((388, 344, 636, 528), 56, FACE)                    # face screen
    # eyes squeezed shut with joy, looking up at the loaf
    c.arc((424, 396, 496, 456), 180, 360, (170, 245, 225), 11)
    c.arc((528, 396, 600, 456), 180, 360, (170, 245, 225), 11)
    c.ellipse((404, 452, 462, 490), (244, 150, 140), None, 1)  # cheeks
    c.ellipse((562, 452, 620, 490), (244, 150, 140), None, 1)
    c.d.pieslice(c.box((472, 438, 552, 512)), 0, 180,
                 fill=(255, 240, 220), outline=INK, width=4 * S)  # open grin
    c.line([(512, 312), (512, 252)], INK, 8)                   # antenna
    c.circle(512, 238, 20, (214, 96, 84))
    # flour absolutely everywhere on the robot
    c.puff(420, 330, 40, seed=31)
    c.puff(612, 352, 34, seed=32)
    c.puff(512, 232, 30, seed=33)                              # on the antenna
    c.puff(402, 700, 38, seed=34)
    c.puff(630, 740, 42, seed=35)
    c.puff(296, 470, 30, seed=36)
    c.puff(728, 470, 30, seed=37)
    for _ in range(60):                                        # dust speckles
        x, y = rng.uniform(360, 664), rng.uniform(320, 800)
        c.circle(x, y, rng.uniform(3, 8), FLOUR, None, 1)

    # --- the loaf, held aloft -------------------------------------------------
    loaf = make_loaf()
    c.img.paste(loaf, (512 * S - loaf.width // 2, 216 * S - loaf.height // 2),
                loaf)
    c.d = ImageDraw.Draw(c.img, "RGBA")
    # claw hands gripping the crust
    for hx in (318, 706):
        c.circle(hx, 348, 34, MINT)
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
    c.poly([(330, 150), (430, 330), (268, 196)], (255, 255, 255), None, 1)
    c.rrect((36, 36, 368, 196), 42, (255, 255, 255))
    c.line([(330, 176), (430, 330)], INK, 5)
    c.line([(268, 192), (430, 330)], INK, 5)
    c.text((202, 88), "LOAF", 56)
    c.text((202, 150), "ACHIEVED!", 50)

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
