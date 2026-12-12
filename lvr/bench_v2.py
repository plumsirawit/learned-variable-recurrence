"""LVR-Synth v2: easier, preregistered suite (owner-approved 2026-12-12) chosen from the
learnability probe (reports/diagnostics.md).  Same four task types and token layout as v1.

Training data are generated on the fly from a separate seed stream; any example whose token hash
appears in a frozen evaluation split is rejected.  Evaluation splits are frozen here (manifest
with sha256 of the arrays).  Test splits are opened only with LVR_OPEN_TEST=1.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
from pathlib import Path

import numpy as np

from . import data as D
from .resources import REPO, ROOT

VERSION = "lvr-synth-v2"
SEED = 20261212
N_EVAL = 2000                      # per task per split
STORE = ROOT / "bench" / VERSION
MANIFEST = REPO / "benchmarks" / "manifest_v2.json"

# task -> generator kwargs, IID / OOD difficulty ranges (inclusive), far-OOD range (T1 only),
# oracle depth multiplier, whether a per-iteration trace is defined
TASKS = {
    1: {"kw": {"n": 8}, "iid": (1, 4), "ood": (5, 8), "far": (9, 16), "dm": 1, "trace": True},
    2: {"kw": {"n": 8}, "iid": (1, 4), "ood": (5, 8), "far": None, "dm": 1, "trace": True},
    3: {"kw": {"p": 7}, "iid": (1, 2), "ood": (3, 3), "far": None, "dm": 2, "trace": False},
    4: {"kw": {"n": 16, "fixed_terms": 3}, "iid": (1, 4), "ood": (5, 8), "far": None, "dm": 1, "trace": True},
}
SPLITS = ["dev_iid", "dev_ood", "dev_far", "test_iid", "test_ood", "test_far"]


def _rng_range(split, t):
    c = TASKS[t]
    kind = split.split("_")[1]
    r = c[kind] if kind != "far" else c["far"]
    return None if r is None else range(r[0], r[1] + 1)


def gen(rng: random.Random, task: int, diff: int) -> D.Example:
    return D.GEN[task](rng, diff, **TASKS[task]["kw"])


def thash(tokens) -> str:
    return hashlib.sha1(np.asarray(tokens, dtype=np.uint8).tobytes()).hexdigest()


def freeze(write: bool = True) -> dict:
    """Generate all evaluation splits (balanced over difficulty, deduplicated across splits)."""
    STORE.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    excl: set[str] = set()          # hashes training must avoid (large-space cells only)
    cell_h: dict[str, set] = {}
    small: set[str] = set()         # (task, difficulty) cells whose example space is too small to dedupe
    man = {"version": VERSION, "seed": SEED, "n_eval": N_EVAL, "tasks": {str(k): {kk: (list(v) if isinstance(v, tuple) else v)
           for kk, v in c.items()} for k, c in TASKS.items()}, "splits": {}}
    for si, split in enumerate(SPLITS):
        for t in TASKS:
            diffs = _rng_range(split, t)
            if diffs is None:
                continue
            rng = random.Random(SEED * 100 + si * 10 + t)
            toks, labs, dif = [], [], []
            per = N_EVAL // len(diffs)
            for d in diffs:
                got, rej = 0, 0
                cell = f"t{t}_d{d}"
                while got < per:
                    e = gen(rng, t, d)
                    h = thash(e.tokens)
                    if h in seen and cell not in small:
                        rej += 1
                        if rej > 2000:          # tiny space (e.g. T3 depth 1 has 147 expressions)
                            small.add(cell)
                            excl.difference_update(cell_h.get(cell, ()))
                        continue
                    rej = 0
                    seen.add(h); toks.append(e.tokens); labs.append(e.label); dif.append(d); got += 1
                    if cell not in small:
                        excl.add(h); cell_h.setdefault(cell, set()).add(h)
            arr = {"tokens": np.array(toks, np.uint8), "labels": np.array(labs, np.int16), "difficulty": np.array(dif, np.int16)}
            f = STORE / f"{split}_t{t}.npz"
            if write:
                np.savez(f, **arr)
            sha = hashlib.sha256(b"".join(arr[k].tobytes() for k in ("tokens", "labels", "difficulty"))).hexdigest()
            man["splits"][f"{split}_t{t}"] = {"n": len(toks), "sha256": sha}
    # cells marked small mid-way may have contributed hashes to excl before being marked; drop them
    man["small_space_cells"] = sorted(small)
    if write:
        MANIFEST.write_text(json.dumps(man, indent=1))
        (STORE / "eval_hashes.txt").write_text("\n".join(sorted(excl)))
    return man


def load(split: str, task: int) -> dict:
    if split.startswith("test") and os.environ.get("LVR_OPEN_TEST") != "1":
        raise PermissionError("v2 test splits are sealed (set LVR_OPEN_TEST=1 for final evaluation)")
    f = STORE / f"{split}_t{task}.npz"
    if not f.exists():
        regen = freeze(write=True)
        assert regen["splits"] == json.loads(MANIFEST.read_text())["splits"]
    a = dict(np.load(f))
    sha = hashlib.sha256(b"".join(a[k].tobytes() for k in ("tokens", "labels", "difficulty"))).hexdigest()
    assert sha == json.loads(MANIFEST.read_text())["splits"][f"{split}_t{task}"]["sha256"], f"hash mismatch {f}"
    return a


def eval_hashes() -> set[str]:
    f = STORE / "eval_hashes.txt"
    if not f.exists():
        freeze(write=True)
    return set(f.read_text().split())


def trace_labels(tokens: np.ndarray, task: int, k: int) -> np.ndarray:
    """Per-iteration targets [B, k, 8] (IGNORE elsewhere).  T1: vertex after t hops;
    T2: array after t letters; T4: vertex after t hops, absorbing at a terminal."""
    B = len(tokens)
    out = np.full((B, k, D.N_QUERY), D.IGNORE, np.int64)
    kw = TASKS[task]["kw"]
    for b in range(B):
        t = tokens[b].tolist()
        if task in (1, 4):
            n = kw["n"]
            succ = [None if t[2 + 2 * v] == D.TERM else t[2 + 2 * v] - D.NUM0 for v in range(n)]
            v = t[1 + 2 * n + 1] - D.NUM0
            for i in range(k):
                if succ[v] is not None:
                    v = succ[v]
                out[b, i, 0] = v
        elif task == 2:
            n = kw["n"]
            arr = [t[1 + j] - D.NUM0 for j in range(n)]
            word = [c for c in t[1 + n + 1:1 + n + 1 + D.MAX_WORD] if c in (D.ALPHA, D.BETA)]
            for i in range(min(k, len(word))):
                arr = D.apply_word(arr, "a" if word[i] == D.ALPHA else "b")
                out[b, i, :n] = arr
        else:
            raise ValueError("no trace for task %d" % task)
    return out
