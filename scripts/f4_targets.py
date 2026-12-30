#!/usr/bin/env python3
"""F4 (V64) label targets (followons/F4_v64_value_pilot_spec.md §3 + addendum 1). Writes private lists (mode 600) to
/home/c/spongn/lvr_share/f4/:
  train_c{0..3}.jsonl  4,000 train-split theorems (seed 64), up to 4 per file, files outside the 245 p2_dev800 files;
                       cells c0,c1 -> parent ATOM-4p s1, c2,c3 -> s2 (whole files per cell)
  ood_c{4,5}.jsonl     dev theorems in files outside the 245 p2_dev800 files (c4 -> s1, c5 -> s2)
  split.json           file -> "train" | "val" | "cal" (70/10/20 by sha256(file), file-disjoint), for train targets
  ood_beta.jsonl       200 OOD theorems (seed 65) reserved for beta selection; the rest are the OOD AUC set
  --extra: the conditional pre-flight extension (spec §4): the NEXT 4,000 theorems in the same seed-64 file order,
           cells train_c6..c9 (c6,c7 -> s1; c8,c9 -> s2), split by the same file hash (split.json updated).
Aggregates to stdout only."""
import sys
import collections
import hashlib
import json
import random
from pathlib import Path

DS = Path("/tmp/lvr-spongn/mathlib_ds")
OUT = Path("/home/c/spongn/lvr_share/f4")


def wr(p, rows):
    with open(p, "w") as f:
        for r in rows:
            f.write(json.dumps({"file": r["file"], "decl_line": r["decl_line"]}) + "\n")
    p.chmod(0o600)


def main():
    OUT.mkdir(mode=0o700, exist_ok=True)
    panel_files = {d["file"] for d in map(json.loads, open(DS / "p2_dev800.jsonl"))}
    tr = [d for d in map(json.loads, open(DS / "train_theorems.jsonl")) if d["file"] not in panel_files]
    by = collections.defaultdict(list)
    for d in tr:
        by[d["file"]].append(d)
    rng = random.Random(64)
    files = sorted(by); rng.shuffle(files)
    extra = "--extra" in sys.argv
    picked, pf, skip = [], [], 0
    if extra:                                        # skip exactly the files used by the first 4,000
        n0 = 0
        for f in files:
            k = len(by[f][:4]); n0 += min(k, 4000 - n0) if n0 < 4000 else 0; skip += 1
            if n0 >= 4000:
                break
    for f in files[skip:]:
        k = by[f][:]; rng.shuffle(k); take = k[:4]
        if len(picked) + len(take) > 4000:
            take = take[:4000 - len(picked)]
        picked += take; pf.append(f)
        if len(picked) >= 4000:
            break
    split = json.loads((OUT / "split.json").read_text()) if extra else {}
    for f in pf:
        h = int(hashlib.sha256(f.encode()).hexdigest(), 16) % 100
        split[f] = "train" if h < 70 else ("val" if h < 80 else "cal")
    cells = [[], [], [], []]
    for i, f in enumerate(pf):                     # whole files per cell, round-robin
        cells[i % 4] += [d for d in picked if d["file"] == f]
    for i, c in enumerate(cells):
        wr(OUT / f"train_c{i + 6 if extra else i}.jsonl", c)
    if extra:
        (OUT / "split.json").write_text(json.dumps(split)); (OUT / "split.json").chmod(0o600)
        cnt = collections.Counter(split[d["file"]] for d in picked)
        print(json.dumps({"extra_targets": len(picked), "extra_files": len(pf), "cells": [len(c) for c in cells],
                          "split_theorems": cnt, "overlap_files_with_first": len(set(pf) & set(files[:skip]))}))
        return
    dv = [d for d in map(json.loads, open(DS / "dev_theorems.jsonl")) if d["file"] not in panel_files]
    dfiles = sorted({d["file"] for d in dv}); random.Random(66).shuffle(dfiles)
    c4 = [d for d in dv if dfiles.index(d["file"]) % 2 == 0]; c5 = [d for d in dv if dfiles.index(d["file"]) % 2 == 1]
    wr(OUT / "ood_c4.jsonl", c4); wr(OUT / "ood_c5.jsonl", c5)
    beta = random.Random(65).sample(dv, min(200, len(dv)))
    wr(OUT / "ood_beta.jsonl", beta)
    (OUT / "split.json").write_text(json.dumps(split)); (OUT / "split.json").chmod(0o600)
    cnt = collections.Counter(split[d["file"]] for d in picked)
    print(json.dumps({"train_targets": len(picked), "train_files": len(pf), "cells": [len(c) for c in cells],
                      "split_theorems": cnt, "split_files": collections.Counter(split.values()),
                      "ood_theorems": len(dv), "ood_files": len(dfiles), "ood_cells": [len(c4), len(c5)],
                      "ood_beta": len(beta), "excluded_panel_files": len(panel_files)}))


if __name__ == "__main__":
    main()
