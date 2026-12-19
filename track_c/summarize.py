"""Aggregate all preregistered cells and bootstrap by pair, keeping seeds together."""
import json
from pathlib import Path
import sys

import numpy as np
from track_c.ends import ARMS, CELLS, SEEDS


def summarize(folder):
    digest = None
    out = {}
    for size in [2000, 20000, 100000]:
        for width in [32, 128]:
            runs = []
            for seed in SEEDS:
                r = json.loads((folder/f"{seed}-{size}-{width}.json").read_text())
                digest = digest or r["test_hash"]
                assert digest == r["test_hash"]
                assert (seed, size, width) == (r["seed"], r["size"], r["width"])
                assert r["params"] == 94 * width + 1
                runs.append(r)
            dest = out[f"{size}-{width}"] = {"seeds": [{k: v for k,v in r.items()
                                              if k not in ("test_hash", "cells")} for r in runs]}
            for n,d in CELLS:
                cell = f"{n}-{d}"
                rows = [r["cells"][cell] for r in runs]
                table = dest[cell] = {}
                for arm in ARMS:
                    a = np.array([r["outcomes"][arm] for r in rows])
                    assert a.shape == (3, 500, 3) and a[:,:,1].max() <= 2*d
                    table[arm] = dict(solved=a[:,:,0].sum(1).tolist(),
                                      pct=round(a[:,:,0].mean()*100, 3),
                                      calls=round(a[:,:,1].mean(), 3),
                                      candidates=round(a[:,:,2].mean(), 3),
                                      seconds=round(sum(r["seconds"][arm] for r in rows), 3))
    primary = out["100000-128"]["12-16"]
    deltas = {}
    passed = True
    for baseline in ("union", "beam", "alternate", "random"):
        delta = np.array([[u[0]-v[0] for u,v in zip(r["cells"]["12-16"]["outcomes"]["high"],
                                                    r["cells"]["12-16"]["outcomes"][baseline])]
                          for r in runs])
        rng = np.random.default_rng(20261218)
        means = delta.mean(0)*100
        boot = rng.choice(means, (2000, 500)).mean(1)
        lo, hi = np.quantile(boot, [.025, .975])
        ratio = primary["high"]["candidates"]/primary[baseline]["candidates"]
        deltas[baseline] = dict(pp=round(means.mean(), 3), ci95=[round(lo, 3), round(hi, 3)],
                                row_ratio=round(ratio, 4), seed_net=delta.sum(1).tolist())
        if baseline in ("union", "beam"):
            passed &= bool(lo > 0 and means.mean() >= 3 and min(delta.sum(1)) > 0 and ratio <= 1.1)
        else:
            passed &= bool(means.mean() > 0)
    return dict(test_hash=digest, passed=passed, primary=deltas, grid=out)


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
