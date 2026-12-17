# Fastest Maze Shortest Path

[![make.fun](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447) [![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/lin060818/makefun-honest-excuse/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard) [![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/lin060818/makefun-honest-excuse/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Bidirectional breadth-first search over a wall-padded byte grid: the padding kills bounds checks and row wrap-around in one move, and expanding the smaller frontier first keeps open grids from flooding. A maze with no interior walls short-circuits to its Manhattan distance. Input is one or more mazes separated by a blank line; the program writes the fewest 4-direction steps from S to E per maze, or -1 when E is unreachable. With an `/input` directory it reads `/input/*.in` and writes `/output/<id>.out`; otherwise it reads stdin and writes stdout.

Run: `python3 main.py` (Python 3.13, standard library only)
