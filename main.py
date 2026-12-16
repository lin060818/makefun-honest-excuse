"""Kitchen-perfumery reed diffuser, Bleu-inspired."""
import os

ENTRY = """Bleu-Inspired Kitchen Reed Diffuser (original, not the proprietary formula)

100 ml diffuser echoing citrus, ginger, woods, incense.

Mix: 70 ml dipropylene glycol, 10 ml sweet orange oil, 6 ml lemon, 4 ml grapefruit, 3 ml ginger, 3 ml cedarwood, 2 ml sandalwood, 1 ml frankincense, 1 ml vetiver.

1. Pour base into a jug. Add oils in order, swirling after each: citrus bright, ginger warm, woods/frankincense last for depth.
2. Cover, rest 48 hours somewhere cool and dark; sharp at first, then rounder.
3. Funnel into a glass bottle, add 6 rattan reeds, flip after 1 hour, then weekly.
Spray version: swap base for perfumer's alcohol, mist away from faces/food.

Safety: keep from flames, children, pets; don't ingest; wipe spills (oils mark wood); label date, use within 3 months."""

os.makedirs("/output", exist_ok=True)
with open("/output/entry.txt", "w", encoding="utf-8") as f:
    f.write(ENTRY)
print(ENTRY)
