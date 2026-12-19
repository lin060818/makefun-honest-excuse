"""A small coffee-vanilla perfume you can weigh out on a kitchen counter.

Black Opium lives on sweet espresso over white flowers. This
beginner version keeps that shape with nine ingredients and a
0.01 g scale, because counting drops gave me syrup twice and
the second bottle still smells like vanilla extract.
"""
import os

ENTRY = """Coffee-Vanilla Kitchen Perfume (Black Opium style, beginner batch)

Make 30 g. Weigh everything on a 0.01 g scale; drops lie, especially with thick vanilla oleoresin.
Perfumer's alcohol 24.6 g, vanilla oleoresin 1.5 g, cedarwood oil 0.8 g, jasmine absolute 0.7 g, orange blossom absolute 0.6 g, pear accord 0.6 g, coffee absolute 0.5 g, patchouli oil 0.5 g, pink pepper oil 0.2 g.

Put the vanilla, patchouli, cedarwood and coffee in a clean glass bottle and swirl half a minute. Add jasmine and orange blossom, then pear and pink pepper, alcohol last. Cap it, shake a full minute, then leave it dark and cool for two weeks, shaking once a day the first week. Rest two days, pour into a spray bottle, leave the sediment behind. A small funnel helps; the neck of a 30 ml bottle is unforgiving.

Judge it on skin after ten minutes, not wet from the bottle: sweet espresso first, pear and jasmine behind it. Do not raise the coffee past 0.5 g; my 0.8 g trial turned ashy, and extra vanilla only made sweet ash. If it feels thin, wait another week before touching the formula.

Safety: follow the lower of your suppliers' IFRA limits. Patch-test inside the elbow for a day and stop if it itches or reddens. It is flammable, so no flames; keep it away from eyes, broken skin, children and pets. Write the date on the bottle."""

os.makedirs("/output", exist_ok=True)
with open("/output/entry.txt", "w", encoding="utf-8") as f:
    f.write(ENTRY)
print(ENTRY)
