#!/usr/bin/env python3
"""Micro-strategy feasibility (AC domain): do BFS-optimal proofs contain reusable multi-step patterns?

A proof is a sequence of atomic steps (path, lemma). Step i > 0 is written relative to step i-1 as
(lemma, up, down): go `up` levels from the previous node, then follow `down` ('l'/'r'). The first step of a macro
is anchored by the policy's pointer, so a macro = (lemma0, [(lemma, up, down), ...]).
BPE-style compression: repeatedly merge the most frequent adjacent pair of segments, on traces from the training
distribution (n 4-6, d 1-6). Report how much the library shortens traces in the training distribution and in the
harder eval cells (n 7-10), and how much of it is loops (the same relative step repeated).
CPU only. Usage: macro_mine_ac.py [n_train_problems] [merges]
"""
import collections
import json
import random
import sys

sys.path.insert(0, ".")
from lvr import prover_ac as A  # noqa: E402


def opt_trace(u, t, dist, rng):
    """One BFS-optimal proof u -> t, random tie-breaking; dist = BFS distances from t."""
    steps = []
    while u != t:
        a, v = rng.choice(A.optimal(u, dist))
        steps.append(a)
        u = v
    return steps


def rel(prev, cur):
    i = 0
    while i < min(len(prev), len(cur)) and prev[i] == cur[i]:
        i += 1
    return len(prev) - i, cur[i:]


def tokens(steps):
    out = []
    for j, (p, k) in enumerate(steps):
        out.append((k,) if j == 0 else (k,) + rel(steps[j - 1][0], p))
    return out


def segment(seq, merges):
    seq = [(x,) for x in seq]
    for a, b in merges:
        i, out = 0, []
        while i < len(seq):
            if i + 1 < len(seq) and seq[i] == a and seq[i + 1] == b:
                out.append(a + b); i += 2
            else:
                out.append(seq[i]); i += 1
        seq = out
    return seq


def traces(rng, cells, per):
    out = []
    for n, d in cells:
        c = 0
        while c < per:
            s = A.sample_pair(rng, n, d)
            if s is None:
                continue
            u, t, _ = s
            dist = A.bfs(t, d + 1)
            out.append(((n, d), tokens(opt_trace(u, t, dist, rng))))
            c += 1
    return out


def main():
    ntr = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
    nm = int(sys.argv[2]) if len(sys.argv) > 2 else 32
    rng = random.Random(20261217)
    train = traces(rng, [(n, d) for n in (4, 5, 6) for d in range(2, 7)], ntr // 15)
    corpus = [[(x,) for x in tr] for _, tr in train]
    merges = []
    for _ in range(nm):
        cnt = collections.Counter()
        for seq in corpus:
            for a, b in zip(seq, seq[1:]):
                cnt[(a, b)] += 1
        if not cnt:
            break
        (a, b), c = cnt.most_common(1)[0]
        if c < 20:
            break
        merges.append((a, b))
        new = []
        for seq in corpus:
            i, out = 0, []
            while i < len(seq):
                if i + 1 < len(seq) and seq[i] == a and seq[i + 1] == b:
                    out.append(a + b); i += 2
                else:
                    out.append(seq[i]); i += 1
            new.append(out)
        corpus = new
    lib = collections.Counter(s for seq in corpus for s in seq if len(s) > 1)
    res = {"n_train": len(train), "merges": len(merges)}

    def stats(trs):
        steps = sum(len(tr) for _, tr in trs)
        segs = [segment(tr, merges) for _, tr in trs]
        dec = sum(len(s) for s in segs)
        used = sum(len(x) for s in segs for x in s if len(x) > 1)
        return {"steps": steps, "decisions": dec, "decisions_per_step": round(dec / steps, 3),
                "frac_steps_in_macros": round(used / steps, 3)}
    res["train"] = stats(train)
    test = traces(random.Random(7), [(7, 4), (7, 6), (8, 4), (8, 6), (10, 4)], 200)
    res["test_n7plus"] = stats(test)
    # loops: a macro whose relative steps are all identical
    loops = [s for s in lib if len(s) >= 3 and len(set(s[1:])) == 1]
    res["n_macros_used"] = len(lib)
    res["n_loop_like"] = len(loops)
    names = {0: "comm", 1: "assocR", 2: "assocL"}

    def show(s):
        return " ; ".join(names[x[0]] + ("" if len(x) == 1 else f"@up{x[1]}/{x[2] or '.'}") for x in s)
    res["top_macros"] = [(show(s), c) for s, c in lib.most_common(12)]
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
