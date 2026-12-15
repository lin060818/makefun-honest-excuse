# Pump.fun 6H Paper Sprint (Dec 14)

[![make.fun](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2) [![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/lin060818/makefun-honest-excuse/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/leaderboard) [![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/lin060818/makefun-honest-excuse/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2)

An early-sniper paper-trading bot for the pumpfun-replay template: it speaks agent-fun/replay/v2 in one Python file, buys very young curves showing fast net inflow from several distinct wallets, sizes entries at up to 0.09 SOL, and exits on an 82% stop, a +35%-armed trailing stop, +120% take profit, or a short time limit, with small probe round trips keeping the 20-coin guardrail pace. Paper money only, no network, no randomness, no clock, so two runs produce identical action logs.

Run: `python3 main.py` (hello/batch/done JSON lines on stdin, one reply per batch; deterministic)
