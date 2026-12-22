#!/usr/bin/env python3
"""Programme D tiny synthetic experiment (CPU, 1 thread per run): pointer chasing with fixed length.

Task: 10 shuffled statements "x = y ;" over 16 variable tokens; a main chain v0 = v1, ..., v(k-1) = digit (k hops) and a
distractor chain of 8 - k statements ending in a different digit; then "? v0" and the answer digit. Every sequence
has 42 tokens, so hop count k is the only shift. Loss on the answer only.
Train: k ~ U{1..4}, recurrent depth r ~ 1 + Poisson(2) capped at 6 (same depth sequence for every arm).
Eval: fixed 512-example sets for k = 1..8 at r in {1, 2, 3, 4, 6, 8, 12, 16}; depth diagnostics at the query position.
Usage: pd_synth.py train '<json>'  |  pd_synth.py analyze
"""
import json, os, random, sys, time
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import torch
import torch.nn.functional as F
torch.set_num_threads(1)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pd_models import RecLM, n_params  # noqa: E402
REPO = Path(__file__).resolve().parent.parent
OUT = Path("/tmp/lvr-spongn/runs_pd")
NVAR, DIG0, EQ, SC, Q = 16, 16, 26, 27, 28
V = 29
RS = (1, 2, 3, 4, 6, 8, 12, 16)


def sample(rng, k, S=10):
    """S statements: main chain of k (ending in digit d1) + two distractor chains (>= 1 statement each, ending in
    distinct digits d2, d3 != d1), shuffled. Sequence length 4 S + 2 = 42 for every k in 1..8."""
    vs = rng.sample(range(NVAR), S)
    d1, d2, d3 = rng.sample(range(10), 3)
    main, rest = vs[:k], vs[k:]
    a = rng.randint(1, len(rest) - 1); c1, c2 = rest[:a], rest[a:]
    def chain(vv, d):
        return [(vv[i], vv[i + 1]) for i in range(len(vv) - 1)] + [(vv[-1], DIG0 + d)]
    st = chain(main, d1) + chain(c1, d2) + chain(c2, d3)
    rng.shuffle(st)
    seq = [t for x, y in st for t in (x, EQ, y, SC)] + [Q, main[0]]
    return seq, DIG0 + d1


def batch(rng, n, ks):
    xs, ys = zip(*[sample(rng, rng.choice(ks)) for _ in range(n)])
    return torch.tensor(xs), torch.tensor(ys)


def train(sp):
    out = OUT / sp["name"]; out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(sp["seed"]); drng = random.Random(sp["seed"]); rrng = random.Random(sp["seed"] + 1000)
    m = RecLM(V, d=sp.get("d", 64), h=sp.get("h", 4), f=sp.get("f", 256), family=sp["family"],
              alpha=sp.get("alpha", "scalar"), ln0=sp.get("ln0", False))
    opt = torch.optim.AdamW(m.parameters(), lr=sp.get("lr", 1e-3), betas=(0.9, 0.95), weight_decay=0.01)
    steps, wu = sp.get("steps", 3000), 200; log = []; t0 = time.time()
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = sp.get("lr", 1e-3) * min(1, st / wu) * (0.1 + 0.45 * (1 + torch.cos(torch.tensor(3.14159 * st / steps)).item()))
        x, y = batch(drng, sp.get("bs", 64), (1, 2, 3, 4)); m.train(); m.set_r(rrng)
        loss = F.cross_entropy(m(x)[:, -1], y)
        opt.zero_grad(); loss.backward(); gn = torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % 250 == 0:
            rec = {"step": st, "loss": round(loss.item(), 4), "gnorm": round(gn.item(), 3), "r": m.r_now, "s": round(time.time() - t0, 1)}
            if hasattr(m, "alpha"):
                rec["alpha"] = [round(a, 4) for a in m.alpha.detach().flatten()[:4].tolist()]
            log.append(rec); print(rec, flush=True)
    m.eval(); ev = {}; diag = {}
    with torch.no_grad():
        for k in range(1, 9):
            x, y = batch(random.Random(10_000 + k), 512, (k,))
            for r in RS:
                lg, D = m(x, r=r, diag=True)
                ev[f"k{k}_r{r}"] = (lg[:, -1].argmax(-1) == y).float().mean().item()
                if k == 4:
                    diag[f"r{r}"] = D
    torch.save(m.state_dict(), out / "weights.pt")
    res = {"spec": sp, "n_params": n_params(m), "log": log, "acc": ev, "diag_k4": diag, "train_s": round(time.time() - t0, 1),
           "alpha_final": m.alpha.detach().flatten().tolist() if hasattr(m, "alpha") else None}
    (out / "result.json").write_text(json.dumps(res) + "\n"); print("done", res["train_s"])


def analyze():
    rows = {}
    for f in sorted(OUT.glob("*/result.json")):
        r = json.loads(f.read_text()); rows[r["spec"]["name"]] = r
    summ = {}
    for n, r in rows.items():
        a = r["acc"]
        summ[n] = {"family": r["spec"]["family"], "seed": r["spec"]["seed"], "params": r["n_params"],
                   "in_dist_k1-4_r3": sum(a[f"k{k}_r3"] for k in range(1, 5)) / 4,
                   "ood_k5-8_r3": sum(a[f"k{k}_r3"] for k in range(5, 9)) / 4,
                   "ood_k5-8_best_r": max(RS, key=lambda rr: sum(a[f"k{k}_r{rr}"] for k in range(5, 9))),
                   "ood_k5-8_at_best_r": max(sum(a[f"k{k}_r{rr}"] for k in range(5, 9)) / 4 for rr in RS),
                   "k8_by_r": {rr: a[f"k8_r{rr}"] for rr in RS}, "k4_by_r": {rr: a[f"k4_r{rr}"] for rr in RS},
                   "alpha_final": r["alpha_final"][:4] if r["alpha_final"] else None,
                   "rel_step_k4_r16": [round(d["rel_step"], 3) for d in r["diag_k4"]["r16"]],
                   "cos_turn_k4_r16": [None if d["cos_turn"] is None else round(d["cos_turn"], 3) for d in r["diag_k4"]["r16"]]}
    p = REPO / "reports/science_v2/programme_d/synth_results.json"; p.write_text(json.dumps(summ, indent=1) + "\n")
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "train":
        train(json.loads(sys.argv[2]))
    else:
        analyze()
