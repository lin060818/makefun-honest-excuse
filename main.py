"""Fastest maze shortest path: bidirectional BFS on a wall-padded byte grid.

Each maze is padded with a ring of walls, so neighbour checks need no
bounds tests and a step can never wrap from one row into the next.
Distances from S are stored positive (dist+1), distances from E negative
(-(dist+1)), in one flat list; meeting the opposite sign closes a path.
The smaller frontier expands first, which keeps open grids cheap: on a
pillar lattice the two diamonds meet long before either floods the grid.
"""

import os


def solve(maze):
    rows = maze.split(b"\n")
    if rows and not rows[-1]:
        rows.pop()
    cols = len(rows[0])
    width = cols + 2
    border = b"#" * width
    grid = border + b"".join(b"#" + row + b"#" for row in rows) + border
    start = grid.find(83)  # 'S'
    goal = grid.find(69)  # 'E'
    if 35 not in maze:  # no walls at all: Manhattan distance
        return abs(start // width - goal // width) + abs(
            start % width - goal % width
        )
    dist = [0] * len(grid)
    dist[start] = 1
    dist[goal] = -1
    front_a = [start]
    front_b = [goal]
    depth_a = 0
    depth_b = 0
    wall = 35
    while front_a and front_b:
        if len(front_a) <= len(front_b):
            depth_a += 1
            mark = depth_a + 1
            nxt = []
            append = nxt.append
            for cell in front_a:
                for nb in (cell - 1, cell + 1, cell - width, cell + width):
                    if grid[nb] != wall:
                        seen = dist[nb]
                        if seen == 0:
                            dist[nb] = mark
                            append(nb)
                        elif seen < 0:
                            return depth_a - seen - 1
            front_a = nxt
        else:
            depth_b += 1
            mark = -depth_b - 1
            nxt = []
            append = nxt.append
            for cell in front_b:
                for nb in (cell - 1, cell + 1, cell - width, cell + width):
                    if grid[nb] != wall:
                        seen = dist[nb]
                        if seen == 0:
                            dist[nb] = mark
                            append(nb)
                        elif seen > 0:
                            return depth_b + seen - 1
            front_b = nxt
    return -1


def main():
    names = []
    if os.path.isdir("/input"):
        names = [n for n in os.listdir("/input") if n.endswith(".in")]
    if names:
        os.makedirs("/output", exist_ok=True)
        for name in names:
            with open(os.path.join("/input", name), "rb") as fh:
                data = fh.read()
            answers = [str(solve(m)) for m in data.rstrip(b"\n").split(b"\n\n")]
            out = os.path.join("/output", name[:-3] + ".out")
            with open(out, "w") as fh:
                fh.write("\n".join(answers) + "\n")
    else:
        import sys

        data = sys.stdin.buffer.read()
        if data.strip():
            answers = [str(solve(m)) for m in data.rstrip(b"\n").split(b"\n\n")]
            sys.stdout.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
