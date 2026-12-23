"""Measure lexical and length attrition on replayed diagnostics. No tokenizer fit."""

from collections import Counter
from pathlib import Path
import json, sys
from . import module_readback as r, sampler
from .module_readback import check, digest, immutable, private, require, reserve, s, m

PIN = "e78bd7174b6a2793e246722e7ca3c29d89cddb9adcd0d17dd7b17641e73dba17"


def run():
    check()
    file = m.b.OUT / "module_readback1.json"
    require(s.f.sha(file) == PIN)
    prior = json.loads(file.read_bytes())
    require(
        prior["implementation"] == s.f.sha(Path(r.__file__))
        and s.f.sha(Path(m.__file__)) == r.PIN
    )
    require(not prior["uses"] and prior["grants"] == 0 and prior["complete"] == 200)
    engine = prior["engine"]
    seen, raw_pairs, variants = set(), set(), {}
    counts, buckets = Counter(), Counter()
    for lane, pin in enumerate(prior["receipts"]):
        check()
        file = m.b.OUT / f"module_draw{lane}_1.json"
        require(s.f.sha(file) == pin)
        doc = json.loads(file.read_bytes())
        selected, requests, _ = m.inputs(lane)
        require(
            doc["engine"] == engine
            and digest(selected) == doc["selected"]
            and seen.isdisjoint(selected)
        )
        seen.update(selected)
        folder = private(m.WORK / f"module-draw-{engine}-{lane}")
        keys = []
        for key, req in zip(selected, requests, strict=True):
            k = digest([engine, key, req])
            if isinstance(req, str):
                keys.append(k)
                continue
            h = private(folder / k).read_text()
            require(r.re.fullmatch("[0-9a-f]{64}", h))
            row = json.loads(private(folder / h).read_bytes())
            require(digest(row) == h and row["input"] == k)
            keys.append(h)
            src = req[0].encode()
            for result, group in zip(row["results"], req[1][1], strict=True):
                if result != "match":
                    continue
                counts["matched_blocks"] += 1
                clean = True
                for idx, (goal, (a, z)) in enumerate(group):
                    tac = src[a:z].decode()
                    raw_pairs.add((goal, tac))
                    counts["matched_steps"] += 1
                    if not s.f.goal(goal) or "\n\n" in goal:
                        counts["goal_hold"] += 1
                        clean = False
                    elif (
                        s.f.clean(tac) != tac
                        or not s.f.formal(tac.strip())
                        or len(tac) > 192
                    ):
                        counts["tactic_hold"] += 1
                        clean = False
                    else:
                        buckets[
                            (
                                "single"
                                if len(group) == 1
                                else (
                                    "closing" if idx == len(group) - 1 else "nonfinal"
                                )
                            )
                        ] += 1
                        variants.setdefault((goal, tac.strip()), None)
                counts["clean_blocks"] += int(clean)
        require(digest(keys) == doc["commitment"])
        print("checked", lane + 1, flush=True)
    require(len(seen) == 200 and len(raw_pairs) == prior["unique_pairs"])
    require(
        counts["matched_steps"] == prior["steps"]["match"]
        and counts["matched_blocks"] == prior["blocks"]["match"]
    )
    pairs = sorted(variants)
    counts.update(
        distinct=len(pairs),
        goals=len({g for g, t in pairs}),
        tactics=len({t for g, t in pairs}),
        multiple_goals=sum(g.count("⊢") > 1 for g, t in pairs),
        truncated=sum(len(g) > 1200 for g, t in pairs),
        chars=sum(len(g + t) for g, t in pairs),
        utf8=sum(len((g + t).encode()) for g, t in pairs),
        labels=sum(len(t) + 1 for g, t in pairs),
    )
    return dict(
        parent=PIN,
        implementation=s.f.sha(Path(__file__)),
        role_occurrences=buckets,
        counts=counts,
        hypothetical=sampler.measure(pairs),
        training=False,
        release=False,
        grants=0,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = m.b.OUT / f"module_surface{label}.json"
    require(not target.exists())
    with reserve("pc_modulesurface", 155, 2):
        check(155)
        result = run()
        check()
        immutable(
            target, (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
        )
