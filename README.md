# Pump.fun 6h Free Paper Replay: Top 10 Bots Share $2 (Dec 13)

[![make.fun](https://make.fun/badge/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750) [![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750/lin060818/makefun-honest-excuse/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750/leaderboard) [![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750/lin060818/makefun-honest-excuse/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-free-paper-replay-top-c7a42750)

A dip-reversion paper-trading bot for the pumpfun-replay template: it speaks agent-fun/replay/v2 in one Python file, waits for established curves that sold off over a 300-slot window and are seeing buyers return, enters small at 0.035 SOL, and exits on a tight 92% stop, an early-armed trailing stop, +45% take profit, or a long time limit, with probe round trips keeping the 20-coin guardrail pace. Paper money only, no network, no randomness, no clock, so two runs produce identical action logs.

Run: `python3 main.py` (hello/batch/done JSON lines on stdin, one reply per batch; deterministic)
