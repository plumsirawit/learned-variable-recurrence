"""LVR-Synth v1: four procedurally generated algorithmic tasks with exact labels.

Fixed token layout, length SEQ_LEN = 80:
    pos 0           task token
    pos 1..71       task body (PAD-filled)
    pos 72..79      8 output QUERY slots (identical for all tasks)
Labels: int64[8], class ids in 0..NUM_CLASSES-1 (= value), IGNORE (-100) for unused slots.
The model never sees answers, oracle depth, traces or reduced forms.  For T1 the hop
count is an explicit input by task definition; T2 word length and T3 depth are
observable from the input itself; T4 depth is latent.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field

import numpy as np

# ---------------- vocabulary ----------------
PAD, QUERY, SEP, START, HOPS, TERM = 0, 1, 2, 3, 4, 5
TASK_TOK = {1: 6, 2: 7, 3: 8, 4: 9}
ALPHA, BETA = 10, 11
OP_TOK = {"+": 12, "-": 13, "*": 14}
NUM0 = 16                       # number token for value v is NUM0 + v, v in 0..31
VOCAB_SIZE = 48
NUM_CLASSES = 32                # outputs are values 0..31
SEQ_LEN = 80
BODY_START, QUERY_START, N_QUERY = 1, 72, 8
IGNORE = -100

N_VERT = 32                     # T1/T4 graph size
N_PERM = 8                      # T2 array size
MAX_WORD = 16                   # T2 padded word length
P_MOD = 17                      # T3 field
TASKS = (1, 2, 3, 4)
TASK_NAMES = {1: "T1_pointer", 2: "T2_permword", 3: "T3_modtree", 4: "T4_terminal"}

# difficulty ranges: (IID/train, OOD)
DIFFICULTY = {
    1: (range(1, 9), range(9, 17)),     # hops
    2: (range(1, 9), range(9, 17)),     # word length
    3: (range(2, 4), range(4, 6)),      # max tree depth
    4: (range(1, 9), range(9, 17)),     # chain length (edges)
}


def num(v: int) -> int:
    assert 0 <= v < 32
    return NUM0 + v


@dataclass
class Example:
    task: int
    difficulty: int
    tokens: list[int]
    label: list[int]
    meta: dict = field(default_factory=dict)


def _finish(task: int, body: list[int], out: list[int]) -> tuple[list[int], list[int]]:
    assert len(body) <= QUERY_START - BODY_START, (task, len(body))
    toks = [TASK_TOK[task]] + body + [PAD] * (QUERY_START - BODY_START - len(body)) + [QUERY] * N_QUERY
    assert len(toks) == SEQ_LEN
    lab = list(out) + [IGNORE] * (N_QUERY - len(out))
    return toks, lab


# ---------------- T1 pointer chasing ----------------
def solve_t1(succ: list[int], start: int, h: int) -> int:
    v = start
    for _ in range(h):
        v = succ[v]
    return v


def gen_t1(rng: random.Random, h: int, n: int = N_VERT) -> Example:
    succ = list(range(n))
    rng.shuffle(succ)                               # random permutation (labels random)
    start = rng.randrange(n)
    body = []
    for v in range(n):                              # canonical ordered table
        body += [num(v), num(succ[v])]
    body += [START, num(start), HOPS, num(h)]
    ans = solve_t1(succ, start, h)
    cyc, v = 1, succ[start]
    while v != start:
        v, cyc = succ[v], cyc + 1
    toks, lab = _finish(1, body, [ans])
    return Example(1, h, toks, lab, {"cycle_len": cyc, "ans_is_start": int(ans == start)})


# ---------------- T2 permutation word ----------------
def apply_word(arr: list[int], word: str) -> list[int]:
    """alpha: rotate positions by +1 (element at i moves to i+1 mod n); beta: swap pos 0,1.
    Applied left to right."""
    a = list(arr)
    for c in word:
        if c == "a":
            a = [a[-1]] + a[:-1]
        elif c == "b":
            a[0], a[1] = a[1], a[0]
        else:
            raise ValueError(c)
    return a


def reduced_word_len(word: str, n: int = N_PERM) -> int:
    """Diagnostic effective difficulty: cancel 'bb' and reduce runs of 'a' mod 8 (greedy)."""
    out: list[str] = []
    for c in word:
        out.append(c)
        while len(out) >= 2 and out[-1] == out[-2] == "b":
            out.pop(); out.pop()
        while len(out) >= n and all(x == "a" for x in out[-n:]):
            del out[-n:]
    return len(out)


def gen_t2(rng: random.Random, length: int, n: int = N_PERM, max_word: int = MAX_WORD) -> Example:
    sigma = list(range(n))
    rng.shuffle(sigma)
    word = "".join(rng.choice("ab") for _ in range(length))
    body = [num(x) for x in sigma] + [SEP] + [ALPHA if c == "a" else BETA for c in word]
    body += [PAD] * (max_word - length)
    toks, lab = _finish(2, body, apply_word(sigma, word))
    return Example(2, length, toks, lab, {"reduced_len": reduced_word_len(word, n), "n_alpha": word.count("a")})


# ---------------- T3 modular expression trees ----------------
def _gen_tree(rng: random.Random, depth: int, forced: bool, p_branch: float, p: int = P_MOD):
    """Tree as nested tuples: int leaf or (op, left, right). `depth` = remaining levels."""
    if depth == 0 or (not forced and rng.random() >= p_branch):
        return rng.randrange(p)
    op = rng.choice("+-*")
    if forced:
        side = rng.randrange(2)
        kids = [_gen_tree(rng, depth - 1, i == side, p_branch, p) for i in range(2)]
    else:
        kids = [_gen_tree(rng, depth - 1, False, p_branch, p) for _ in range(2)]
    return (op, kids[0], kids[1])


def eval_tree(t, p: int = P_MOD) -> int:
    if isinstance(t, int):
        return t
    op, a, b = t
    x, y = eval_tree(a, p), eval_tree(b, p)
    return (x + y) % p if op == "+" else (x - y) % p if op == "-" else (x * y) % p


def tree_depth(t) -> int:
    return 0 if isinstance(t, int) else 1 + max(tree_depth(t[1]), tree_depth(t[2]))


def tree_size(t) -> int:
    return 1 if isinstance(t, int) else 1 + tree_size(t[1]) + tree_size(t[2])


def prefix(t) -> list[int]:
    if isinstance(t, int):
        return [num(t)]
    return [OP_TOK[t[0]]] + prefix(t[1]) + prefix(t[2])


def gen_t3(rng: random.Random, depth: int, p: int = P_MOD) -> Example:
    u = rng.random()                                # shape mixture: balanced / skewed / random
    shape, pb = ("balanced", 1.0) if u < 0.2 else ("skewed", 0.0) if u < 0.4 else ("random", 0.5)
    t = _gen_tree(rng, depth, True, pb, p)
    assert tree_depth(t) == depth
    body = prefix(t)
    val = eval_tree(t, p)
    toks, lab = _finish(3, body, [val])
    return Example(3, depth, toks, lab, {"shape": shape, "n_nodes": tree_size(t), "is_zero": int(val == 0)})


# ---------------- T4 terminal pointer chasing ----------------
def solve_t4(succ: list[int | None], start: int, limit: int = 64) -> int:
    v = start
    for _ in range(limit):
        if succ[v] is None:
            return v
        v = succ[v]
    raise ValueError("no terminal reached")


def gen_t4(rng: random.Random, h: int, n: int = N_VERT, fixed_terms: int | None = None) -> Example:
    if fixed_terms is not None:
        return _gen_t4_fixed(rng, h, n, fixed_terms)
    verts = list(range(n))
    rng.shuffle(verts)                              # random labels
    chain, rest = verts[: h + 1], verts[h + 1:]
    succ: list[int | None] = [None] * n
    for a, b in zip(chain, chain[1:]):
        succ[a] = b
    placed = list(chain)
    n_term = 1
    # many short distractor paths (lengths U{2..4} vertices) so that several terminals with
    # in-degree >= 1 compete with the answer; each ends in a terminal (0.6), a cycle within
    # the path (0.15) or merges into a uniformly chosen vertex outside the path (0.25).
    while rest:
        L = min(len(rest), rng.randint(2, 4))
        path, rest = rest[:L], rest[L:]
        for a, b in zip(path, path[1:]):
            succ[a] = b
        u = rng.random()
        if u < 0.6 and len(path) >= 2:
            succ[path[-1]] = None
            n_term += 1
        elif u < 0.75:
            succ[path[-1]] = rng.choice(path)
        else:
            succ[path[-1]] = rng.choice([v for v in range(n) if v not in path])
        placed += path
    start = chain[0]
    ans = solve_t4(succ, start)
    assert ans == chain[-1]
    body = []
    for v in range(n):
        body += [num(v), TERM if succ[v] is None else num(succ[v])]
    body += [START, num(start)]
    toks, lab = _finish(4, body, [ans])
    indeg_start = sum(1 for s in succ if s == start)
    return Example(4, h, toks, lab, {"n_terminals": n_term, "start_indeg": indeg_start})


def _gen_t4_fixed(rng: random.Random, h: int, n: int, m: int) -> Example:
    """v2 T4: exactly m distractor terminals for every h (so terminal counting carries no
    information about the answer).  Each distractor terminal ends a path of 2..3 vertices
    (in-degree >= 1, like the answer).  All remaining vertices are non-terminal: they form paths
    that end in a cycle or merge into a uniformly chosen vertex outside the path, possibly
    into the answer chain or into distractor paths."""
    assert n >= h + 1 + 2 * m + 1, (n, h, m)
    verts = list(range(n))
    rng.shuffle(verts)
    chain, rest = verts[: h + 1], verts[h + 1:]
    succ: list[int | None] = [None] * n
    for a, b in zip(chain, chain[1:]):
        succ[a] = b
    for _ in range(m):
        L = min(rng.randint(2, 3), len(rest) - (m - _ - 1) * 2 - 1)
        L = max(L, 2)
        path, rest = rest[:L], rest[L:]
        for a, b in zip(path, path[1:]):
            succ[a] = b
        succ[path[-1]] = None
    while rest:
        L = min(len(rest), rng.randint(1, 4))
        path, rest = rest[:L], rest[L:]
        for a, b in zip(path, path[1:]):
            succ[a] = b
        if rng.random() < 0.3:
            succ[path[-1]] = rng.choice(path)
        else:
            succ[path[-1]] = rng.choice([v for v in range(n) if v not in path and v != chain[0]])
    # merges must not create a path back into the start (keeps start's chain acyclic & unique)
    start = chain[0]
    ans = solve_t4(succ, start)
    assert ans == chain[-1], "chain must end at its terminal"
    body = []
    for v in range(n):
        body += [num(v), TERM if succ[v] is None else num(succ[v])]
    body += [START, num(start)]
    toks, lab = _finish(4, body, [ans])
    n_term = sum(1 for s_ in succ if s_ is None)
    return Example(4, h, toks, lab, {"n_terminals": n_term, "start_indeg": sum(1 for s_ in succ if s_ == start)})


GEN = {1: gen_t1, 2: gen_t2, 3: gen_t3, 4: gen_t4}


def example_hash(tokens) -> str:
    return hashlib.sha1(np.asarray(tokens, dtype=np.uint8).tobytes()).hexdigest()


def _rng(*parts) -> random.Random:
    h = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return random.Random(int.from_bytes(h[:8], "little"))


def generate_split(task: int, split: str, n: int, diffs, data_seed: int, exclude: set[str]) -> dict:
    """Deterministic, deduplicated split; difficulty cycles uniformly over `diffs`.
    Returns arrays: tokens uint8[n,80], labels int16[n,8], difficulty int8[n], meta list."""
    diffs = list(diffs)
    toks = np.zeros((n, SEQ_LEN), np.uint8)
    labs = np.zeros((n, N_QUERY), np.int16)
    diff = np.zeros(n, np.int8)
    metas, seen = [], set()
    rng = _rng(data_seed, task, split)
    i = attempts = 0
    while i < n:
        d = diffs[i % len(diffs)]
        ex = GEN[task](rng, d)
        attempts += 1
        if attempts > 50 * n + 1000:
            raise RuntimeError(f"cannot fill split {task}/{split}: space exhausted")
        hsh = example_hash(ex.tokens)
        if hsh in seen or hsh in exclude:
            continue
        seen.add(hsh)
        toks[i], labs[i], diff[i] = ex.tokens, ex.label, d
        metas.append(ex.meta)
        i += 1
    return {"tokens": toks, "labels": labs, "difficulty": diff, "meta": metas,
            "hashes": seen, "attempts": attempts}
