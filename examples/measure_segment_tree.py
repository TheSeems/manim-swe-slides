"""The n = 1,000,000 numbers in segment_tree.py (BIG). Plain Python, no dependencies.

python measure_segment_tree.py
"""

import math
import random
import sys

sys.setrecursionlimit(10_000)
n = 1_000_000
random.seed(1)
a = [random.randint(0, 9) for _ in range(n)]
tree = {}
max_index = 0


def build(k, lo, hi):
    global max_index
    max_index = max(max_index, k)
    if lo == hi:
        tree[k] = a[lo]
        return tree[k]
    m = (lo + hi) // 2
    tree[k] = build(2 * k, lo, m) + build(2 * k + 1, m + 1, hi)
    return tree[k]


calls = 0


def query(k, lo, hi, l, r):
    global calls
    calls += 1
    if r < lo or hi < l:
        return 0
    if l <= lo and hi <= r:
        return tree[k]
    m = (lo + hi) // 2
    return query(2 * k, lo, m, l, r) + query(2 * k + 1, m + 1, hi, l, r)


def levels(k, lo, hi):
    if lo == hi:
        return 1
    m = (lo + hi) // 2
    return 1 + max(levels(2 * k, lo, m), levels(2 * k + 1, m + 1, hi))


build(1, 0, n - 1)
worst = total = 0
Q = 50_000
for i in range(Q):
    l = random.randrange(n)
    r = random.randrange(l, n)
    calls = 0
    s = query(1, 0, n - 1, l, r)
    if i < 20:
        assert s == sum(a[l:r + 1])
    worst = max(worst, calls)
    total += calls

print(f"n={n} levels={levels(1, 0, n - 1)} max_index={max_index} (2n={2 * n}, 4n={4 * n})")
print(f"queries={Q} max_visits={worst} mean_visits={total / Q:.1f} ceil(log2 n)={math.ceil(math.log2(n))}")
