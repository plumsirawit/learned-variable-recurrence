#!/usr/bin/env python3
"""P1 search targets from the train and dev splits (reports/prover/p1_protocol.md).

Writes /tmp/lvr-spongn/mathlib_ds/{train,dev}_theorems.jsonl with the same fields and the same selection as
test_theorems.jsonl (scripts/mathlib_dataset.py): first tactic of a theorem/lemma declaration.
Dev targets get the same leakage filter as test (exact normalised goal match or token Jaccard >= 0.9 against
any train goal); flagged ones go to dev_flagged.jsonl. Train targets are in-split by construction: no filter,
and the protocol states that the policy has seen their human proofs.
Does not touch existing files of mathlib_dataset.py."""
import collections
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathlib_dataset import OUT, norm  # noqa: E402


def recs(sp):
    for l in gzip.open(OUT / f"{sp}.jsonl.gz", "rt"):
        yield json.loads(l)


def item(r):
    return {"file": r["file"], "decl": r["decl"], "decl_line": r["decl_line"], "goal": r["goal"]}


def main():
    train_norm = set()
    train_thms = []
    for r in recs("train"):
        train_norm.add(norm(r["goal"]))
        if r["first"] and r["decl_kind"] in ("theorem", "lemma"):
            train_thms.append(item(r))
    train_list = list(train_norm); toks = []; df = collections.Counter(); inv = collections.defaultdict(list)
    for g in train_list:
        s = set(g.split()); toks.append(s); df.update(s)
    for i, s in enumerate(toks):
        for t in sorted(s, key=lambda t: df[t])[:3]:
            inv[t].append(i)
    dev, flagged = [], []
    for r in recs("dev"):
        if not r["first"] or r["decl_kind"] not in ("theorem", "lemma"):
            continue
        g = norm(r["goal"]); s = set(g.split()); why = None
        if g in train_norm:
            why = "exact"
        else:
            cand = set()
            for t in sorted(s, key=lambda t: df.get(t, 0))[:3]:
                cand.update(inv.get(t, ()))
            for i in cand:
                if len(s & toks[i]) / max(1, len(s | toks[i])) >= 0.9:
                    why = "jaccard>=0.9"; break
        (flagged if why else dev).append(dict(item(r), why=why) if why else item(r))
    for name, L in (("train_theorems", train_thms), ("dev_theorems", dev), ("dev_flagged", flagged)):
        with open(OUT / f"{name}.jsonl", "w") as f:
            for t in L:
                f.write(json.dumps(t) + "\n")
    a = {"train_theorems": len(train_thms), "train_files": len({t["file"] for t in train_thms}),
         "dev_theorems": len(dev), "dev_files": len({t["file"] for t in dev}),
         "dev_flagged": dict(collections.Counter(t["why"] for t in flagged))}
    (OUT / "audit_p1_lists.json").write_text(json.dumps(a, indent=1))
    print(json.dumps(a, indent=1))


if __name__ == "__main__":
    main()
