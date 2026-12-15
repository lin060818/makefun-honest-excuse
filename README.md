# Pump.fun 6H Paper Sprint (Dec 15)

[![make.fun](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815) [![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815/lin060818/makefun-honest-excuse/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815/leaderboard) [![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815/lin060818/makefun-honest-excuse/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815)

A deterministic, conservative paper-trading bot for the pumpfun-replay template. It speaks agent-fun/replay/v2 directly in one Python file, only buys curves showing real buy pressure from several distinct wallets, keeps stakes small, and exits on a hard stop, trailing stop, take profit, or time limit. Small probe round trips keep it on pace for the 20-coin guardrail. Paper money only, no network, no randomness, no clock: two executions produce identical action logs.

Run: `python3 main.py` (hello/batch/done JSON lines on stdin, one reply per batch)
