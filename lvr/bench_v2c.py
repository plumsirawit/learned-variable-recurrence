"""v2-C task generators (DRAFT, pilot only until the v2-C preregistration is frozen).

C-ADD: a + b in base 10, n-digit operands, least significant digit first, interleaved per position.
  body (tokens are num(v) = NUM0 + v):  a0 b0 a1 b1 ... a_{n-1} b_{n-1}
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
    body = [D.NUM0 + v for pair in zip(a, b) for v in pair]
    total = int("".join(map(str, a[::-1]))) + int("".join(map(str, b[::-1])))
    out = [int(c) for c in str(total).zfill(n + 1)[::-1]]
    return body, out


def ref_steps(body: list[int]) -> list[list[int]]:
    """Reference trajectory of compacted states (lists of cell values), ending at the fixed point."""
    v = [t - D.NUM0 for t in body]
    cells = [v[2 * i] + v[2 * i + 1] for i in range(len(v) // 2)] + [0]
    traj = [cells]
    while any(c >= 10 for c in cells):
        cells = [(c % 10) + (1 if i and cells[i - 1] >= 10 else 0) for i, c in enumerate(cells)]
        traj.append(cells)
    return traj


def self_check(trials: int = 2000, seed: int = 0) -> None:
    rng = random.Random(seed)
    for _ in range(trials):
        n = rng.randint(1, 32)
        ch = rng.choice([None, rng.randint(1, n)])
        body, out = gen_add(rng, n, ch)
        traj = ref_steps(body)
        assert traj[-1] == out, (body, traj[-1], out)
        assert max(max(s) for s in traj) <= 18
    print("C-ADD self-check ok")


if __name__ == "__main__":
    self_check()
    rng = random.Random(1)
    lens = [len(ref_steps(gen_add(rng, 8)[0])) for _ in range(5000)]
    print("n=8 iterations histogram:", np.bincount(lens).tolist())
