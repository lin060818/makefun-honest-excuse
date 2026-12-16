import os

ENTRY = """Mahogany Teakwood-Inspired Kitchen Candle
Original DIY recipe, not the brand's proprietary formula — built from the public notes: rich mahogany, black teakwood, dark oak, frosted lavender.

Makes one 8 oz tin: 190 g soy-coconut wax, 19 g fragrance oil (10% load) — 8 g mahogany/teakwood, 6 g cedar/oak, 3 g lavender, 2 g amber. Wick: CD-16 or ECO-12 cotton, centred. Weigh everything; guessed fragrance gives a weak candle or sweating oil.

Melt wax in a double boiler to 75 C. Off the heat, stir fragrance in at 65 C for two minutes. Pour slowly at 57 C. Sinkhole by the wick? Poke relief holes, top up with leftover wax.

Trim wick to 5 mm before every burn. Cure 7 days, 14 if you can wait; lavender settles, wood steps forward.

Burn safety: first burn 2-3 hours until the melt pool reaches the edge. Never leave it lit, keep clear of curtains and kids, stop with 10 mm wax left."""

os.makedirs("/output", exist_ok=True)
with open("/output/entry.txt", "w", encoding="utf-8") as f:
    f.write(ENTRY)
print(ENTRY)
