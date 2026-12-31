"""Redundant cross-version contest coverage via lexical signature prefixes only."""

import sys
import re
import json
import subprocess as sp
from collections import Counter

sys.path.insert(0, "/app")
from prepare import PINS, KEY, roster, blobs
from features import encode, features, sealed, finish, h, seal

counts = Counter()
with sp.Popen(["/build/Prefix"], stdin=sp.PIPE, stdout=sp.PIPE) as proc, open(
    "prefixes", "xb"
) as fp:

    def project(text):
        proc.stdin.write(encode(text) + b"\n")
        proc.stdin.flush()
        return json.loads(proc.stdout.readline())

    assert project("theorem toy : True := by trivial") == [":", "True"]
    assert project("lemma toy (x : Nat := 3) : True := by trivial") == ["(", "x", ":", "Nat"]
    assert project("theorem toy : x = (by exact 42) := by trivial") == [":", "x", "=", "("]
    for name in ["mini", "putnam"]:
        for p, raw in blobs(name, roster(name)):
            counts[name + "_files"] += 1
            starts = list(re.finditer(r"(?m)^[ \t]*(?:theorem|lemma)\s+", raw))
            success = 0
            for i, m in enumerate(starts):
                ts = project(raw[m.start() :])
                if not ts or any(t in {"by", ":=", "admit", "sorry"} for t in ts):
                    continue
                success += 1
                f = sealed(KEY, features(ts, None))["surface"]
                fp.write(encode([seal(KEY, h([name, p])), i, f]) + b"\n")
            counts[name + "_keys"] += success
            counts[name + "_missing"] += int(not success)
            counts[name + "_ambiguous"] += int(len(starts) != 1)
    proc.stdin.close()
    if proc.wait():
        raise ValueError("prefix")
finish(
    dict(
        schema="contest-prefix/2",
        key_id=h(KEY.hex()),
        pins={k: PINS[k] for k in ("mini", "putnam")},
        counts=counts,
        manual_pairs=0,
        scoring=False,
        model_uses=[],
    ),
    ["prefixes"],
)
