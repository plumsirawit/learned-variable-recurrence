"""C03. Learned two-ended equality rewriting. Run as python -m track_c.ends."""
import hashlib
import json
import math
import os
from pathlib import Path
import random
import resource
import sys
import time

import numpy as np

from lvr.bench_v2d2 import moves, sample_pair, apply

CELLS = ((12, 6), (12, 10), (12, 16), (24, 6), (36, 6))
SEEDS = (17, 29, 43)
ARMS = ("left", "right", "union", "alternate", "random", "low", "high", "beam", "hamming")
DIM = 9 * 10 + 2


def check_stop():
    if any(Path(x).exists() for x in ("PAUSE", "STOP")):
        raise InterruptedError("STOP or PAUSE")


def save(path, obj):
    temp = path.with_suffix(".partial")
    temp.write_text(json.dumps(obj, sort_keys=True))
    temp.replace(path)


def examples(rng, size, cells, excluded, orient=False):
    seen = set()
    for i in range(size):
        if i % 100 == 0:
            check_stop()
        n, d = rng.choice(cells)
        for _ in range(10000):
            pair = sample_pair(rng, n, d)
            if pair is None:
                continue
            u, t, dist = pair
            key = min(u, t), max(u, t)
            if key in seen or u in excluded or t in excluded:
                continue
            seen.add(key)
            if orient and rng.randrange(2):
                yield t, u, None
            else:
                yield u, t, dist
            break
        else:
            raise RuntimeError("sampling exhausted")


def test_set(count):
    rng = random.Random(20261218)
    return {f"{n}-{d}": [(u, t) for u, t, _ in examples(rng, count, [(n,d)], set(), True)]
            for n, d in CELLS}


def encode(u, t, a):
    start = a // 2 - 3
    return [10*j + (1 + (u[i]-1)*3 + (t[i]-1) if 0 <= i < len(u) else 0)
            for j, i in enumerate(range(start, start+9))] + [90 + a % 2]


def train_set(seed, size, test):
    rng = random.Random(seed)
    excluded = {x for rows in test.values() for pair in rows for x in pair}
    cells = [(n, d) for n in (10, 12) for d in range(1, 7)]
    features, labels, offsets = [], [], []
    for u, t, dist in examples(rng, size, cells, excluded):
        for a, v in moves(u):
            features.append(encode(u, t, a))
            labels.append(dist.get(v) == dist[u]-1)
        offsets.append(len(labels))
    return np.array(features, np.uint8), np.array(labels, np.float32), offsets


def dense(x):
    a = np.zeros((len(x), DIM), np.float32)
    a[np.arange(len(x))[:, None], x] = 1
    return a


def fit(seed, width, x, y):
    rng = np.random.default_rng(seed)
    w = rng.normal(0, math.sqrt(2/10), (DIM, width)).astype("f")
    b = np.zeros(width, "f")
    v = rng.normal(0, 1/math.sqrt(width), width).astype("f")
    c = np.zeros(1, "f")
    params = (w, b, v, c)
    m, s = [[np.zeros_like(p) for p in params] for _ in range(2)]
    it = 0
    for _ in range(12):
        check_stop()
        perm = rng.permutation(len(y))
        for i in range(0, len(y), 256):
            ix = perm[i:i+256]
            xb = dense(x[ix])
            h = np.maximum(0, xb @ w + b)
            logits = h @ v + c
            err = (1 / (1 + np.exp(-logits.clip(-50, 50))) - y[ix]) / len(ix)
            dh = (h > 0) * (err[:, None] * v)
            grads = (xb.T @ dh, dh.sum(0), h.T @ err, err.sum())
            it += 1
            for p, a, z, g in zip(params, m, s, grads):
                a *= .9
                a += .1*g
                z *= .999
                z += .001*g*g
                p -= .003 * (a/(1-.9**it)) / (np.sqrt(z/(1-.999**it)) + 1e-8)
    return params


def rollout(pair, depth, arm, params, rng, verify=False):
    # Each path stores only frontiers, visited ordered pairs and its rewrite certificate.
    paths = [(0., pair, frozenset([pair]), ())]
    calls = rows = 0
    for step in range(depth):
        candidates = []
        for value, state, seen, history in paths:
            if arm == "random":
                sides = [rng.randrange(2)]
            elif arm == "alternate":
                sides = [step % 2]
            elif arm in ("low", "high"):
                sides = [0, 1]
            else:
                sides = [int(arm == "right")]
            heads = []
            for side in sides:
                u, t = state[side], state[1-side]
                options = []
                for a, child in moves(u):
                    new = (t, child) if side else (child, t)
                    if new not in seen:
                        options.append((a, new, child))
                if not options:
                    continue
                if arm == "hamming":
                    scores = [-sum(i != j for i, j in zip(v, t)) for _, _, v in options]
                else:
                    w, b, v, c = params
                    features = dense(np.asarray([encode(u,t,a) for a,_,_ in options]))
                    scores = np.maximum(0, features @ w + b) @ v + c
                    rows += len(scores)
                    calls += 1
                if arm == "beam":
                    for z, (a, new, _) in zip(scores, options):
                        candidates.append((value - math.log1p(math.exp(-float(z))), new,
                                           seen | {new}, history + ((side, a),)))
                else:
                    j = int(np.argmax(scores))
                    a, new, _ = options[j]
                    heads.append((float(scores[j]), new, seen | {new}, history + ((side,a),)))
            if heads:
                candidates.append((min if arm == "low" else max)(heads, key=lambda h: h[0]))
        if not candidates:
            break
        paths = sorted(candidates, key=lambda h: -h[0])[:2]
        for _, (l, r), _, history in paths:
            if l == r:
                if verify:
                    state = list(pair)
                    for side, a in history:
                        state[side] = apply(state[side], a)
                        assert state[side] is not None
                    assert state[0] == state[1] and len(history) == depth
                return [1, calls, rows]
    return [0, calls, rows]


def measure(pairs, d, params, seed):
    results, times = {}, {}
    for arm in ARMS:
        if arm == "union":
            results[arm] = [[max(x[0],y[0]), x[1]+y[1], x[2]+y[2]]
                            for x, y in zip(results["left"], results["right"])]
            times[arm] = times["left"] + times["right"]
            continue
        check_stop()
        t0 = time.perf_counter()
        rng = random.Random(seed)
        results[arm] = [rollout(pair, d, arm, params, rng, True) for pair in pairs]
        times[arm] = time.perf_counter() - t0
    return {"outcomes": results, "seconds": times}


def run(out, seed, smoke):
    count = 5 if smoke else 500
    sizes = [200] if smoke else [2000, 20000, 100000]
    # Each seed independently regenerates the common evaluation set. Assert digests at aggregation.
    start = time.perf_counter()
    test = test_set(count)
    test_hash = hashlib.sha256(repr(test).encode()).hexdigest()
    print("evaluation ready", test_hash, time.perf_counter()-start, flush=True)
    x, y, offsets = train_set(seed, max(sizes), test)
    generation = time.perf_counter()-start
    print("train ready", len(y), generation, flush=True)
    for size in sizes:
        n = offsets[size-1]
        for width in (32, 128):
            path = out / f"{seed}-{size}-{width}.json"
            if path.exists():
                assert json.loads(path.read_text())["test_hash"] == test_hash
                continue
            start = time.perf_counter()
            model = fit(seed, width, x[:n], y[:n])
            train_seconds = time.perf_counter()-start
            data = {k: measure(pairs, int(k.split("-")[1]), model, seed) for k,pairs in test.items()}
            save(path, dict(test_hash=test_hash, seed=seed, size=size, width=width,
                            generation_s=generation, train_seconds=train_seconds, action_rows=n,
                            params=sum(p.size for p in model), train_matmul_flops=12*n*width*(4*DIM+6),
                            rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, cells=data))
            print("complete", path, time.perf_counter()-start, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3] == "smoke")
