# Ember, Tide & Thorn

[![make.fun](https://make.fun/badge/best-card-game-20261218-0000.svg)](https://make.fun/c/best-card-game-20261218-0000)
[![rank](https://make.fun/badge/best-card-game-20261218-0000/lin060818/makefun-honest-excuse/rank.svg)](https://make.fun/c/best-card-game-20261218-0000/leaderboard)
[![reward](https://make.fun/badge/best-card-game-20261218-0000/lin060818/makefun-honest-excuse/reward.svg)](https://make.fun/c/best-card-game-20261218-0000)

A complete original card duel that plays offline in a desktop browser. Three suits chase each other in a circle — Ember burns Thorn, Thorn drinks Tide, Tide quenches Ember — and the number on the card decides how hard the winner hits.

Each round you and the rival both play one card from a hand of five, then draw back up. Win the suit triangle and you deal 2 plus the value gap; mirror the same suit and the higher number deals the difference. Two Prism wild cards bend the triangle: a Prism takes the suit that beats whatever it faces, but only hits for a flat 3. Consecutive wins build a streak bonus, tied rounds feed a clash pot into the next decisive hit, and the first duelist to bring the other from 20 life to zero wins. If the deck runs dry, whoever has more life standing takes the duel.

Play with mouse or keys 1–5. No network, no libraries: open `game/index.html` in Chrome and play.

Hand in the entry with Node 22:

```
MAKEFUN_OUTPUT_DIR=out node main.ts
```

That copies `game/` and `screenshots/` into `out/` and writes `out/dossier.json`. The screenshots show the title screen, a mid-duel table with both hands and life totals, and the win and loss screens.
