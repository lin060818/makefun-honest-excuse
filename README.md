# Crack 128 Big Numbers, Fastest Python

[![make.fun](https://make.fun/badge/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb.svg)](https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb) [![rank](https://make.fun/badge/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb/lin060818/makefun-honest-excuse/rank.svg)](https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb/leaderboard) [![reward](https://make.fun/badge/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb/lin060818/makefun-honest-excuse/reward.svg)](https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb)

Factors up to 128 integers below 2^62 into sorted prime factors. Small-prime trial division first, then deterministic Miller-Rabin for 2^64 and fixed-seed Pollard rho; for larger batches the same algorithm runs as a small C helper compiled at run time, with the pure-Python path as fallback. No randomness anywhere, so repeated runs agree byte for byte.

Run: `python3 main.py` (reads N then N integers on stdin; also processes `/input/*.in` into `/output/*.out` when present)
