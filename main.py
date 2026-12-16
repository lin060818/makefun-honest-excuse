"""Sofa Fluff Denial: a golden retriever, an exploded cushion, total innocence.

Draws one original 1024x1024 flat-illustration PNG to /output/entry.png
(falls back to ./entry.png where /output is not writable, e.g. locally).
Rendered at 2x and downscaled for smooth edges.
"""

import os
import random

from PIL import Image, ImageDraw, ImageFont

S = 2  # supersample factor
W = H = 1024

WALL = (247, 232, 208)
FLOOR = (201, 139, 94)
FLOOR_LINE = (176, 116, 74)
RUG = (222, 106, 92)
RUG_IN = (233, 140, 120)
SOFA = (46, 125, 123)
SOFA_DARK = (35, 99, 98)
SOFA_LIGHT = (74, 154, 150)
HOLE = (58, 44, 40)
GOLD = (232, 169, 76)
GOLD_DARK = (196, 128, 52)
CREAM = (252, 238, 214)
FLUFF = (255, 252, 246)
FLUFF_SHADE = (238, 228, 210)
INK = (74, 48, 36)
COLLAR = (204, 62, 58)
PINK = (244, 168, 156)


def sc(box):
    return [v * S for v in box]


def font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size * S)
    return ImageFont.load_default()


def fluff(d, cx, cy, r, rng, outline=True):
    """One cloud-like puff of cushion stuffing."""
    for _ in range(7):
        ox = rng.uniform(-0.55, 0.55) * r
        oy = rng.uniform(-0.38, 0.38) * r
        rr = rng.uniform(0.42, 0.72) * r
        d.ellipse(
            sc([cx + ox - rr, cy + oy - rr * 0.8, cx + ox + rr, cy + oy + rr * 0.8]),
            fill=FLUFF,
            outline=FLUFF_SHADE if outline else None,
            width=2 * S,
        )
    d.ellipse(sc([cx - r * 0.5, cy - r * 0.42, cx + r * 0.5, cy + r * 0.42]), fill=FLUFF)


def draw():
    rng = random.Random(48346)
    img = Image.new("RGB", (W * S, H * S), WALL)
    d = ImageDraw.Draw(img)

    # --- room ---
    d.rectangle(sc([0, 690, W, H]), fill=FLOOR)
    for x in range(-200, W + 200, 170):
        d.line(sc([x, 690, x - 90, H]), fill=FLOOR_LINE, width=4 * S)
    d.line(sc([0, 690, W, 690]), fill=FLOOR_LINE, width=5 * S)
    d.ellipse(sc([70, 800, 980, 1010]), fill=RUG)
    d.ellipse(sc([150, 835, 905, 985]), fill=RUG_IN)

    # crooked picture frame, knocked askew by events nobody witnessed
    d.polygon(
        [tuple(v * S for v in p) for p in [(118, 96), (342, 72), (362, 252), (138, 278)]],
        fill=(255, 250, 238),
        outline=INK,
        width=7 * S,
    )
    d.ellipse(sc([196, 128, 292, 224]), fill=(168, 205, 220))
    d.polygon(
        [tuple(v * S for v in p) for p in [(196, 224), (244, 160), (292, 224)]],
        fill=(120, 170, 130),
    )

    # --- sofa (the victim) ---
    d.rounded_rectangle(sc([86, 318, 690, 660]), radius=46 * S, fill=SOFA, outline=INK, width=6 * S)
    d.rounded_rectangle(sc([120, 352, 372, 560]), radius=34 * S, fill=SOFA_LIGHT)
    d.rounded_rectangle(sc([392, 352, 656, 560]), radius=34 * S, fill=SOFA_LIGHT)
    # seat cushions
    d.rounded_rectangle(sc([128, 548, 396, 668]), radius=30 * S, fill=SOFA_DARK, outline=INK, width=5 * S)
    d.rounded_rectangle(sc([404, 548, 672, 668]), radius=30 * S, fill=SOFA_DARK, outline=INK, width=5 * S)
    # arms
    d.rounded_rectangle(sc([60, 452, 168, 716]), radius=42 * S, fill=SOFA, outline=INK, width=6 * S)
    d.rounded_rectangle(sc([612, 452, 716, 716]), radius=42 * S, fill=SOFA, outline=INK, width=6 * S)
    d.rectangle(sc([110, 700, 150, 752]), fill=INK)
    d.rectangle(sc([626, 700, 666, 752]), fill=INK)
    # the crime scene: right cushion torn open
    hole = [(452, 566), (512, 540), (548, 578), (606, 556), (628, 606),
            (578, 624), (596, 656), (520, 650), (486, 668), (462, 622), (428, 606)]
    d.polygon([tuple(v * S for v in p) for p in hole], fill=HOLE)
    for cx, cy, r in [(500, 560, 52), (566, 548, 60), (612, 584, 44), (532, 606, 48)]:
        fluff(d, cx, cy, r, rng)
    # stuffing bursting upward out of the cushion
    for cx, cy, r in [(470, 470, 34), (545, 428, 42), (612, 478, 30), (508, 382, 26)]:
        fluff(d, cx, cy, r, rng)

    # --- golden retriever, sitting proudly, denying everything ---
    cx = 672
    # tail, fluffy, curled round the side
    for tx, ty, tr in [(852, 872, 58), (896, 820, 52), (908, 762, 44)]:
        d.ellipse(sc([tx - tr, ty - tr * 0.75, tx + tr, ty + tr * 0.75]),
                  fill=GOLD_DARK, outline=INK, width=5 * S)
    # haunches
    d.ellipse(sc([cx - 196, 726, cx - 30, 918]), fill=GOLD, outline=INK, width=6 * S)
    d.ellipse(sc([cx + 30, 726, cx + 196, 918]), fill=GOLD, outline=INK, width=6 * S)
    # body
    d.ellipse(sc([cx - 158, 500, cx + 158, 912]), fill=GOLD, outline=INK, width=6 * S)
    d.ellipse(sc([cx - 92, 560, cx + 92, 880]), fill=CREAM)
    # front legs, planted squarely like a good boy
    for lx in (cx - 96, cx + 36):
        d.rounded_rectangle(sc([lx, 690, lx + 60, 902]), radius=28 * S,
                            fill=GOLD, outline=INK, width=5 * S)
        d.ellipse(sc([lx - 12, 876, lx + 74, 930]), fill=CREAM, outline=INK, width=5 * S)
        d.line(sc([lx + 18, 896, lx + 18, 918]), fill=INK, width=4 * S)
        d.line(sc([lx + 42, 896, lx + 42, 918]), fill=INK, width=4 * S)
    # ears behind head
    d.ellipse(sc([cx - 208, 300, cx - 84, 580]), fill=GOLD_DARK, outline=INK, width=6 * S)
    d.ellipse(sc([cx + 84, 300, cx + 208, 580]), fill=GOLD_DARK, outline=INK, width=6 * S)
    # head
    d.ellipse(sc([cx - 168, 252, cx + 168, 566]), fill=GOLD, outline=INK, width=6 * S)
    # snout
    d.ellipse(sc([cx - 98, 414, cx + 98, 548]), fill=CREAM, outline=INK, width=5 * S)
    d.ellipse(sc([cx - 42, 424, cx + 42, 482]), fill=INK)
    d.ellipse(sc([cx - 26, 432, cx - 4, 448]), fill=(255, 255, 255))
    # proud little closed-mouth smile
    d.line(sc([cx, 482, cx, 502]), fill=INK, width=5 * S)
    d.arc(sc([cx - 56, 462, cx, 522]), start=20, end=110, fill=INK, width=6 * S)
    d.arc(sc([cx, 462, cx + 56, 522]), start=70, end=160, fill=INK, width=6 * S)
    # cheeks
    d.ellipse(sc([cx - 152, 436, cx - 96, 478]), fill=PINK)
    d.ellipse(sc([cx + 96, 436, cx + 152, 478]), fill=PINK)
    # eyes: wide, innocent, sliding sideways toward the sofa
    for ex in (cx - 78, cx + 78):
        d.ellipse(sc([ex - 34, 344, ex + 34, 408]), fill=(255, 255, 255),
                  outline=INK, width=5 * S)
        d.ellipse(sc([ex - 30, 362, ex + 2, 398]), fill=INK)  # pupil glances left
        d.ellipse(sc([ex - 24, 366, ex - 12, 380]), fill=(255, 255, 255))
        # raised innocent brows
        d.arc(sc([ex - 40, 300, ex + 40, 352]), start=200, end=340, fill=INK, width=7 * S)
    # collar + tag
    d.rounded_rectangle(sc([cx - 104, 528, cx + 104, 574]), radius=22 * S,
                        fill=COLLAR, outline=INK, width=5 * S)
    d.ellipse(sc([cx - 24, 562, cx + 24, 610]), fill=(245, 197, 66), outline=INK, width=5 * S)
    # evidence: one puff of fluff perched on his head, one on his nose
    fluff(d, cx + 74, 248, 54, rng)
    fluff(d, cx - 128, 300, 26, rng)
    fluff(d, cx + 40, 436, 20, rng)

    # --- fluff absolutely everywhere ---
    floor_fluff = [(150, 800, 40), (262, 862, 52), (392, 812, 38), (486, 896, 56),
                   (330, 938, 44), (150, 930, 48), (560, 806, 34), (884, 918, 46),
                   (946, 842, 36), (452, 756, 30), (238, 752, 32), (700, 956, 40)]
    for fx, fy, fr in floor_fluff:
        fluff(d, fx, fy, fr, rng)
    for fx, fy, fr in [(402, 300, 24), (330, 420, 20), (880, 330, 26),
                       (928, 470, 20), (238, 330, 18), (820, 600, 22)]:
        fluff(d, fx, fy, fr, rng)
    # stray fibres drifting in the air
    for _ in range(46):
        x, y = rng.uniform(60, 970), rng.uniform(180, 880)
        d.ellipse(sc([x, y, x + rng.uniform(5, 13), y + rng.uniform(4, 9)]), fill=FLUFF)

    # --- the denial ---
    d.polygon([tuple(v * S for v in p) for p in [(756, 196), (700, 282), (812, 210)]],
              fill=(255, 255, 255), outline=INK, width=6 * S)
    d.rounded_rectangle(sc([636, 62, 972, 208]), radius=52 * S,
                        fill=(255, 255, 255), outline=INK, width=6 * S)
    text = "Wasn't me."
    f = font(64)
    box = d.textbbox((0, 0), text, font=f)
    d.text(
        (804 * S - (box[2] - box[0]) / 2 - box[0],
         135 * S - (box[3] - box[1]) / 2 - box[1]),
        text, font=f, fill=INK,
    )

    return img.resize((W, H), Image.LANCZOS)


def main():
    img = draw()
    try:
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
        img.save(out, "PNG", optimize=True)
    except OSError:
        out = "entry.png"
        img.save(out, "PNG", optimize=True)
    print(f"wrote {out} ({os.path.getsize(out)} bytes)")


if __name__ == "__main__":
    main()
