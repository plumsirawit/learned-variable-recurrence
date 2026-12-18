"""C06. Replay exact rewrite-check budgets with original or exchanged endpoints."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from analyze import interval


def replay(row, runs):
    calls = hb = ns = 0
    for key,b in runs:
        outcome = row[key]
        trace = outcome["trace"]
        for h,t in trace[:b]:
            calls += 1
            hb += h
            ns += t
        if outcome["depth"] and len(trace)<=b:
            return 1, calls, hb, ns, outcome["depth"]
    return 0, calls, hb, ns, 0


def summarize(data):
    records = [r for r in data if isinstance(r["result"],dict)]
    if not records:
        raise ValueError("no eligible goals")
    mods = [r["module"] for r in records]
    rows = [r["result"] for r in records]
    stats = {}
    scores = {}
    for b in (16,32,64,128):
        for sides in ("l","r","lr","rl"):
            plans = [(side,b) for side in sides]
            out = [replay(row,plans) for row in rows]
            vals = list(zip(*out))
            tag = f"{sides}{b}"
            scores[tag] = vals[0]
            stats[tag] = dict(solved=sum(vals[0]), calls=sum(vals[1]), hb=sum(vals[2]),
                              ms=round(sum(vals[3])/1e6,3), depth=Counter(vals[4]))
    contrasts = {}
    for b in (16,32,64):
        delta = [x-y for x,y in zip(scores[f"lr{b}"], scores[f"l{2*b}"])]
        contrasts[str(b)] = dict(gains=delta.count(1), losses=delta.count(-1),
                                  pp_and_ci=interval(mods,delta,seed=20261220))
    return dict(targets=len(data), eligible=len(rows), modules=len(set(mods)),
                excluded=Counter(r["result"] for r in data if isinstance(r["result"],str)),
                empty=sum(r["n"]==0 for r in rows),
                rejected=sum(r[k]["rejected"] for r in rows for k in "lr"),
                changed=sum(r[k]["changed"] for r in rows for k in "lr"),
                arms=stats, contrasts=contrasts)


if __name__=="__main__":
    path = Path(sys.argv[1])
    keys = [l.split("\t")[0] for l in (path/"slates.tsv").read_text().splitlines()]
    data = [json.loads(l) for l in (path/"results.jsonl").read_text().splitlines()]
    assert [r["name"] for r in data]==keys and len(set(keys))==len(data)==4096
    print(json.dumps(summarize(data),indent=2))
