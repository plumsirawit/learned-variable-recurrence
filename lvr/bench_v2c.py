"""v2-C task generators (DRAFT, pilot only until the v2-C preregistration is frozen).

C-ADD: a + b in base 10, n-digit operands, least significant digit first, interleaved per position.
  body (tokens are num(v) = NUM0 + v):  SEP a0 b0 SEP a1 b1 ... SEP a_n b_n   (a_n = b_n = 0; pairs are
  self-delimiting so that a bounded window knows each token's role, which interleaving by parity would not)
  Reference rewrite (local, fixed point = answer):
    step 1 (pair merge):  (a_i, b_i) -> (a_i + b_i, PAD)      [then compaction -> n cells, plus one 0 cell]
    step t > 1 (carry):   c_i -> (c_i mod 10) + [c_{i-1} >= 10]
  Each carry step moves one unit of 10 one cell to the left (in value), so the represented number is
  invariant. The fixed point (all cells < 10) is the digit string of a + b (n + 1 digits, LSB first).
  The iteration count is 1 + (longest carry chain) + 1: it depends on the input, not only on n.
"""
from __future__ import annotations

import random

import numpy as np

from . import data as D

TASK_TOK_ADD = D.TASK_TOK[1]   # reuse a task token; v2-C uses its own runner


def gen_add(rng: random.Random, n: int, chain: int | None = None):
    """Operands as digit lists (LSB first). If `chain` is given, force a carry chain of that length."""
    a = [rng.randrange(10) for _ in range(n)]
    b = [rng.randrange(10) for _ in range(n)]
    if chain:
        s = rng.randrange(0, max(1, n - chain))
        a[s], b[s] = 9, rng.randint(1, 9)                     # generates a carry
        for i in range(s + 1, min(n, s + chain)):
            a[i] = rng.randrange(10); b[i] = 9 - a[i]         # sum 9: propagates the carry
    a, b = a + [0], b + [0]                                   # leading zero digit: room for the final carry
    body = [t for x, y in zip(a, b) for t in (D.SEP, D.NUM0 + x, D.NUM0 + y)]   # self-delimiting pairs
    total = int("".join(map(str, a[::-1]))) + int("".join(map(str, b[::-1])))
    out = [int(c) for c in str(total).zfill(n + 1)[::-1]]
    return body, out


def ref_steps(body: list[int]) -> list[list[int]]:
    """Reference trajectory of compacted states (lists of cell values), ending at the fixed point."""
    v = [t - D.NUM0 for t in body]
    cells = [v[3 * i + 1] + v[3 * i + 2] for i in range(len(v) // 3)]
    traj = [cells]
    while any(c >= 10 for c in cells):
        cells = [(c % 10) + (1 if i and cells[i - 1] >= 10 else 0) for i, c in enumerate(cells)]
        traj.append(cells)
    return traj


# ---------------- C-EXPR: prefix expressions mod 97 ----------------
P_EXPR = 97
NEG = 15                     # unary negation token (free in the v2 vocabulary)
V_EXPR = D.NUM0 + P_EXPR     # vocabulary size for C-EXPR (numbers 0..96 -> tokens 16..112)
_BIN = {D.OP_TOK["+"]: lambda a, b: (a + b) % P_EXPR, D.OP_TOK["-"]: lambda a, b: (a - b) % P_EXPR,
        D.OP_TOK["*"]: lambda a, b: (a * b) % P_EXPR}


def gen_tree(rng: random.Random, depth: int, p_neg: float = 0.2, p_leaf: float = 0.35):
    """Random prefix token list of exact depth `depth` (a spine reaches it; other children are random)."""
    def node(d, spine):
        if d == 0 or (not spine and rng.random() < p_leaf):
            return [D.NUM0 + rng.randrange(P_EXPR)]
        if rng.random() < p_neg:
            return [NEG] + node(d - 1, spine)
        op = rng.choice(list(_BIN))
        side = rng.randrange(2)
        return [op] + node(d - 1, spine and side == 0) + node(d - 1, spine and side == 1)
    return node(depth, True)


def gen_expr(rng: random.Random, depth: int, max_len: int = 70):
    for _ in range(1000):
        t = gen_tree(rng, depth)
        if len(t) <= max_len:
            return t, expr_value(t)
    raise RuntimeError("no tree within max_len")


def expr_value(t):
    def ev(i):
        tok = t[i]
        if tok == NEG:
            v, j = ev(i + 1); return (-v) % P_EXPR, j
        if tok in _BIN:
            a, j = ev(i + 1); b, k = ev(j); return _BIN[tok](a, b), k
        return tok - D.NUM0, i + 1
    v, j = ev(0)
    assert j == len(t)
    return v


def expr_step(t):
    """One local rewrite (all redexes at once): NEG n -> -n; op n m -> op(n, m). Output is compacted."""
    isnum = [x >= D.NUM0 for x in t]
    out, i = [], 0
    while i < len(t):
        x = t[i]
        if x == NEG and i + 1 < len(t) and isnum[i + 1]:
            out.append(D.NUM0 + (-(t[i + 1] - D.NUM0)) % P_EXPR); i += 2
        elif x in _BIN and i + 2 < len(t) and isnum[i + 1] and isnum[i + 2]:
            out.append(D.NUM0 + _BIN[x](t[i + 1] - D.NUM0, t[i + 2] - D.NUM0)); i += 3
        else:
            out.append(x); i += 1
    return out


def expr_traj(t):
    traj = [list(t)]
    while len(traj[-1]) > 1:
        traj.append(expr_step(traj[-1]))
        assert len(traj) < 200
    return traj


def self_check(trials: int = 2000, seed: int = 0) -> None:
    rng = random.Random(seed)
    for _ in range(trials):
        n = rng.randint(1, 22)
        ch = rng.choice([None, rng.randint(1, n)])
        body, out = gen_add(rng, n, ch)
        traj = ref_steps(body)
        assert traj[-1] == out, (body, traj[-1], out)
        assert max(max(s) for s in traj) <= 18
    print("C-ADD self-check ok")
    for _ in range(trials):
        d = rng.randint(1, 10)
        t, v = gen_expr(rng, d)
        tr = expr_traj(t)
        assert tr[-1] == [D.NUM0 + v] and len(tr) - 1 <= d, (t, tr, v)
    print("C-EXPR self-check ok")


if __name__ == "__main__":
    self_check()
    rng = random.Random(1)
    lens = [len(ref_steps(gen_add(rng, 8)[0])) for _ in range(5000)]
    print("n=8 iterations histogram:", np.bincount(lens).tolist())
    for d in (2, 3, 4, 6, 8):
        ts = [gen_expr(rng, d)[0] for _ in range(2000)]
        print(f"C-EXPR depth {d}: mean len {np.mean([len(t) for t in ts]):.1f}, steps",
              np.bincount([len(expr_traj(t)) - 1 for t in ts]).tolist())
