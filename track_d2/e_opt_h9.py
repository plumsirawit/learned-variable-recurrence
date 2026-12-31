"""Synthetic-only H9 sensitivity check. No protected files, live comparisons or grants."""
from collections import Counter
from io import BytesIO
import json
from math import sqrt
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

from .cpu_budget import reserve
from .custody import compare
from .custody.features import encode, features
from .e_opt import OUT, measure, STAGES
from .guard import ROOT
from .native87 import guard, sha
from .shards import require


def control(i):
    def tokens(tag, n=10):
        return [f"{tag}_{i}_{k}" for k in range(n)]

    def typ(tag):
        def symbol(s):
            return ["const", [None, f"{s}_{i}"], []]
        return [0, ["app", symbol("predicate" + tag), symbol("argument" + tag)]]

    prefix = tokens("section", 40)
    body = tokens("body")
    reference = features(prefix + body, typ("base"))
    distinct = tokens("distinct")
    # Identity grouping is independent of representation and of both comparison runs.
    probes = [
        (prefix + body, 0, typ("base"), 0),
        (tokens("rename"), 0, typ("base"), 0),
        (tokens("sibling"), 0, typ("sibling"), 0),
        (body[:-1] + [f"other_{i}"], 0, typ("neighbor"), 1),
        (prefix + distinct, len(prefix), typ("distinct"), 2),
    ]
    return reference, probes


def wilson(k, n):
    z = 1.96
    mid = k + z*z/2
    width = z * sqrt(k*(1-k/n) + z*z/4)
    return [round((mid + sign*width)/(n + z*z), 5) for sign in (-1, 1)]


def evaluate(start, repair):
    refs, candidates = [], []
    for i in range(start, start + 64):
        ref, probes = control(i)
        refs.append(ref)
        for raw, boundary, ty, group in probes:
            candidates.append(dict(features(raw[boundary:] if repair else raw, ty),
                                   family=(i, group), names=[], role="proof_supervision"))
    flags = [Counter() for _ in candidates]
    for kind in ("surface", "type"):
        feed = (encode(["fixture", r[kind]]) for r in refs)
        require(compare.channel(candidates, kind, feed, flags, BytesIO()) == 64)
    decisions = compare.dispositions(candidates, flags)
    misses = false_holds = affected = 0
    for i in range(0, len(decisions), 5):
        pos = decisions[i:i+3].count("screen_negative")
        neg = 2 - decisions[i+3:i+5].count("screen_negative")
        affected += int(bool(pos or neg))
        misses += pos
        false_holds += neg
    return decisions, dict(positives=192, negatives=128, misses=misses, false_holds=false_holds,
                           affected_families=affected, families=64, wilson95=wilson(affected, 64))


def run():
    os.umask(0o077)
    guard()
    dest = OUT / "synthetic_h9.json"
    require(not dest.exists())
    with reserve("eo_synthetic_h9", 55, 2):
        root = Path(tempfile.mkdtemp(prefix="eopt-h9-", dir=ROOT))
        lib = root / "overlap.so"
        source = Path(compare.__file__).with_name("overlap.cpp")
        with measure("compile"):
            subprocess.run(["g++", "-std=c++17", "-O2", "-fPIC", "-shared",
                            str(source), "-o", str(lib)], check=True, timeout=15)
        results = {}
        original = compare.Index
        with patch.object(compare, "Index", lambda rows, t: original(rows, t, lib)):
            for name, start in (("development", 0), ("validation", 64)):
                results[name] = {}
                for repair in (False, True):
                    label = "bounded" if repair else "baseline"
                    with measure(name + "_" + label):
                        out = evaluate(start, repair)
                        require(out == evaluate(start, repair))
                    results[name][label] = out[1]
        guard()
        receipt = dict(synthetic=True, admitted=0, live_changes=0, results=results,
                       stages=STAGES, worker=sha(Path(__file__)), comparator=sha(Path(compare.__file__)),
                       kernel=sha(source), contract=sha(OUT / "H9.md"))
        with dest.open("x") as f:
            json.dump(receipt, f, indent=2, sort_keys=True)
            f.write("\n")
        print(results)


if __name__ == "__main__":
    run()
