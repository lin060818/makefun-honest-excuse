"""Tiny maze solver: shortest 4-direction path from S to E, BFS per maze.

Input: T, then per maze R C and R rows of '.', '#', 'S', 'E'.
Output: one line per maze, the fewest steps or -1 if unreachable.
"""
import os
import sys
from collections import deque


def solve_text(text):
    lines = [ln.rstrip("\n").rstrip("\r") for ln in text.splitlines()]
    lines = [ln for ln in lines if ln.strip() != ""]
    if not lines:
        return ""
    idx = 0
    t = int(lines[idx].split()[0])
    idx += 1
    out = []
    for _ in range(t):
        if idx >= len(lines):
            break
        parts = lines[idx].split()
        idx += 1
        r, c = int(parts[0]), int(parts[1])
        grid = []
        for _ in range(r):
            row = lines[idx].strip() if idx < len(lines) else ""
            idx += 1
            grid.append(row.ljust(c, "#")[:c])
        out.append(str(shortest(grid, r, c)))
    return "\n".join(out) + ("\n" if out else "")


def shortest(grid, r, c):
    start = goal = None
    for i in range(r):
        for j in range(c):
            if grid[i][j] == "S":
                start = (i, j)
            elif grid[i][j] == "E":
                goal = (i, j)
    if start is None or goal is None:
        return -1
    dist = {start: 0}
    q = deque([start])
    while q:
        x, y = q.popleft()
        d = dist[(x, y)]
        if (x, y) == goal:
            return d
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < r and 0 <= ny < c and grid[nx][ny] != "#" \
                    and (nx, ny) not in dist:
                dist[(nx, ny)] = d + 1
                q.append((nx, ny))
    return -1


def main():
    if os.path.isdir("/input"):
        os.makedirs("/output", exist_ok=True)
        for name in sorted(os.listdir("/input")):
            if name.endswith(".in"):
                with open(os.path.join("/input", name)) as f:
                    ans = solve_text(f.read())
                with open(os.path.join("/output", name[:-3] + ".out"), "w") as f:
                    f.write(ans)
    else:
        sys.stdout.write(solve_text(sys.stdin.read()))


if __name__ == "__main__":
    main()
