"""Programme S stage 2: macro-composition rewriting environment (synthetic; exact, CPU-side).

Base system: the v2-D2 equational rewriting of the positive braid monoid (lvr/bench_v2d2.py), here B+_5
(generators 1..4). Primitive action a = 2p + type: type 0 commutes positions p, p+1 (|x - y| >= 2); type 1 is the
braid move x y x -> y x y at p..p+2 (|x - y| == 1). Every primitive is checked by bench_v2d2.apply.

Procedure library: K = 6 named macros, each a fixed sequence of primitives at offsets relative to an anchor p
(chosen before any training: geodesic on >= 90 % of applications, applicable on >= 20 % of random length-12 words,
lengths 2-4, three containing a braid move; see stage2_addendum.md).

Instance: random word u (length n), macro sequence m_1..m_k, each applied at a uniformly random legal anchor of the
current word; t = the final word. The expanded primitive path u = w_0 -> ... -> w_L = t must visit distinct words.

Proof state: current word `cur` and a goal stack (bottom = t). A goal closes automatically when cur equals it (as a
Lean goal closes when proved). Actions: PRIM a (applied, illegal = failure) and SUBGOAL w (a stated intermediate
word, pushed onto the stack: proved first, then the proof continues from w). Success = the stack empties within the
call budget. Every accepted proof is a sequence of checked primitive rewrites from u to t.

Supervision (one decision = (cur, goal, type, action, word)):
  s0      flat primitive path, goal t throughout.
  s1      at each macro boundary b_i (i < k) the decision SUBGOAL(w_{b_i}) at (w_{b_{i-1}}, t), then the segment's
          primitives with goal w_{b_i}; the last segment has goal t.
  s1sh    as s1 but the k - 1 cut points are drawn uniformly without replacement from 1..L-1 (true intermediate
          words at random places): same number of stated words, structure removed."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr import bench_v2d2 as B  # noqa: E402

G = 4                                   # generators 1..G  (B+_5)
MACROS = [                              # (offset, type) sequences; names m0..m5
    ((0, 0), (1, 0)),                   # m0  carry a letter 2 right (2 commutations)
    ((0, 0), (1, 0), (2, 0)),           # m1  carry a letter 3 right
    ((0, 0), (1, 1)),                   # m2  commute, then braid
    ((0, 1), (2, 0)),                   # m3  braid, then commute
    ((0, 0), (3, 0), (2, 0), (1, 0)),   # m4  4-step commutation shuffle
    ((0, 1), (1, 1)),                   # m5  two overlapping braids
]
K = len(MACROS)
NMIN, NMAX = 10, 14
PAIR_SEED = 20261229


def train_pairs():
    """18 of the 36 ordered pairs (i, j) (i first), each macro >= 2 times first and >= 2 times second; fixed seed."""
    allp = [(i, j) for i in range(K) for j in range(K)]
    rng = random.Random(PAIR_SEED)
    while True:
        S = sorted(rng.sample(allp, 18))
        if all(sum(p[0] == m for p in S) >= 2 and sum(p[1] == m for p in S) >= 2 for m in range(K)):
            return S


TRAIN_PAIRS = train_pairs()
UNSEEN_PAIRS = [(i, j) for i in range(K) for j in range(K) if (i, j) not in TRAIN_PAIRS]


def run_macro(w, p, mac):
    """(actions, words) of macro mac anchored at p, or None if any primitive is illegal."""
    acts, words, v = [], [], w
    for o, ty in mac:
        a = 2 * (p + o) + ty
        nv = B.apply(v, a)
        if nv is None:
            return None
        acts.append(a); words.append(nv); v = nv
    return acts, words


def anchors(w, mac):
    out = []
    for p in range(len(w)):
        r = run_macro(w, p, mac)
        if r is not None and r[1][-1] != w:
            out.append((p, r))
    return out


def gen_instance(rng, seq, n, tries=200):
    """dict(u, t, seq, anchors, acts, words, bounds) or None. words[j] = w_{j+1}; bounds = cumulative lengths."""
    for _ in range(tries):
        u = B.rand_word(rng, n, G + 1)
        cur, acts, words, bounds, ps, seen = u, [], [], [], [], {u}
        ok = True
        for m in seq:
            cand = anchors(cur, MACROS[m])
            if not cand:
                ok = False; break
            p, (a, ws) = rng.choice(cand)
            if any(x in seen for x in ws):
                ok = False; break
            seen.update(ws); acts += a; words += ws; ps.append(p); cur = ws[-1]
            bounds.append(len(acts))
        if ok:
            return {"u": u, "t": cur, "seq": list(seq), "anchors": ps, "acts": acts, "words": words,
                    "bounds": bounds}
    return None


def word_at(inst, j):
    return inst["u"] if j == 0 else inst["words"][j - 1]


def decisions(inst, sup, rng=None):
    """[(cur, goal, type, action, word)]: type 0 = PRIM (action = primitive index), 1 = SUBGOAL (word = stated)."""
    L, k = len(inst["acts"]), len(inst["seq"])
    if sup == "s0" or k == 1:
        cuts = []
    elif sup == "s1":
        cuts = inst["bounds"][:-1]
    elif sup == "s1sh":
        cuts = sorted(rng.sample(range(1, L), k - 1))
    else:
        raise ValueError(sup)
    t, out, start = inst["t"], [], 0
    for c in cuts + [L]:
        goal = word_at(inst, c)
        if c != L:
            out.append((word_at(inst, start), t, 1, -1, goal))
        for j in range(start, c):
            out.append((word_at(inst, j), goal if c != L else t, 0, inst["acts"][j], None))
        start = c
    return out


def budget(inst):
    return 2 * len(inst["acts"]) + 2 * len(inst["seq"]) + 4


class Episode:
    """Proof state for one instance. step(type, action, word) -> None while running, True/False when finished."""

    def __init__(self, inst, max_depth=8):
        self.inst, self.cur, self.stack = inst, inst["u"], [inst["t"]]
        self.calls, self.max_calls, self.max_depth = 0, budget(inst), max_depth
        self.n_sub, self.n_prim, self.result = 0, 0, None
        self.subs = []

    def step(self, ty, a, w):
        self.calls += 1
        if ty == 0:
            v = B.apply(self.cur, a)
            self.n_prim += 1
            if v is None:
                self.result = False; return False
            self.cur = v
            while self.stack and self.cur == self.stack[-1]:
                self.stack.pop()
            if not self.stack:
                self.result = True; return True
        else:
            self.n_sub += 1
            w = tuple(w)
            self.subs.append(w)
            if w != self.cur:
                if len(self.stack) >= self.max_depth:
                    self.result = False; return False
                self.stack.append(w)
        if self.calls >= self.max_calls:
            self.result = False; return False
        return None


def eval_sets(seed, n_per):
    """{category: [instances]}: k1 (all macros), k2seen, k2unseen, k3..k6. Fixed by seed."""
    rng = random.Random(seed)
    cats = {}

    def fill(name, seq_fn):
        items = []
        while len(items) < n_per:
            n = rng.randint(NMIN, NMAX)
            x = gen_instance(rng, seq_fn(), n)
            if x is not None:
                items.append(x)
        cats[name] = items
    fill("k1", lambda: [rng.randrange(K)])
    fill("k2seen", lambda: list(rng.choice(TRAIN_PAIRS)))
    fill("k2unseen", lambda: list(rng.choice(UNSEEN_PAIRS)))
    for k in range(3, 7):
        fill(f"k{k}", lambda k=k: [rng.randrange(K) for _ in range(k)])
    return cats


def train_pool(seed, n_inst):
    """Training instances: half k = 1 (uniform macro), half k = 2 (uniform train pair); n uniform in NMIN..NMAX."""
    rng = random.Random(seed)
    out = []
    while len(out) < n_inst:
        n = rng.randint(NMIN, NMAX)
        seq = [rng.randrange(K)] if rng.random() < 0.5 else list(rng.choice(TRAIN_PAIRS))
        x = gen_instance(rng, seq, n)
        if x is not None:
            out.append(x)
    return out


def self_check():
    rng = random.Random(0)
    assert len(TRAIN_PAIRS) == 18 and len(UNSEEN_PAIRS) == 18
    for _ in range(300):
        k = rng.randint(1, 6)
        x = gen_instance(rng, [rng.randrange(K) for _ in range(k)], rng.randint(NMIN, NMAX))
        if x is None:
            continue
        v = x["u"]                                     # the expanded path replays to t through checked moves
        for a in x["acts"]:
            v = B.apply(v, a)
            assert v is not None
        assert v == x["t"] and x["bounds"][-1] == len(x["acts"])
        for sup in ("s0", "s1", "s1sh"):               # replaying each supervision as an episode succeeds
            ds = decisions(x, sup, random.Random(1))
            ep = Episode(x)
            for cur, goal, ty, a, w in ds:
                assert ep.cur == cur and ep.stack[-1] == goal, (sup, cur, goal)
                r = ep.step(ty, a, w)
            assert r is True and ep.calls == len(ds) <= budget(x)
            nsub = sum(d[2] for d in ds)
            assert nsub == (0 if sup == "s0" else k - 1)
    ep = Episode(x)                                    # an illegal primitive fails
    bad = next(a for a in range(2 * len(x["u"])) if B.apply(x["u"], a) is None)
    assert ep.step(0, bad, None) is False
    return True


if __name__ == "__main__":
    import time
    print("self_check", self_check(), "train pairs", TRAIN_PAIRS)
    t0 = time.time(); P = train_pool(1, 2000); dt = time.time() - t0
    print(f"pool 2000 in {dt:.2f}s; mean L k1 {sum(len(x['acts']) for x in P if len(x['seq'])==1)/max(1,sum(len(x['seq'])==1 for x in P)):.2f}")
    t0 = time.time(); E = eval_sets(7, 100); dt = time.time() - t0
    for c, v in E.items():
        print(c, len(v), "mean L", round(sum(len(x["acts"]) for x in v) / len(v), 2))
    print(f"eval sets in {dt:.2f}s")
