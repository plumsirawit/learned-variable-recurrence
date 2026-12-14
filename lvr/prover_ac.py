"""LVR-Prover v1, M1: synthetic Lean domain of commutative-monoid identities over distinct atoms.

A term is a leaf (atom index i, rendered x0, x1, ...) or a pair (L, R) meaning L * R. A goal is lhs = rhs
with the same atoms, each appearing once in each side. Actions, at an internal node addressed by its path
(a string of 'l'/'r' from the root of the *lhs*):
  0 comm    X * Y        -> Y * X           Lean: conv_lhs => rw [mul_comm X Y]
  1 assocR  (X * Y) * Z  -> X * (Y * Z)     Lean: conv_lhs => rw [mul_assoc X Y Z]
  2 assocL  X * (Y * Z)  -> (X * Y) * Z     Lean: conv_lhs => rw [← mul_assoc X Y Z]
Atoms are distinct within a side, so each instantiated lemma matches exactly one lhs subterm. conv_lhs is
needed because a plain `rw` also rewrites equal subterms of the rhs (found by scripts/check_prover_ac.py).
conv closes the goal by rfl as soon as lhs and rhs are syntactically equal, so no HALT action is needed.
Only the lhs is rewritten (the rhs is the fixed target), matching D2's goal-conditioned setting.
Distances: BFS over the lhs's rewrite graph (all three moves are invertible, so the graph is undirected)."""
import collections
import random

COMM, ASSOCR, ASSOCL = 0, 1, 2
NAMES = ("comm", "assocR", "assocL")


def render(t, top=True):
    """Lean infix with Lean's parenthesisation (* is left-associative)."""
    if isinstance(t, int):
        return f"x{t}"
    L, R = t
    ls = render(L, False)
    rs = render(R, False)
    if not isinstance(R, int):
        rs = f"({rs})"
    return f"{ls} * {rs}"


def leaves(t):
    return [t] if isinstance(t, int) else leaves(t[0]) + leaves(t[1])


def nodes(t, path=""):
    """[(path, subterm)] of internal nodes, preorder."""
    if isinstance(t, int):
        return []
    return [(path, t)] + nodes(t[0], path + "l") + nodes(t[1], path + "r")


def get(t, path):
    for c in path:
        t = t[0] if c == "l" else t[1]
    return t


def put(t, path, s):
    if not path:
        return s
    L, R = t
    return (put(L, path[1:], s), R) if path[0] == "l" else (L, put(R, path[1:], s))


def rewrite(s, kind):
    """Apply a move to subterm s, or None if it does not match."""
    if isinstance(s, int):
        return None
    X, Y = s
    if kind == COMM:
        return (Y, X)
    if kind == ASSOCR and not isinstance(X, int):
        return (X[0], (X[1], Y))
    if kind == ASSOCL and not isinstance(Y, int):
        return ((X, Y[0]), Y[1])
    return None


def moves(t):
    """[((path, kind), new_term)] for every legal move."""
    out = []
    for path, s in nodes(t):
        for k in (COMM, ASSOCR, ASSOCL):
            r = rewrite(s, k)
            if r is not None:
                out.append(((path, k), put(t, path, r)))
    return out


def tactic(t, action):
    """Lean tactic string for action (path, kind) on term t (the current lhs)."""
    path, k = action
    s = get(t, path)
    X, Y = s
    if k == COMM:
        return f"conv_lhs => rw [mul_comm ({render(X)}) ({render(Y)})]"
    if k == ASSOCR:
        return f"conv_lhs => rw [mul_assoc ({render(X[0])}) ({render(X[1])}) ({render(Y)})]"
    return f"conv_lhs => rw [← mul_assoc ({render(X)}) ({render(Y[0])}) ({render(Y[1])})]"


def statement(lhs, rhs, n_atoms):
    xs = " ".join(f"x{i}" for i in range(n_atoms))
    return f"example (M : Type) [CommMonoid M] ({xs} : M) : {render(lhs)} = {render(rhs)}"


def bfs(t, depth=None):
    dist = {t: 0}
    q = collections.deque([t])
    while q:
        u = q.popleft()
        if depth is not None and dist[u] >= depth:
            continue
        for _, v in moves(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def optimal(u, dist):
    du = dist[u]
    return [(a, v) for a, v in moves(u) if dist.get(v, du + 1) == du - 1]


def rand_tree(rng, atoms):
    if len(atoms) == 1:
        return atoms[0]
    k = rng.randint(1, len(atoms) - 1)
    return (rand_tree(rng, atoms[:k]), rand_tree(rng, atoms[k:]))


def sample_pair(rng, n, d, tries=100):
    """(u, t, dist) with dist(u, t) = d: t random tree over a random permutation of n atoms."""
    for _ in range(tries):
        at = list(range(n)); rng.shuffle(at)
        t = rand_tree(rng, at)
        dist = bfs(t, d)
        cand = [w for w, dd in dist.items() if dd == d]
        if cand:
            return rng.choice(cand), t, dist
    return None


if __name__ == "__main__":
    rng = random.Random(0)
    t = rand_tree(rng, [0, 1, 2, 3])
    print(render(t), [(a, render(v)) for a, v in moves(t)][:4])
    import time
    for n in (4, 5, 6, 7):
        t0 = time.time(); full = bfs(rand_tree(rng, list(range(n))))
        print(n, "class size", len(full), "ecc", max(full.values()), f"{time.time() - t0:.2f}s")
