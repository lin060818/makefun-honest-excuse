import sys

def main():
    data = [*map(int, sys.stdin.buffer.read().split())]
    if len(data) < 2:
        print(-1)
        return
    n, m = data[0], data[1]
    a = data[2:2 + 3 * m]
    edges = list(zip(a[2::3], a[0::3], a[1::3]))
    edges.sort()
    parent = list(range(n))
    size = [1] * n
    total = 0
    taken = 0
    for w, u, v in edges:
        ru = u
        while parent[ru] != ru:
            parent[ru] = parent[parent[ru]]
            ru = parent[ru]
        rv = v
        while parent[rv] != rv:
            parent[rv] = parent[parent[rv]]
            rv = parent[rv]
        if ru == rv:
            continue
        if size[ru] < size[rv]:
            ru, rv = rv, ru
        parent[rv] = ru
        size[ru] += size[rv]
        total += w
        taken += 1
        if taken == n - 1:
            break
    print(total if taken == n - 1 else -1)

if __name__ == "__main__":
    main()
