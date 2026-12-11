"""Benchmark freezing and loading.  Arrays live in $LVR_STORE/bench/<version>/ (regenerable,
not versioned); benchmarks/manifest.json (versioned) pins seeds, counts and sha256 hashes.
Loading verifies hashes and regenerates deterministically if arrays are missing."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from . import data as D
from .resources import REPO, ROOT

VERSION = "lvr-synth-v1"
DATA_SEED = 20261211
SIZES = {"test_iid": 4096, "test_ood": 4096, "dev_iid": 2048, "dev_ood": 2048, "train": 250_000}
ORDER = ["test_iid", "test_ood", "dev_iid", "dev_ood", "train"]
MANIFEST = REPO / "benchmarks" / "manifest.json"
STORE = ROOT / "bench" / VERSION


def _diffs(task: int, split: str):
    iid, ood = D.DIFFICULTY[task]
    return ood if split.endswith("ood") else iid


def _sha(arrs: dict) -> str:
    h = hashlib.sha256()
    for k in ("tokens", "labels", "difficulty"):
        h.update(np.ascontiguousarray(arrs[k]).tobytes())
    return h.hexdigest()


def generate_all(store: Path = STORE) -> dict:
    store.mkdir(parents=True, exist_ok=True)
    info = {}
    for t in D.TASKS:
        exclude: set[str] = set()
        for split in ORDER:
            s = D.generate_split(t, split, SIZES[split], _diffs(t, split), DATA_SEED, exclude)
            exclude |= s["hashes"]
            np.savez(store / f"T{t}_{split}.npz", tokens=s["tokens"], labels=s["labels"],
                     difficulty=s["difficulty"])
            meta_path = store / f"T{t}_{split}_meta.json"
            if not split.startswith("train"):
                meta_path.write_text(json.dumps(s["meta"]))
            info[f"T{t}_{split}"] = {"n": SIZES[split], "sha256": _sha(s), "attempts": s["attempts"]}
    return info


def freeze() -> dict:
    if MANIFEST.exists():
        raise SystemExit(f"{MANIFEST} exists: benchmark already frozen; refusing to overwrite")
    info = generate_all()
    man = {"version": VERSION, "data_seed": DATA_SEED, "sizes": SIZES, "order": ORDER,
           "seq_len": D.SEQ_LEN, "vocab_size": D.VOCAB_SIZE, "num_classes": D.NUM_CLASSES,
           "difficulty": {t: [list(a), list(b)] for t, (a, b) in D.DIFFICULTY.items()},
           "generator_sha256": hashlib.sha256(Path(D.__file__).read_bytes()).hexdigest(),
           "splits": info}
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(man, indent=1))
    return man


def load(split: str, tasks=D.TASKS, verify: bool = True) -> dict:
    """Return dict task -> {tokens, labels, difficulty} (numpy).  Test splits require
    LVR_OPEN_TEST=1 in the environment (procedural holdout)."""
    import os
    if split.startswith("test") and os.environ.get("LVR_OPEN_TEST") != "1":
        raise PermissionError("locked test split: set LVR_OPEN_TEST=1 only for final evaluation")
    man = json.loads(MANIFEST.read_text())
    out = {}
    for t in tasks:
        key = f"T{t}_{split}"
        path = STORE / f"{key}.npz"
        if not path.exists():
            generate_all()
        arr = dict(np.load(path))
        if verify and _sha(arr) != man["splits"][key]["sha256"]:
            raise RuntimeError(f"hash mismatch for {key}")
        out[t] = arr
    return out


def load_meta(split: str, task: int) -> list:
    return json.loads((STORE / f"T{task}_{split}_meta.json").read_text())
