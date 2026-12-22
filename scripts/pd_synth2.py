#!/usr/bin/env python3
"""Programme D synthetic task v2 (CPU, 1 thread per run): multi-query pointer chasing.

v1 (pd_synth.py) plateaued at ln 3 for both arms (answer-only supervision on a single 1-4-hop query): no learning
signal reached the hop structure in 3,000 steps. v2 adds dense supervision without changing what is tested:
10 shuffled statements "x = y ;" (main chain of k hops ending in digit d1; two distractor chains ending in d2, d3),
then one query "? v" for EVERY left-hand variable, in random order; the model predicts each variable's value at its
query position (answers are never fed back). Hops(v) = number of statements from v to its digit.
Train: k ~ U{1..4}; loss on queries with hops <= 4 only. Eval: main-chain head (hops = k) for k = 1..8 at recurrent
depths r in {1, 2, 3, 4, 6, 8, 12, 16}; depth diagnostics. Same data order, init and depth sequence for every arm.
alpha / gamma excluded from weight decay. Usage: pd_synth2.py train '<json>' | pd_synth2.py analyze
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
OUT = Path("/tmp/lvr-spongn/runs_pd2")
NVAR, DIG0, EQ, SC, Q = 16, 16, 26, 27, 28
V, S = 29, 10
RS = (1, 2, 3, 4, 6, 8, 12, 16)


def sample(rng, k):
    vs = rng.sample(range(NVAR), S); d1, d2, d3 = rng.sample(range(10), 3)
    main, rest = vs[:k], vs[k:]
    a = rng.randint(1, len(rest) - 1); chains = [(main, d1), (rest[:a], d2), (rest[a:], d3)]
    st, val, hops = [], {}, {}
    for vv, d in chains:
        for i, v in enumerate(vv):
            st.append((v, vv[i + 1] if i + 1 < len(vv) else DIG0 + d)); val[v] = DIG0 + d; hops[v] = len(vv) - i
    rng.shuffle(st)
    seq = [t for x, y in st for t in (x, EQ, y, SC)]
    qs = list(vs); rng.shuffle(qs)
    pos, ans, hp = [], [], []
    for v in qs:
        seq += [Q, v]; pos.append(len(seq) - 1); ans.append(val[v]); hp.append(hops[v])
    head = pos[qs.index(main[0])]
    return seq, pos, ans, hp, head


def batch(rng, n, ks):
    X, P, A, H, HD = zip(*[sample(rng, rng.choice(ks)) for _ in range(n)])
    return torch.tensor(X), torch.tensor(P), torch.tensor(A), torch.tensor(H), torch.tensor(HD)


def train(sp):
    out = OUT / sp["name"]; out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(sp["seed"]); drng = random.Random(sp["seed"]); rrng = random.Random(sp["seed"] + 1000)
    m = RecLM(V, d=sp.get("d", 64), h=sp.get("h", 4), f=sp.get("f", 256), family=sp["family"],
              alpha=sp.get("alpha", "scalar"), ln0=sp.get("ln0", False))
    nd = [p for n, p in m.named_parameters() if n in ("alpha", "gamma")]
    dp = [p for n, p in m.named_parameters() if n not in ("alpha", "gamma")]
    lr0 = sp.get("lr", 1e-3)
    opt = torch.optim.AdamW([{"params": dp, "weight_decay": 0.01}, {"params": nd, "weight_decay": 0.0}], lr=lr0, betas=(0.9, 0.95))
    steps, wu = sp.get("steps", 4000), 200; log = []; t0 = time.time()
    import math
    for st in range(1, steps + 1):
        for g in opt.param_groups:
            g["lr"] = lr0 * min(1, st / wu) * (0.1 + 0.45 * (1 + math.cos(math.pi * st / steps)))
        x, p, a, h, _ = batch(drng, sp.get("bs", 64), (1, 2, 3, 4)); m.train(); m.set_r(rrng)
        lg = m(x); bi = torch.arange(x.shape[0])[:, None].expand_as(p)
        sel = h <= 4
        loss = F.cross_entropy(lg[bi[sel], p[sel]], a[sel])
        opt.zero_grad(); loss.backward(); gn = torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        if st % 250 == 0:
            rec = {"step": st, "loss": round(loss.item(), 4), "gnorm": round(gn.item(), 3), "r": m.r_now, "s": round(time.time() - t0, 1)}
            for n_ in ("alpha", "gamma"):
                if hasattr(m, n_):
                    t_ = getattr(m, n_).detach(); rec[n_] = round(t_.mean().item(), 4) if t_.numel() > 1 else round(t_.item(), 4)
            log.append(rec); print(rec, flush=True)
    m.eval(); ev = {}; diag = {}
    with torch.no_grad():
        for k in range(1, 9):
            x, p, a, h, hd = batch(random.Random(10_000 + k), 512, (k,))
            yk = a[torch.arange(512), (p == hd[:, None]).float().argmax(1)]
            for r in RS:
                lg, D = m(x, r=r, diag=True)
                ev[f"k{k}_r{r}"] = (lg[torch.arange(512), hd].argmax(-1) == yk).float().mean().item()
                if k == 4:
                    diag[f"r{r}"] = D
    torch.save(m.state_dict(), out / "weights.pt")
    res = {"spec": sp, "n_params": n_params(m), "log": log, "acc": ev, "diag_k4": diag, "train_s": round(time.time() - t0, 1),
           "alpha_final": m.alpha.detach().flatten().tolist() if hasattr(m, "alpha") else None,
           "gamma_final_mean_abs": m.gamma.detach().abs().mean().item() if hasattr(m, "gamma") else None}
    (out / "result.json").write_text(json.dumps(res) + "\n"); print("done", res["train_s"], flush=True)


def analyze():
    summ = {}
    for f in sorted(OUT.glob("*/result.json")):
        r = json.loads(f.read_text()); a = r["acc"]; n = r["spec"]["name"]
        ind = lambda rr: sum(a[f"k{k}_r{rr}"] for k in range(1, 5)) / 4
        ood = lambda rr: sum(a[f"k{k}_r{rr}"] for k in range(5, 9)) / 4
        summ[n] = {"family": r["spec"]["family"], "seed": r["spec"]["seed"], "params": r["n_params"],
                   "final_loss": r["log"][-1]["loss"],
                   "in_dist_k1-4": {rr: round(ind(rr), 3) for rr in RS}, "ood_k5-8": {rr: round(ood(rr), 3) for rr in RS},
                   "by_k_at_r3": {k: round(a[f"k{k}_r3"], 3) for k in range(1, 9)},
                   "by_k_at_r16": {k: round(a[f"k{k}_r16"], 3) for k in range(1, 9)},
                   "alpha_final": r["alpha_final"], "gamma_mean_abs": r["gamma_final_mean_abs"],
                   "rel_step_k4_r16": [round(d["rel_step"], 3) for d in r["diag_k4"]["r16"]],
                   "cos_prev_k4_r16": [round(d["cos_prev"], 4) for d in r["diag_k4"]["r16"]],
                   "cos_turn_k4_r16": [None if d["cos_turn"] is None else round(d["cos_turn"], 3) for d in r["diag_k4"]["r16"]]}
    (REPO / "reports/science_v2/programme_d/synth2_results.json").write_text(json.dumps(summ, indent=1) + "\n")
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    train(json.loads(sys.argv[2])) if sys.argv[1] == "train" else analyze()
