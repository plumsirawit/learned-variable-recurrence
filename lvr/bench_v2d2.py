"""v2-D2 environment: equational rewriting in the positive braid monoid B+_k.

Words are tuples over generators 1..k-1. Axioms (both length-preserving, so equivalence classes are finite):
  commutation  x y -> y x      when |x - y| >= 2        action (p, 0) at positions p, p+1
  braid        x y x -> y x y  when |x - y| == 1        action (p, 1) at positions p, p+1, p+2
Action index a = 2p + type (0 <= a < 2n); index 2n = HALT. Distances: BFS from the goal t (the rewrite graph
is undirected because each axiom is its own inverse)."""
import collections
import random

K = 4                                   # strands; generators 1..K-1


def moves(w):
    """[(action, new_word)] of every legal single rewrite of w."""
    out, n = [], len(w)
    for p in range(n - 1):
        x, y = w[p], w[p + 1]
        if abs(x - y) >= 2:
            out.append((2 * p, w[:p] + (y, x) + w[p + 2:]))
        if p < n - 2 and w[p + 2] == x and abs(x - y) == 1:
            out.append((2 * p + 1, w[:p] + (y, x, y) + w[p + 3:]))
    return out


def apply(w, a):
    """The word after action a, or None if a is illegal (or HALT)."""
    for b, v in moves(w):
        if b == a:
            return v
    return None


def bfs(t, depth=None):
    """{word: distance to t} for the class of t, truncated at the given depth."""
    dist = {t: 0}
    q = collections.deque([t])
    while q:
        u = q.popleft()
        du = dist[u]
        if depth is not None and du >= depth:
            continue
        for _, v in moves(u):
            if v not in dist:
                dist[v] = du + 1
                q.append(v)
    return dist


def optimal(u, dist):
    """Sorted list of (action, next_word) that reduce the distance to t by one."""
    du = dist[u]
    return [(a, v) for a, v in moves(u) if dist.get(v, du + 1) == du - 1]


def rand_word(rng, n, k=K):
    return tuple(rng.randint(1, k - 1) for _ in range(n))


def sample_pair(rng, n, d, tries=200, k=K):
    """(u, t, dist) with dist(u, t) = d exactly, t a uniform random word of length n; None if not found."""
    for _ in range(tries):
        t = rand_word(rng, n, k)
        dist = bfs(t, d)
        at = [w for w, dd in dist.items() if dd == d]
        if at:
            return rng.choice(at), t, dist
    return None


def self_check():
    w = (1, 2, 1, 3)
    assert (2, (2, 1, 2, 3)) in [(a, v) for a, v in moves(w)] or (1, (2, 1, 2, 3)) in moves(w)
    assert apply(w, 1) == (2, 1, 2, 3)           # braid at p = 0
    assert apply(w, 4) == (1, 2, 3, 1)           # commute 1,3 at p = 2
    assert apply(w, 0) is None
    rng = random.Random(0)
    for _ in range(50):
        u, t, dist = sample_pair(rng, 10, 4)
        full = bfs(t)
        assert full[u] == 4
        for a, v in optimal(u, full):
            assert full[v] == 3 and apply(u, a) == v
    print("bench_v2d2 self-check ok")


if __name__ == "__main__":
    self_check()
