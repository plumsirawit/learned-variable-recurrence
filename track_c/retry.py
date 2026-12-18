"""C05. One retry after a failed greedy proof, with Lean certificate batches."""
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

import numpy as np

from track_c.ends import check_stop, dense, encode, examples, fit, save, SEEDS, test_set, train_set
from lvr.bench_v2d2 import moves

ARMS = ("swap","mirror","reflect","both","noise0.25","noise1","noise2","branch","ensemble")
C03_HASH = "a7be964ed8f40c87bc32f1a768b4762f811f492ed1f1356f0d23accacee6bd1b"


def transform(w, mode):
    if mode in ("mirror", "both"):
        w = w[::-1]
    if mode in ("reflect", "both"):
        w = tuple(4-i for i in w)
    return w


def rollout(pair, d, model, mode, noise_seed):
    u, t = pair[::-1] if mode=="swap" else pair
    u, t = transform(u,mode), transform(t,mode)
    path = [u]
    w,b,v,c = model
    rows = calls = 0
    rng = np.random.default_rng(noise_seed) if mode.startswith("noise") else None
    for step in range(d):
        opts = [(a,child) for a,child in moves(u) if child not in path]
        if not opts:
            break
        feats = dense(np.array([encode(u,t,a) for a,_ in opts]))
        logits = np.maximum(0, feats @ w + b) @ v + c
        rows += len(opts)
        calls += 1
        if rng is not None:
            logits += float(mode[5:])*rng.gumbel(size=len(opts))
        if step==0 and mode=="branch":
            if len(opts)==1:
                break
            logits[logits.argmax()] = -np.inf
        u = opts[logits.argmax()][1]
        path.append(u)
        if u==t:
            assert len(path)==d+1
            if mode=="swap":
                path.reverse()
            ans = tuple(transform(a,mode) for a in path)
            assert (ans[0],ans[-1])==pair
            return ans,calls,rows
    return None,calls,rows


def expr(word, x="x"):
    for j in reversed(word):
        x = f"({'abc'[j-1]} {x})"
    return x


def certificate(path):
    """Explicit proof terms with no search, axioms, imports beyond Init or escapes."""
    proof = []
    for u,v in zip(path,path[1:]):
        match = [a for a,w in moves(u) if w==v]
        if not match:
            raise ValueError("invalid rewrite")
        a = match[0]
        i, k = a//2, 2+a%2
        rule = {(1,3):"h13",(3,1):"h13",(1,2):"h12",(2,1):"h12",
                (2,3):"h23",(3,2):"h23"}[u[i:i+2]]
        step = f"({rule} {expr(u[i+k:])})"
        if u[i] > u[i+1]:
            step = f"(Eq.symm {step})"
        if i:
            step = f"(congrArg (fun z : A => {expr(u[:i], 'z')}) {step})"
        proof.append(step)
    term = proof.pop()
    while proof:
        term = f"(Eq.trans {proof.pop()} {term})"
    return f"""example (A : Type) (a b c : A → A) (x : A)
    (h13 : ∀ z, a (c z) = c (a z))
    (h12 : ∀ z, a (b (a z)) = b (a (b z)))
    (h23 : ∀ z, b (c (b z)) = c (b (c z))) :
    {expr(path[0])} = {expr(path[-1])} :=
    {term}
"""


def verify(dest, paths):
    source = "set_option linter.unusedVariables false\n" + "\n".join(map(certificate, sorted(paths)))
    dest.write_text(source)
    result = subprocess.run([os.environ["LEAN_BIN"],"-j1",str(dest)], text=True,
                            capture_output=True,timeout=600)
    if result.returncode or result.stderr.strip() or result.stdout.strip():
        raise RuntimeError((result.stdout + result.stderr)[:1500])
    return hashlib.sha256(source.encode()).hexdigest()


def batch(pairs, d, models, start, dest):
    paths = set()
    all_results = []
    timing = {k:0 for k in ("first",*ARMS)}
    for seed_id, model in enumerate(models):
        rows = []
        for j,pair in enumerate(pairs):
            rs = 10**6*SEEDS[seed_id]+d*10000+start+j
            tm = time.perf_counter()
            p, calls, cost = rollout(pair,d,model,"first",rs)
            timing["first"] += time.perf_counter()-tm
            record = [[int(bool(p)),calls,cost]]
            if p:
                paths.add(p)
            for mode in ARMS:
                if p:
                    record.append(record[0])
                    continue
                other = models[(seed_id+1)%len(models)] if mode=="ensemble" else model
                tm = time.perf_counter()
                q, c, n = rollout(pair,d,other,mode,rs)
                timing[mode] += time.perf_counter()-tm
                record.append([int(bool(q)),calls+c,cost+n])
                if q:
                    paths.add(q)
            rows.append(record)
        all_results.append(rows)
    tm = time.perf_counter()
    digest = verify(dest, paths)
    return dict(rows=all_results, witnesses=len(paths), sha256=digest,
                verify_s=time.perf_counter()-tm, timing_s=timing)


def summarize(chunks):
    arr = np.concatenate([np.array(m["rows"]) for m in chunks], axis=1)
    assert np.all(arr[:,:,1:,0]>=arr[:,:,:1,0])
    table = {}
    rng = np.random.default_rng(20261219)
    diff = (arr[:,:,1:2,0]-arr[:,:,2:,0]).mean(axis=0)*100
    boot = []
    for _ in range(100):
        draw = rng.integers(len(diff),size=(100,len(diff)))
        boot.append(diff[draw].mean(1))
    bounds = np.quantile(np.concatenate(boot),[.025/7,1-.025/7],axis=0)
    for i, name in enumerate(("first",*ARMS)):
        totals = arr[:,:,i,:].mean(axis=(0,1))
        ts = sum(m["timing_s"]["first"] + (m["timing_s"][name] if i else 0) for m in chunks)
        table[name] = dict(solved=arr[:,:,i,0].sum(1).tolist(),pct=round(100*totals[0],4),
                           calls=round(totals[1],4),scored=round(totals[2],4),seconds=round(ts,3))
        if i>=2:
            table[name].update(swap_minus_pp=round(diff[:,i-2].mean(),4),
                               interval=np.round(bounds[:,i-2],4).tolist())
    best = max(ARMS[1:-1],key=lambda k: table[k]["pct"])
    passed = (table[best]["swap_minus_pp"]>=3 and
              all(table[name]["interval"][0]>0 for name in ARMS[1:-1]) and
              all(a>b for a,b in zip(table["swap"]["solved"],table[best]["solved"])) and
              table["swap"]["scored"]<=1.1*table[best]["scored"])
    return dict(table=table,best=best,passed=bool(passed),
                verified=sum(m["witnesses"] for m in chunks),
                verify_s=sum(m["verify_s"] for m in chunks))


def run(out, smoke):
    rng = random.Random(102 if smoke else 20261219)
    start = time.perf_counter()
    exclusions = {} if smoke else test_set(500)
    if not smoke:
        assert hashlib.sha256(repr(exclusions).encode()).hexdigest()==C03_HASH
    models = []
    for seed in SEEDS:
        x,y,_ = train_set(seed, 150 if smoke else 100000, exclusions)
        models.append(fit(seed,128,x,y))
    summary = {"fit_and_generation_s":time.perf_counter()-start}
    print("trained",summary,flush=True)
    for n,d in ([(10,4)] if smoke else [(13,16),(14,20)]):
        pairs = [(u,t) for u,t,_ in examples(rng,15 if smoke else 1000,[(n,d)],set(),True)]
        key = f"{n}-{d}"
        chunks = []
        for i in range(0,len(pairs),25):
            check_stop()
            path = out/f"{key}-{i}.json"
            subset = pairs[i:i+25]
            digest = hashlib.sha256(repr(subset).encode()).hexdigest()
            if not path.exists():
                chunk = batch(subset,d,models,i,out/"current.lean")
                save(path,chunk | {"pairs":digest})
            chunk = json.loads(path.read_text())
            assert chunk["pairs"]==digest
            chunks.append(chunk)
            if i%100==0:
                print("certified",key,i+len(subset),time.perf_counter()-start,flush=True)
        summary[key] = summarize(chunks)
        save(out/f"{key}-summary.json",summary[key])
    save(out/"summary.json",summary)


if __name__=="__main__":
    run(Path(sys.argv[1]),sys.argv[2]=="smoke")
