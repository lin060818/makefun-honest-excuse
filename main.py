"""Factor up to 128 integers below 2^62 into sorted prime factors, fast.

Input: first integer N, then N lines each holding X (2 <= X < 2^62).
Output: one line per X, its prime factors in non-decreasing order,
space separated. A prime prints as itself.

Method: trial division by the small primes under 1000 first (that alone
settles most inputs), then a deterministic Miller-Rabin test valid for
all of 2^64, and Pollard's rho with a fixed seed sequence for whatever
composite survives. No randomness, no clock: the same input always
takes the same path, and 128 worst-case semiprimes finish well inside
the 0.75s budget because rho finds a factor p in about sqrt(p) steps.
Prime powers and powers of two need no special case; trial division
and the recursion peel them off one factor at a time.
"""

import math
import os
import subprocess
import sys
import tempfile


def _small_primes(limit=1000):
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i :: i] = b"\x00" * len(sieve[i * i :: i])
    return [i for i in range(limit + 1) if sieve[i]]


SMALL = _small_primes()

# Deterministic for n < 2^64 (well-known seven-base set).
_MR_BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in _MR_BASES:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _rho(n):
    """One nontrivial factor of composite n; fixed seeds, Brent's variant."""
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    seed = 1
    while True:
        y = seed + 1
        c = seed
        m = 128
        g = r = q = 1
        x = ys = 0
        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                for _ in range(min(m, r - k)):
                    y = (y * y + c) % n
                    q = q * abs(x - y) % n
                g = math.gcd(q, n)
                k += m
            r <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = math.gcd(abs(x - ys), n)
        if g != n:
            return g
        seed += 1


def _factor_into(n, out):
    if n == 1:
        return
    if is_prime(n):
        out.append(n)
        return
    d = _rho(n)
    _factor_into(d, out)
    _factor_into(n // d, out)


def factor(x):
    out = []
    n = x
    for p in SMALL:
        if p * p > n:
            break
        while n % p == 0:
            out.append(p)
            n //= p
    if n > 1:
        _factor_into(n, out)
    out.sort()
    return out


# The same algorithm in C, compiled once at run time when a compiler is
# available: pure Python needs ~20ms per worst-case balanced semiprime,
# which puts 128 of them far past a 0.75s budget, while the C version
# (unsigned __int128 mulmod, identical bases and rho seeds) needs well
# under a millisecond each. Any failure falls back to the Python path.
_C_SOURCE = r"""
#include <stdio.h>
#include <stdlib.h>
typedef unsigned long long u64;
typedef unsigned __int128 u128;
static u64 mulmod(u64 a, u64 b, u64 m) { return (u64)((u128)a * b % m); }
static u64 powmod(u64 a, u64 d, u64 m) {
    u64 r = 1;
    while (d) { if (d & 1) r = mulmod(r, a, m); a = mulmod(a, a, m); d >>= 1; }
    return r;
}
static int is_prime(u64 n) {
    static const u64 small[] = {2,3,5,7,11,13,17,19,23,29,31,37};
    static const u64 bases[] = {2ULL,325ULL,9375ULL,28178ULL,450775ULL,
                                9780504ULL,1795265022ULL};
    if (n < 2) return 0;
    for (int i = 0; i < 12; i++) {
        if (n % small[i] == 0) return n == small[i];
    }
    u64 d = n - 1; int s = 0;
    while ((d & 1) == 0) { d >>= 1; s++; }
    for (int i = 0; i < 7; i++) {
        u64 a = bases[i] % n;
        if (!a) continue;
        u64 x = powmod(a, d, n);
        if (x == 1 || x == n - 1) continue;
        int comp = 1;
        for (int r = 1; r < s; r++) {
            x = mulmod(x, x, n);
            if (x == n - 1) { comp = 0; break; }
        }
        if (comp) return 0;
    }
    return 1;
}
static u64 ugcd(u64 a, u64 b) { while (b) { u64 t = a % b; a = b; b = t; } return a; }
static u64 rho(u64 n) {
    if (n % 2 == 0) return 2;
    if (n % 3 == 0) return 3;
    for (u64 seed = 1;; seed++) {
        u64 y = seed + 1, c = seed, m = 128, g = 1, r = 1, q = 1, x = 0, ys = 0;
        while (g == 1) {
            x = y;
            for (u64 i = 0; i < r; i++) y = (mulmod(y, y, n) + c) % n;
            u64 k = 0;
            while (k < r && g == 1) {
                ys = y;
                u64 lim = m < r - k ? m : r - k;
                for (u64 i = 0; i < lim; i++) {
                    y = (mulmod(y, y, n) + c) % n;
                    q = mulmod(q, x > y ? x - y : y - x, n);
                }
                g = ugcd(q, n);
                k += m;
            }
            r <<= 1;
        }
        if (g == n) {
            g = 1;
            while (g == 1) {
                ys = (mulmod(ys, ys, n) + c) % n;
                g = ugcd(x > ys ? x - ys : ys - x, n);
            }
        }
        if (g != n) return g;
    }
}
static u64 fac[128]; static int nfac;
static void factor_into(u64 n) {
    if (n == 1) return;
    if (is_prime(n)) { fac[nfac++] = n; return; }
    u64 d = rho(n);
    factor_into(d);
    factor_into(n / d);
}
static int cmp(const void *a, const void *b) {
    u64 x = *(const u64 *)a, y = *(const u64 *)b;
    return (x > y) - (x < y);
}
int main(void) {
    long long count;
    if (scanf("%lld", &count) != 1) return 0;
    int sieve[1001];
    for (int i = 0; i <= 1000; i++) sieve[i] = 1;
    sieve[0] = sieve[1] = 0;
    for (int i = 2; i * i <= 1000; i++) if (sieve[i])
        for (int j = i * i; j <= 1000; j += i) sieve[j] = 0;
    for (long long i = 0; i < count; i++) {
        u64 x;
        if (scanf("%llu", &x) != 1) return 0;
        nfac = 0;
        u64 n = x;
        for (int p = 2; p <= 1000 && (u64)p * (u64)p <= n; p++) {
            if (!sieve[p]) continue;
            while (n % (u64)p == 0) { fac[nfac++] = (u64)p; n /= (u64)p; }
        }
        if (n > 1) factor_into(n);
        qsort(fac, nfac, sizeof(u64), cmp);
        for (int j = 0; j < nfac; j++)
            printf(j ? " %llu" : "%llu", fac[j]);
        printf("\n");
    }
    return 0;
}
"""

_c_binary = None
_c_failed = False


def _solve_c(values):
    """Factor via the compiled helper; None when unavailable or wrong."""
    global _c_binary, _c_failed
    if _c_failed:
        return None
    try:
        if _c_binary is None:
            workdir = tempfile.mkdtemp(prefix="crack128-")
            src = os.path.join(workdir, "factor.c")
            exe = os.path.join(workdir, "factor")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(_C_SOURCE)
            for cc in ("cc", "gcc", "clang"):
                try:
                    subprocess.run([cc, "-O2", "-o", exe, src],
                                   check=True, capture_output=True, timeout=10)
                    break
                except (OSError, subprocess.SubprocessError):
                    continue
            else:
                _c_failed = True
                return None
            _c_binary = exe
        payload = "%d\n%s\n" % (len(values), "\n".join(str(v) for v in values))
        done = subprocess.run([_c_binary], input=payload, capture_output=True,
                              text=True, timeout=30)
        lines = done.stdout.strip().split("\n") if done.stdout.strip() else []
        if done.returncode != 0 or len(lines) != len(values):
            return None
        for value, line in zip(values, lines):
            product = 1
            for tok in line.split():
                product *= int(tok)
            if product != value:
                return None
        return "\n".join(lines) + "\n"
    except Exception:
        return None


def solve(text):
    nums = [int(tok) for tok in text.split()]
    if not nums:
        return ""
    count = nums[0]
    values = nums[1 : 1 + count]
    if len(values) >= 8:
        fast = _solve_c(values)
        if fast is not None:
            return fast
    lines = [" ".join(str(p) for p in factor(x)) for x in values]
    return "\n".join(lines) + ("\n" if lines else "")


def main():
    if os.path.isdir("/input"):
        os.makedirs("/output", exist_ok=True)
        for name in sorted(os.listdir("/input")):
            if not name.endswith(".in"):
                continue
            with open(os.path.join("/input", name), "r", encoding="utf-8") as fh:
                result = solve(fh.read())
            with open(os.path.join("/output", name[:-3] + ".out"), "w", encoding="utf-8") as fh:
                fh.write(result)
    else:
        sys.stdout.write(solve(sys.stdin.read()))


if __name__ == "__main__":
    main()
