#!/usr/bin/env python3
"""Micro-strategy feasibility on Mathlib traces (train split for mining, dev split for evaluation).

A proof = the ordered tactic records of one declaration (file, decl, decl_line). A token = the tactic head
(arguments abstracted), suffixed with the record's class (atomic / auto / ...). BPE over tokens on train, applied
to dev. Reported: proof-length distribution, decisions per step, share of steps inside macros, and run structure
(the same head repeated >= 3 times in a row, i.e. loop-like). Also restricted to atomic-only proofs.
CPU only. Usage: macro_mine_mathlib.py [merges]
"""
import collections
import gzip
import json
import sys

DS = "/tmp/lvr-spongn/mathlib_ds"


def proofs(split):
    by = collections.OrderedDict()
    for line in gzip.open(f"{DS}/{split}.jsonl.gz", "rt"):
        r = json.loads(line)
        by.setdefault((r["file"], r["decl"], r["decl_line"]), []).append((r["head"], r.get("cls", "?")))
    return list(by.values())


def bpe(corpus, nm, minc=50):
    corpus = [[(x,) for x in s] for s in corpus]
    merges = []
    for _ in range(nm):
        cnt = collections.Counter()
        for s in corpus:
            cnt.update(zip(s, s[1:]))
        if not cnt:
            break
        (a, b), c = cnt.most_common(1)[0]
        if c < minc:
            break
        merges.append((a, b))
        corpus = [apply1(s, a, b) for s in corpus]
    return merges


def apply1(s, a, b):
    i, out = 0, []
    while i < len(s):
        if i + 1 < len(s) and s[i] == a and s[i + 1] == b:
            out.append(a + b); i += 2
        else:
            out.append(s[i]); i += 1
    return out


def seg(s, merges):
    s = [(x,) for x in s]
    for a, b in merges:
        s = apply1(s, a, b)
    return s


def stats(ps, merges):
    steps = sum(len(p) for p in ps)
    segs = [seg(p, merges) for p in ps]
    dec = sum(len(s) for s in segs)
    inm = sum(len(x) for s in segs for x in s if len(x) > 1)
    runs = 0
    for p in ps:
        i = 0
        while i < len(p):
            j = i
            while j < len(p) and p[j] == p[i]:
                j += 1
            if j - i >= 3:
                runs += j - i
            i = j
    L = sorted(len(p) for p in ps)
    return {"proofs": len(ps), "steps": steps, "len_median": L[len(L) // 2], "len_p90": L[int(.9 * len(L))],
            "decisions_per_step": round(dec / max(steps, 1), 3), "frac_steps_in_macros": round(inm / max(steps, 1), 3),
            "frac_steps_in_runs3": round(runs / max(steps, 1), 3)}


def main():
    nm = int(sys.argv[1]) if len(sys.argv) > 1 else 64
    tr, dv = proofs("train"), proofs("dev")
    tok = lambda ps: [[f"{h}|{c}" for h, c in p] for p in ps]
    res = {}
    m = bpe(tok(tr), nm)
    res["all"] = {"train": stats(tok(tr), m), "dev": stats(tok(dv), m)}
    atr = [p for p in tr if all(c == "atomic" for _, c in p)]
    adv = [p for p in dv if all(c == "atomic" for _, c in p)]
    ma = bpe(tok(atr), nm)
    res["atomic_only"] = {"train": stats(tok(atr), ma), "dev": stats(tok(adv), ma)}
    lib = collections.Counter(x for p in tok(dv) for x in seg(p, m) if len(x) > 1)
    res["top_macros_dev"] = [(" ; ".join(x), c) for x, c in lib.most_common(15)]
    res["top_heads_train"] = collections.Counter(h for p in tr for h, _ in p).most_common(15)
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
