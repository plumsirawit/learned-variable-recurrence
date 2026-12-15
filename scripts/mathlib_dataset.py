#!/usr/bin/env python3
"""Stage-3 data: (goal, tactic) dataset from the Mathlib traces, file-level split, and leakage audit.

Input: /tmp/lvr-spongn/traces/*.json.gz (scripts/trace_mathlib.py). Output: /tmp/lvr-spongn/mathlib_ds/
  {train,dev,test}.jsonl.gz  - one record per tactic step: file, decl, decl_kind, first, goal, tactic, head, cls
  test_theorems.jsonl        - test declarations with their initial goal (the proof-search targets)
  audit.json                 - split sizes, class mix, leakage statistics
Split: sha1(module path) mod 100 -> train < 90 <= dev < 95 <= test (frozen by this rule; no tuning).
Tactic classes: atomic / automation / other (lists below, as in reports/prover/stage3_data_plan.md).
Leakage audit of test theorem initial goals against ALL train goals (any step):
  exact match after normalisation (whitespace, hygienic suffixes, instance names), and token-set Jaccard >= 0.9.
Flagged test theorems are listed and excluded from test_theorems.jsonl (kept in test.jsonl for transparency).
Usage: mathlib_dataset.py [--procs 32]"""
import argparse
import collections
import glob
import gzip
import hashlib
import json
import multiprocessing as mp
import re
from pathlib import Path

TR = Path("/tmp/lvr-spongn/traces")
OUT = Path("/tmp/lvr-spongn/mathlib_ds")
ATOMIC = {"rw", "rewrite", "rwa", "exact", "apply", "intro", "intros", "refine", "constructor", "cases", "rcases",
          "obtain", "use", "exists", "induction", "rintro", "left", "right", "exfalso", "specialize", "have", "show",
          "calc", "unfold", "change", "symm", "subst", "ext", "funext", "congr", "by_contra", "contradiction",
          "assumption", "rfl", "trivial", "exact_mod_cast", "by_cases", "suffices", "refine'", "nth_rw", "nth_rewrite",
          "apply_fun", "trans", "constructorm", "injection", "generalize", "set", "let", "replace", "clear", "rename_i",
          "split", "split_ifs", "simp_rw"}
AUTO = {"simp", "simpa", "ring", "ring_nf", "omega", "linarith", "nlinarith", "positivity", "aesop", "norm_num",
        "decide", "tauto", "field_simp", "gcongr", "abel", "polyrith", "push_cast", "norm_cast", "simp_all", "dsimp",
        "bound", "fun_prop", "measurability", "continuity", "grind", "lia", "exact?", "apply?", "simp?", "infer_instance",
        "inferInstance", "fin_cases", "interval_cases", "module", "noncomm_ring", "linear_combination", "nlinarith!",
        "norm_num1", "abel_nf", "group", "ac_rfl", "cc", "itauto", "zify", "qify", "lift", "mono", "compute_degree",
        "monotonicity", "fun_prop", "slim_check", "plausible"}
HEAD = re.compile(r"[\s\[(<;:]")
HYG = re.compile(r"✝\d*")


def head_of(tac):
    t = tac.strip()
    return HEAD.split(t, 1)[0] if t else ""


def cls_of(h):
    return "atomic" if h in ATOMIC else "automation" if h in AUTO else "other"


def norm(goal):
    g = HYG.sub("", goal)
    g = re.sub(r"\binst\w*", "inst", g)
    return " ".join(g.split())


def split_of(rel):
    v = int(hashlib.sha1(rel.encode()).hexdigest(), 16) % 100
    return "train" if v < 90 else "dev" if v < 95 else "test"


def load(f):
    d = json.load(gzip.open(f, "rt"))
    rel = d["file"]; sp = split_of(rel); out = []
    for t in d["tactics"]:
        h = head_of(t["tactic"])
        out.append({"file": rel, "decl": t["decl"], "decl_kind": t["decl_kind"], "decl_line": t["decl_line"],
                    "first": t["first"], "goal": t["goals"], "tactic": t["tactic"], "head": h, "cls": cls_of(h)})
    return sp, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=32)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(glob.glob(str(TR / "*.json.gz")))
    recs = collections.defaultdict(list)
    with mp.Pool(a.procs) as p:
        for sp, out in p.imap_unordered(load, files, chunksize=16):
            recs[sp] += out
    audit = {"files": {}, "steps": {}, "cls": {}}
    for sp in ("train", "dev", "test"):
        audit["files"][sp] = len({r["file"] for r in recs[sp]})
        audit["steps"][sp] = len(recs[sp])
        audit["cls"][sp] = dict(collections.Counter(r["cls"] for r in recs[sp]))
        with gzip.open(OUT / f"{sp}.jsonl.gz", "wt") as f:
            for r in recs[sp]:
                f.write(json.dumps(r) + "\n")
    # ---- leakage audit: test theorem initial goals vs all train goals
    train_norm = set(); inv = collections.defaultdict(list); toks = []
    for r in recs["train"]:
        g = norm(r["goal"]); train_norm.add(g)
    train_list = list(train_norm)
    df = collections.Counter()
    for g in train_list:
        s = set(g.split()); toks.append(s); df.update(s)
    for i, s in enumerate(toks):
        for t in sorted(s, key=lambda t: df[t])[:3]:      # index by the 3 rarest tokens
            inv[t].append(i)
    thms, flagged = [], []
    for r in recs["test"]:
        if not r["first"] or r["decl_kind"] not in ("theorem", "lemma"):
            continue
        g = norm(r["goal"]); s = set(g.split())
        why = None
        if g in train_norm:
            why = "exact"
        else:
            cand = set()
            for t in sorted(s, key=lambda t: df.get(t, 0))[:3]:
                cand.update(inv.get(t, ()))
            for i in cand:
                u = toks[i]
                if len(s & u) / max(1, len(s | u)) >= 0.9:
                    why = "jaccard>=0.9"; break
        item = {"file": r["file"], "decl": r["decl"], "decl_line": r["decl_line"], "goal": r["goal"]}
        (flagged if why else thms).append(dict(item, why=why) if why else item)
    with open(OUT / "test_theorems.jsonl", "w") as f:
        for t in thms:
            f.write(json.dumps(t) + "\n")
    with open(OUT / "test_flagged.jsonl", "w") as f:
        for t in flagged:
            f.write(json.dumps(t) + "\n")
    audit["test_theorems"] = len(thms)
    audit["test_flagged"] = dict(collections.Counter(t["why"] for t in flagged))
    audit["split_rule"] = "sha1(module path) % 100: <90 train, <95 dev, else test"
    (OUT / "audit.json").write_text(json.dumps(audit, indent=1))
    print(json.dumps(audit, indent=1))


if __name__ == "__main__":
    main()
