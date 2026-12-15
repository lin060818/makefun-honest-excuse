"""Minimum vertex cover solver, exact, for graphs up to N=40.

Input: T (<=64), then per graph N M and M lines u v (0-indexed).
Output: one line per graph, the size of a minimum vertex cover.
Method: branch and bound on a maximum-degree vertex, with a maximal
matching lower bound; isolated vertices are dropped first.
"""
import os
import sys
sys.setrecursionlimit(10000)


def cover_size(n, edges):
    # adjacency as bitmasks; drop isolated vertices
    adj = [0] * n
    for u, v in edges:
        if u == v:
            continue
        adj[u] |= 1 << v
        adj[v] |= 1 << u
    verts = [i for i in range(n) if adj[i]]
    if not verts:
        return 0
    remap = {v: i for i, v in enumerate(verts)}
    m = len(verts)
    a = [0] * m
    for i, v in enumerate(verts):
        mask = 0
        nb = adj[v]
        while nb:
            lsb = nb & -nb
            mask |= 1 << remap[lsb.bit_length() - 1]
            nb ^= lsb
        a[i] = mask
    full = (1 << m) - 1
    best = [m]

    def matching_lb(alive):
        used = 0
        cnt = 0
        rest = alive
        while rest:
            lsb = rest & -rest
            v = lsb.bit_length() - 1
            rest ^= lsb
            nb = a[v] & alive & ~used
            if nb:
                w = (nb & -nb).bit_length() - 1
                used |= (1 << v) | (1 << w)
                rest &= ~(1 << w)
                cnt += 1
        return cnt

    def greedy_ub(alive):
        alive = alive
        cnt = 0
        while True:
            # pick max-degree vertex among alive with a live edge
            bv, bd = -1, 0
            rest = alive
            while rest:
                lsb = rest & -rest
                v = lsb.bit_length() - 1
                rest ^= lsb
                d = bin(a[v] & alive).count("1")
                if d > bd:
                    bv, bd = v, d
            if bv < 0:
                return cnt
            cnt += 1
            alive &= ~(1 << bv)

    best[0] = greedy_ub(full)

    def branch(alive, chosen):
        # strip isolated vertices
        while True:
            rest = alive
            iso = 0
            while rest:
                lsb = rest & -rest
                v = lsb.bit_length() - 1
                rest ^= lsb
                if not (a[v] & alive):
                    iso |= lsb
            if not iso:
                break
            alive &= ~iso
        if not alive:
            if chosen < best[0]:
                best[0] = chosen
            return
        if chosen + matching_lb(alive) >= best[0]:
            return
        # branch on max-degree vertex v: take v, or take all neighbours
        bv, bd = -1, -1
        rest = alive
        while rest:
            lsb = rest & -rest
            v = lsb.bit_length() - 1
            rest ^= lsb
            d = bin(a[v] & alive).count("1")
            if d > bd:
                bv, bd = v, d
        branch(alive & ~(1 << bv), chosen + 1)
        nb = a[bv] & alive
        branch(alive & ~nb & ~(1 << bv), chosen + bin(nb).count("1"))

    branch(full, 0)
    return best[0]


def solve_text(text):
    nums = list(map(int, text.split()))
    if not nums:
        return ""
    idx = 0
    t = nums[idx]
    idx += 1
    out = []
    for _ in range(t):
        if idx + 1 >= len(nums):
            break
        n, m = nums[idx], nums[idx + 1]
        idx += 2
        edges = []
        for _ in range(m):
            if idx + 1 >= len(nums):
                break
            edges.append((nums[idx], nums[idx + 1]))
            idx += 2
        out.append(str(cover_size(n, edges)))
    return "\n".join(out) + ("\n" if out else "")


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
