"""v2-D environments (exact, CPU-only). D1: pancake sorting (prefix reversals) as goal-conditioned primitive
selection.

State: a permutation p of 0..n-1 (the stack, top first). Action k (2 <= k <= n): reverse the prefix p[:k].
Goal: the identity. Every action is an involution, so the Cayley-graph distance of p to the identity is
the minimal number of flips (the "pancake number" of p). It is computed exactly by BFS from the identity
for n <= 9 (9! = 362880 states). Optimal actions from p are those k with dist(flip(p, k)) = dist(p) - 1.
For n > 9 no optimal labels exist; success is checked by the exact verifier (reaching the identity) within
a step budget, and lengths are compared with the classic greedy bound (<= 2n - 3 flips) and the gap lower
bound (number of adjacent pairs that are not consecutive, counting the plate n)."""
from __future__ import annotations

import pickle
import random
from collections import deque
from pathlib import Path

CACHE = Path("/tmp/lvr-spongn/v2d_cache")


def flip(p: tuple, k: int) -> tuple:
    return tuple(reversed(p[:k])) + p[k:]


def distances(n: int) -> dict:
    """Exact pancake distances of every permutation of 0..n-1 to the identity (BFS; cached on disk)."""
    f = CACHE / f"pancake_dist_{n}.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    ident = tuple(range(n))
    dist = {ident: 0}
    q = deque([ident])
    while q:
        p = q.popleft()
        d = dist[p] + 1
        for k in range(2, n + 1):
            r = flip(p, k)
            if r not in dist:
                dist[r] = d
                q.append(r)
    CACHE.mkdir(parents=True, exist_ok=True)
    pickle.dump(dist, open(f, "wb"))
    return dist


def optimal_actions(p: tuple, dist: dict) -> list[int]:
    d = dist[p]
    return [k for k in range(2, len(p) + 1) if dist[flip(p, k)] == d - 1]


def gap_lb(p: tuple) -> int:
    """Gap lower bound on the pancake distance: adjacent positions (including the plate, value n) whose
    values differ by more than one each need at least one flip."""
    q = list(p) + [len(p)]
    return sum(abs(a - b) != 1 for a, b in zip(q, q[1:]))


def greedy_solve(p: tuple) -> list[int]:
    """Classic 2n-3 algorithm: bring the largest unsorted pancake to the top, then flip it into place."""
    p, acts = tuple(p), []
    for m in range(len(p), 1, -1):
        i = p.index(m - 1)
        if i == m - 1:
            continue
        if i != 0:
            acts.append(i + 1); p = flip(p, i + 1)
        acts.append(m); p = flip(p, m)
    assert p == tuple(range(len(p)))
    return acts


def sample(rng: random.Random, n: int, dist: dict | None = None, d: int | None = None) -> tuple:
    """A uniformly random permutation of size n; with `dist` and `d`, one at exact distance d (rejection)."""
    while True:
        p = list(range(n)); rng.shuffle(p); p = tuple(p)
        if p == tuple(range(n)):
            continue
        if d is None or dist[p] == d:
            return p


def self_check(seed: int = 0) -> None:
    rng = random.Random(seed)
    known = {2: 1, 3: 3, 4: 4, 5: 5, 6: 7, 7: 8}          # pancake numbers (OEIS A058986)
    for n, pn in known.items():
        dist = distances(n)
        assert len(dist) == __import__("math").factorial(n) and max(dist.values()) == pn, (n, max(dist.values()))
        for _ in range(200):
            p = sample(rng, n)
            assert gap_lb(p) <= dist[p] <= len(greedy_solve(p)) <= 2 * n - 3 or n <= 2
            ks = optimal_actions(p, dist)
            assert ks and all(dist[flip(p, k)] == dist[p] - 1 for k in ks)
    print("bench_v2d self-check passed")


if __name__ == "__main__":
    self_check()
