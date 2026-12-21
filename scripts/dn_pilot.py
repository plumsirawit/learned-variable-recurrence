#!/usr/bin/env python3
"""Post-C0 denoising-curriculum pilot (reports/science_v2/denoising_pilot_prereg.md). Synthetic C-ADD only, dev only.

Can an ordered denoising curriculum teach a shared recurrent update to repair its own answer, so that extra updates
improve exact accuracy with NO solution information at inference?

Per answer slot i (n + 1 slots for n-digit operands, LSB first; slot count is inferred from the input):
  problem   c_i  = Ea[a_i] + Eb[b_i]                       (clean problem representation, fixed per example)
  candidate z_i  in the 10-simplex (softmax of the previous update's logits; blank = 0 at the start)
  memory    h_i  in R^d (zero at the start)
  obs       q_i  = a_k * onehot(y_i) + sqrt(1 - a_k^2) * eps,  eps ~ N(0, I_10)   (auxiliary channel)
Update R (shared by all updates): x = Wc c + Wz z + Wq q + h; J applications of one weight-shared residual block
  [x += Conv1d_k3(GELU(LN(x))); x += MLP(LN(x))]  (local, translation-equivariant: no position embedding);
  logits = Wo LN_o(x); h' = LN_h(x); z' = softmax(logits).  The same per-update cross-entropy on y for every arm.
Arms (identical parameters, data order, FLOPs; only the training observation / memory differ):
  A: a_k = 0 always (pure noise)      B: D's levels, randomly permuted per rollout      C: D's schedule, memory reset
  D: ordered a = (0, .25, .5, .75)    (B-D: 25% of rollouts fully blind, mask paired across arms)
Evaluation: a_k = 0 for every update, fresh Gaussian noise from one fixed stream per example (paired across arms).

Usage: dn_pilot.py smoke | panels | train '<json>' | eval RUN_DIR | analyze
"""
import hashlib, json, math, os, random, sys, time
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from lvr import bench_v2c as C  # noqa: E402
from lvr import data as D  # noqa: E402

ROOT = Path(os.environ.get("DN_ROOT", "/tmp/lvr-spongn/runs_dn"))
PANEL_SEED = 2026122100                 # new dev seeds (v2-C dev: 4242 + size; v2-C test: 20261214 * 100 + size)
MON_SEED = 777000                       # training-time monitor (not scored)
SIZES, N_PANEL = (8, 12, 16, 20), 1000
BINS = ((0, 2), (3, 5), (6, 8), (9, 99))  # longest carry chain L (reference carry steps)
D_LEVELS = (0.0, 0.25, 0.5, 0.75)
READ = (1, 2, 4, 8, 16)


def ex_from_body(body, out):
    v = [t - D.NUM0 for t in body]
    a = [v[3 * i + 1] for i in range(len(v) // 3)]; b = [v[3 * i + 2] for i in range(len(v) // 3)]
    return a, b, out


def carry_len(a, b):
    body = [t for x, y in zip(a, b) for t in (D.SEP, D.NUM0 + x, D.NUM0 + y)]
    return len(C.ref_steps(body)) - 1


def key(a, b):
    return hashlib.md5(bytes(a + [99] + b)).hexdigest()


# ---------------- panels (fresh dev seeds, stratified by carry length) ----------------
def make_panel(size):
    rng = random.Random(PANEL_SEED + size)
    per = N_PANEL // len(BINS); buckets = {bn: [] for bn in BINS}; seen = set(); tries = 0
    while any(len(v) < per for v in buckets.values()) and tries < 2_000_000:
        tries += 1
        ch = rng.choice([None] + list(range(1, size + 1)))
        a, b, y = ex_from_body(*C.gen_add(rng, size, ch))
        L = carry_len(a, b); bn = next(x for x in BINS if x[0] <= L <= x[1])
        k = key(a, b)
        if len(buckets[bn]) < per and k not in seen:
            seen.add(k); buckets[bn].append({"a": a, "b": b, "y": y, "L": L})
    items = [it for bn in BINS for it in buckets[bn]]
    short = {f"{bn[0]}-{bn[1]}": per - len(buckets[bn]) for bn in BINS if len(buckets[bn]) < per}
    while len(items) < N_PANEL:                                # unfillable bins (e.g. L >= 9 rare at n = 8): natural draws
        a, b, y = ex_from_body(*C.gen_add(rng, size, rng.choice([None] + list(range(1, size + 1)))))
        if key(a, b) not in seen:
            seen.add(key(a, b)); items.append({"a": a, "b": b, "y": y, "L": carry_len(a, b)})
    return items, short


def panels():
    p = ROOT / "panels.json"
    if p.exists():
        return json.loads(p.read_text())
    ROOT.mkdir(parents=True, exist_ok=True)
    out = {}
    for s in SIZES:
        items, short = make_panel(s)
        out[str(s)] = items
        print(f"panel n={s}: {len(items)} items, unfilled bins {short}, L hist",
              np.bincount([it['L'] for it in items]).tolist(), flush=True)
    p.write_text(json.dumps(out))
    return out


# ---------------- model ----------------
class Block(nn.Module):
    def __init__(s, d):
        super().__init__()
        s.ln1, s.conv, s.ln2 = nn.LayerNorm(d), nn.Conv1d(d, d, 3, padding=1), nn.LayerNorm(d)
        s.mlp = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))

    def forward(s, x):                                       # x: (B, T, d)
        x = x + s.conv(F.gelu(s.ln1(x)).transpose(1, 2)).transpose(1, 2)
        return x + s.mlp(s.ln2(x))


class Net(nn.Module):
    def __init__(s, d=416, J=2):
        super().__init__()
        s.d, s.J = d, J
        s.ea, s.eb = nn.Embedding(10, d), nn.Embedding(10, d)
        s.wc, s.wz, s.wq = nn.Linear(d, d), nn.Linear(10, d), nn.Linear(10, d)
        s.block, s.ln_o, s.ln_h, s.wo = Block(d), nn.LayerNorm(d), nn.LayerNorm(d), nn.Linear(d, 10)

    def encode(s, a, b):
        return s.ea(a) + s.eb(b)

    def step(s, c, z, h, q):
        x = s.wc(c) + s.wz(z) + s.wq(q) + h
        for _ in range(s.J):
            x = s.block(x)
        return s.wo(s.ln_o(x)), s.ln_h(x)


def batch_tensors(exs, dev):
    T = max(len(e[0]) for e in exs)
    A = torch.zeros(len(exs), T, dtype=torch.long); Bt = torch.zeros_like(A); Y = torch.full_like(A, -100)
    for i, (a, b, y) in enumerate(exs):                       # right-pad with 0 + 0 slots, ignored in loss and EM
        A[i, :len(a)] = torch.tensor(a); Bt[i, :len(b)] = torch.tensor(b); Y[i, :len(y)] = torch.tensor(y)
    return A.to(dev), Bt.to(dev), Y.to(dev)


def rollout(m, c, levels, y1h, eps, reset_mem, steps):
    """levels: (B, steps) observation coefficients; eps: (steps, B, T, 10) noise. Returns logits per update."""
    Bn, T, _ = c.shape
    z = torch.zeros(Bn, T, 10, device=c.device); h = torch.zeros(Bn, T, m.d, device=c.device); outs = []
    for k in range(steps):
        ak = levels[:, k].view(-1, 1, 1)
        q = ak * y1h + torch.sqrt(1 - ak ** 2) * eps[k]
        lg, hn = m.step(c, z, torch.zeros_like(h) if reset_mem else h, q)
        h = hn; z = lg.softmax(-1); outs.append(lg)
    return outs


# ---------------- training ----------------
def train_sampler(seed, excl):
    rng = random.Random(seed)

    def draw(bs, nmax=8):
        exs = []
        while len(exs) < bs:
            n = rng.randint(1, nmax)
            a, b, y = ex_from_body(*C.gen_add(rng, n, rng.choice([None] + list(range(1, n + 1)))))
            if key(a, b) not in excl:
                exs.append((a, b, y))
        return exs
    return draw


def arm_levels(arm, bs, ctl_rng, steps=4, blind_frac=0.25):
    """Consumes the same random numbers for every arm (paired masks and permutations)."""
    blind = torch.tensor([ctl_rng.random() < blind_frac for _ in range(bs)])
    perms = [ctl_rng.sample(range(steps), steps) for _ in range(bs)]
    base = torch.tensor(D_LEVELS[:steps]).repeat(bs, 1)
    if arm == "A":
        return torch.zeros(bs, steps)
    lv = torch.stack([base[i, perms[i]] for i in range(bs)]) if arm == "B" else base.clone()
    lv[blind] = 0.0
    return lv


def train(spec):
    arm, seed = spec["arm"], spec["seed"]
    steps, bs, lr = spec.get("steps", 20000), spec.get("bs", 256), spec.get("lr", 1e-3)
    out = ROOT / spec["name"]; out.mkdir(parents=True, exist_ok=True)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.backends.cuda.matmul.allow_tf32 = True; torch.backends.cudnn.allow_tf32 = True
    torch.manual_seed(seed)                                   # same init for every arm at a given seed
    m = Net(spec.get("d", 416), spec.get("J", 2)).to(dev)
    npar = sum(p.numel() for p in m.parameters())
    pn = panels(); excl = {key(it["a"], it["b"]) for s in pn.values() for it in s}
    draw = train_sampler(seed, excl); ctl = random.Random(seed * 7 + 3)
    gen = torch.Generator(device=dev); gen.manual_seed(seed * 13 + 5)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, betas=(0.9, 0.99), weight_decay=0.01)
    warm = spec.get("warmup", 500)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(1, s / steps))))
    mon = [(it["a"], it["b"], it["y"]) for it in make_panel_mon()]
    log = open(out / "train_log.jsonl", "w"); t0 = time.time(); K = 4
    for s in range(steps):
        A, Bt, Y = batch_tensors(draw(bs), dev)
        lv = arm_levels(arm, bs, ctl).to(dev)
        y1h = F.one_hot(Y.clamp_min(0), 10).float() * (Y >= 0).unsqueeze(-1)
        eps = torch.randn(K, *Y.shape, 10, device=dev, generator=gen)
        outs = rollout(m, m.encode(A, Bt), lv, y1h, eps, arm == "C", K)
        loss = sum(F.cross_entropy(lg.reshape(-1, 10), Y.reshape(-1), ignore_index=-100) for lg in outs) / K
        opt.zero_grad(set_to_none=True); loss.backward()
        gn = float(torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)); opt.step(); sched.step()
        if s % 500 == 0 or s == steps - 1:
            rec = {"step": s, "loss": float(loss), "gnorm": gn, "s": round(time.time() - t0, 1)}
            if s % 2000 == 0 or s == steps - 1:
                rec["mon_em8_u4"] = evaluate(m, mon, dev, reads=(4,), seed=MON_SEED)["em"][4]
            log.write(json.dumps(rec) + "\n"); log.flush(); print(spec["name"], rec, flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps({"spec": spec, "n_params": npar, "train_s": round(time.time() - t0, 1),
                                                 "final_loss": float(loss)}))


def make_panel_mon():
    rng = random.Random(MON_SEED)
    return [dict(zip("aby", ex_from_body(*C.gen_add(rng, 8, rng.choice([None] + list(range(1, 9))))))) for _ in range(512)]


# ---------------- evaluation (blind: a_k = 0, answers never enter inference) ----------------
@torch.no_grad()
def infer(m, exs_inputs, dev, steps, seed, reset_mem=False, perturb_at=None, bs=500):
    """exs_inputs: list of (a, b). Returns predictions per update (steps, N, T) as lists and a slot mask.
    Noise: one fixed stream per example index (paired across arms); seed selects the stream family."""
    preds = [[] for _ in range(steps)]; pert_preds = [[] for _ in range(steps)]
    for s0 in range(0, len(exs_inputs), bs):
        chunk = exs_inputs[s0:s0 + bs]
        A, Bt, _ = batch_tensors([(a, b, [0] * len(a)) for a, b in chunk], dev)
        Bn, T = A.shape
        eps = torch.stack([torch.randn(steps, T, 10, generator=torch.Generator().manual_seed(seed * 1_000_003 + s0 + i))
                           for i in range(Bn)], 1).to(dev)       # (steps, B, T, 10)
        c = m.encode(A, Bt)
        z = torch.zeros(Bn, T, 10, device=dev); h = torch.zeros(Bn, T, m.d, device=dev); zero_q = torch.zeros(Bn, 1, 1, device=dev)
        branch = None
        for k in range(steps):
            lg, hn = m.step(c, z, torch.zeros_like(h) if reset_mem else h, eps[k])
            h, z = hn, lg.softmax(-1); preds[k].append(lg.argmax(-1).cpu())
            if perturb_at is not None:
                if k + 1 == perturb_at:                                         # copy state, corrupt one slot
                    g = torch.Generator().manual_seed(seed + 99 + s0)
                    lens = torch.tensor([len(a) for a, _ in chunk])
                    slot = (torch.rand(Bn, generator=g) * lens).long()
                    zp = z.clone(); cur = lg.argmax(-1)
                    wrong = (cur[torch.arange(Bn), slot].cpu() + 1 + (torch.rand(Bn, generator=g) * 9).long()) % 10
                    zp[torch.arange(Bn), slot] = F.one_hot(wrong, 10).float().to(dev)
                    branch = (zp, h.clone())
                    pert_preds[k].append(cur.cpu())
                elif branch is not None:
                    zb, hb = branch
                    lgb, hnb = m.step(c, zb, torch.zeros_like(hb) if reset_mem else hb, eps[k])
                    branch = (lgb.softmax(-1), hnb); pert_preds[k].append(lgb.argmax(-1).cpu())
    return preds, pert_preds


def score(preds_k, items):
    """preds_k: list of (B, T) tensors for one update; returns per-item exact match and symbol accuracy."""
    em, sa = [], []
    flat = [row for t in preds_k for row in t.tolist()]
    for p, it in zip(flat, items):
        y = it["y"] if isinstance(it, dict) else it[2]; p = p[:len(y)]
        em.append(int(p == y)); sa.append(sum(int(u == v) for u, v in zip(p, y)) / len(y))
    return em, sa


def evaluate(m, items, dev, reads=READ, seed=0, reset_mem=False):
    its = [{"a": a, "b": b, "y": y} for a, b, y in items] if isinstance(items[0], tuple) else items
    preds, _ = infer(m, [(it["a"], it["b"]) for it in its], dev, max(reads), seed, reset_mem)
    res = {"em": {}, "sa": {}}
    for r in reads:
        em, sa = score(preds[r - 1], its); res["em"][r] = float(np.mean(em)); res["sa"][r] = float(np.mean(sa))
    return res


def eval_run(run_dir):
    run = Path(run_dir); spec = json.loads((run / "result.json").read_text())["spec"]
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    m = Net(spec.get("d", 416), spec.get("J", 2)).to(dev); m.load_state_dict(torch.load(run / "weights.pt", map_location=dev)); m.eval()
    rm = spec["arm"] == "C"; pn = panels(); out = {"spec": spec, "sizes": {}}
    for s in SIZES:
        its = pn[str(s)]; inp = [(it["a"], it["b"]) for it in its]
        t0 = time.time()
        preds, _ = infer(m, inp, dev, 16, seed=s, reset_mem=rm)
        if dev.type == "cuda":
            torch.cuda.synchronize()
        wall = time.time() - t0
        rec = {"wall_s_16": round(wall, 2), "per_item": {}, "em": {}, "sa": {}}
        for r in READ:
            em, sa = score(preds[r - 1], its); rec["per_item"][r] = em; rec["em"][r] = float(np.mean(em)); rec["sa"][r] = float(np.mean(sa))
        e4, e8 = np.array(rec["per_item"][4]), np.array(rec["per_item"][8])
        rec["w2r_4to8"], rec["r2w_4to8"] = int(((e4 == 0) & (e8 == 1)).sum()), int(((e4 == 1) & (e8 == 0)).sum())
        rec["em_by_L"] = {f"{lo}-{hi}": {r: float(np.mean([rec["per_item"][r][i] for i, it in enumerate(its) if lo <= it["L"] <= hi] or [np.nan]))
                                         for r in READ} for lo, hi in BINS}
        rec["n_by_L"] = {f"{lo}-{hi}": sum(lo <= it["L"] <= hi for it in its) for lo, hi in BINS}
        if s == 16:
            # perturbation: corrupt one candidate slot after update 4, compare at update 8 with the unperturbed copy
            _, pp = infer(m, inp, dev, 8, seed=s, reset_mem=rm, perturb_at=4)
            pe8, _ = score(pp[7], its)
            ue8 = rec["per_item"][8]
            rec["perturb"] = {"unpert_em8": float(np.mean(ue8)), "pert_em8": float(np.mean(pe8)),
                              "recovery_given_unpert_correct": float(np.mean([p for p, u in zip(pe8, ue8) if u] or [np.nan]))}
            # compute control: 4 independent 4-update runs, per-symbol plurality (ties -> smallest digit)
            runs = [infer(m, inp, dev, 4, seed=1000 + 10 * j + s, reset_mem=rm)[0][3] for j in range(4)]
            flat = [[row for t in rr for row in t.tolist()] for rr in runs]
            vote_em = []
            for i, it in enumerate(its):
                y = it["y"]; cols = [f[i][:len(y)] for f in flat]
                v = [min(range(10), key=lambda d: (-sum(cc[j] == d for cc in cols), d)) for j in range(len(y))]
                vote_em.append(int(v == y))
            rec["restart4x4_vote_em"] = float(np.mean(vote_em)); rec["restart4x4_per_item"] = vote_em
            # leakage check: answers replaced before inference must leave predictions unchanged (y never enters)
            its_fake = [{"a": it["a"], "b": it["b"], "y": [(d + 3) % 10 for d in it["y"]]} for it in its]
            p2, _ = infer(m, [(it["a"], it["b"]) for it in its_fake], dev, 8, seed=s, reset_mem=rm)
            rec["leakage_check_identical"] = all(torch.equal(x, y_) for x, y_ in zip(p2[7], preds[7]))
        out["sizes"][str(s)] = rec
        print(run.name, s, {r: round(v, 3) for r, v in rec["em"].items()}, flush=True)
    (run / "eval.json").write_text(json.dumps(out))


# ---------------- smoke / feasibility ----------------
def smoke():
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    C.self_check(500, seed=31337)
    rng = random.Random(4711)                                  # disjoint smoke examples
    for n in (1, 8, 20):                                       # codec round trip and reference arithmetic
        a, b, y = ex_from_body(*C.gen_add(rng, n))
        assert F.one_hot(torch.tensor(y), 10).argmax(-1).tolist() == y
        assert int("".join(map(str, y[::-1]))) == int("".join(map(str, a[::-1]))) + int("".join(map(str, b[::-1])))
    torch.manual_seed(0); m = Net().to(dev)
    print("params", sum(p.numel() for p in m.parameters()))
    draw = train_sampler(4711, set()); ctl = random.Random(1)
    exs = draw(32)
    for arm in "ABCD":                                         # gradient flow and memory reset
        torch.manual_seed(0); m = Net().to(dev)
        A, Bt, Y = batch_tensors(exs, dev); lv = arm_levels(arm, 32, random.Random(1)).to(dev)
        y1h = F.one_hot(Y.clamp_min(0), 10).float() * (Y >= 0).unsqueeze(-1); eps = torch.randn(4, *Y.shape, 10, device=dev)
        seen_h = []
        orig = m.step
        def spy(c, z, h, q, _o=orig):
            seen_h.append(float(h.abs().sum())); return _o(c, z, h, q)
        m.step = spy
        outs = rollout(m, m.encode(A, Bt), lv, y1h, eps, arm == "C", 4)
        loss = sum(F.cross_entropy(lg.reshape(-1, 10), Y.reshape(-1), ignore_index=-100) for lg in outs) / 4; loss.backward()
        nog = [n for n, p in m.named_parameters() if (p.grad is None or float(p.grad.abs().sum()) == 0)
               and not (arm == "C" and n.startswith("ln_h."))]     # C never reads memory: ln_h unused by design
        assert not nog, (arm, nog)
        assert (arm == "C") == all(v == 0 for v in seen_h[1:]), (arm, seen_h)
        print(arm, "levels row0", lv[0].tolist(), "grad ok, memory carried" if arm != "C" else "grad ok, memory reset")
    # tiny-batch overfit (arm D, 32 examples)
    torch.manual_seed(0); m = Net().to(dev); opt = torch.optim.AdamW(m.parameters(), 1e-3)
    A, Bt, Y = batch_tensors(exs, dev); y1h = F.one_hot(Y.clamp_min(0), 10).float() * (Y >= 0).unsqueeze(-1)
    for s in range(400):
        lv = arm_levels("D", 32, ctl).to(dev); eps = torch.randn(4, *Y.shape, 10, device=dev)
        outs = rollout(m, m.encode(A, Bt), lv, y1h, eps, False, 4)
        loss = sum(F.cross_entropy(lg.reshape(-1, 10), Y.reshape(-1), ignore_index=-100) for lg in outs) / 4
        opt.zero_grad(); loss.backward(); opt.step()
    m.eval(); r = evaluate(m, exs, dev, reads=(4, 8), seed=5)
    print("overfit: final train loss", round(float(loss), 4), "blind EM on the 32 examples", r["em"])
    # label independence at inference
    p1, _ = infer(m, [(a, b) for a, b, _ in exs], dev, 6, seed=3)
    p2, _ = infer(m, [(a, b) for a, b, _ in exs], dev, 6, seed=3)
    assert all(torch.equal(x, y) for x, y in zip(p1[5], p2[5])), "inference not deterministic for a fixed noise stream"
    print("smoke ok")


def profile(steps=200):
    dev = torch.device("cuda"); torch.backends.cuda.matmul.allow_tf32 = True; torch.backends.cudnn.allow_tf32 = True
    torch.manual_seed(0); m = Net().to(dev); opt = torch.optim.AdamW(m.parameters(), 1e-3)
    draw = train_sampler(1, set()); ctl = random.Random(1)
    for s in range(steps + 20):
        if s == 20:
            torch.cuda.synchronize(); t0 = time.time()
        A, Bt, Y = batch_tensors(draw(256), dev); lv = arm_levels("D", 256, ctl).to(dev)
        y1h = F.one_hot(Y.clamp_min(0), 10).float() * (Y >= 0).unsqueeze(-1); eps = torch.randn(4, *Y.shape, 10, device=dev)
        outs = rollout(m, m.encode(A, Bt), lv, y1h, eps, False, 4)
        loss = sum(F.cross_entropy(lg.reshape(-1, 10), Y.reshape(-1), ignore_index=-100) for lg in outs) / 4
        opt.zero_grad(); loss.backward(); opt.step()
    torch.cuda.synchronize(); dt = (time.time() - t0) / steps
    print(f"profile: {dt * 1000:.1f} ms/step at bs 256 -> 20k steps = {20000 * dt / 3600:.3f} h per run", flush=True)


# ---------------- analysis (decision rule frozen in the preregistration) ----------------
def analyze():
    arms, seeds = "ABCD", (17, 18, 19)
    E = {(a, sd): json.loads((ROOT / f"dn_{a}_s{sd}" / "eval.json").read_text()) for a in arms for sd in seeds
         if (ROOT / f"dn_{a}_s{sd}" / "eval.json").exists()}
    missing = [f"{a}{sd}" for a in arms for sd in seeds if (a, sd) not in E]
    rng = np.random.default_rng(0); NB = 2000
    P = lambda a, sd, r, n="16": np.array(E[(a, sd)]["sizes"][n]["per_item"][str(r)], float)
    out = {"missing": missing, "em": {}, "primary": {}, "contrasts_at8": {}, "gain_diff_4to8": {}}
    for a in arms:
        for n in map(str, SIZES):
            out["em"][f"{a}_n{n}"] = {r: [E[(a, sd)]["sizes"][n]["em"][str(r)] for sd in seeds if (a, sd) in E] for r in READ}

    def boot(fn):                                         # paired item bootstrap (same items across arms/updates)
        n = len(P("D", seeds[0], 4)); idx = rng.integers(0, n, (NB, n))
        vals = np.array([fn(ix) for ix in idx]); return [float(np.quantile(vals, .05)), float(np.quantile(vals, .95))]

    ok = all((a, sd) in E for a in arms for sd in seeds)
    if ok:
        d48 = [P("D", sd, 8).mean() - P("D", sd, 4).mean() for sd in seeds]
        out["primary"] = {"D_gain_4to8_per_seed": d48, "mean": float(np.mean(d48)),
                          "ci90": boot(lambda ix: np.mean([P("D", sd, 8)[ix].mean() - P("D", sd, 4)[ix].mean() for sd in seeds])),
                          "D_lost_initially_correct_per_seed": [E[("D", sd)]["sizes"]["16"]["r2w_4to8"] for sd in seeds],
                          "D_gained_per_seed": [E[("D", sd)]["sizes"]["16"]["w2r_4to8"] for sd in seeds]}
        for x in "ABC":
            c = [P("D", sd, 8).mean() - P(x, sd, 8).mean() for sd in seeds]
            g = [(P("D", sd, 8).mean() - P("D", sd, 4).mean()) - (P(x, sd, 8).mean() - P(x, sd, 4).mean()) for sd in seeds]
            out["contrasts_at8"][f"D-{x}"] = {"per_seed": c, "mean": float(np.mean(c)), "n_pos": int(sum(v > 0 for v in c)),
                                            "ci90": boot(lambda ix: np.mean([P("D", sd, 8)[ix].mean() - P(x, sd, 8)[ix].mean() for sd in seeds]))}
            out["gain_diff_4to8"][f"D-{x}"] = {"per_seed": g, "mean": float(np.mean(g))}
        prom = (out["primary"]["mean"] >= 0.05 and all(out["contrasts_at8"][f"D-{x}"]["mean"] >= 0.03 for x in "ABC")
                and all(out["contrasts_at8"][f"D-{x}"]["n_pos"] >= 2 for x in "ABC"))
        leak = all(E[k]["sizes"]["16"]["leakage_check_identical"] for k in E)
        out["leakage_all_identical"] = leak
        out["verdict"] = "inconclusive (leakage check failed)" if not leak else ("promising" if prom else "mixed or negative")
        out["by_L_n16"] = {a: {b: {r: float(np.mean([E[(a, sd)]["sizes"]["16"]["em_by_L"][b][str(r)] for sd in seeds])) for r in READ}
                               for b in E[(a, seeds[0])]["sizes"]["16"]["em_by_L"]} for a in arms}
        out["perturb_n16"] = {a: {k: float(np.mean([E[(a, sd)]["sizes"]["16"]["perturb"][k] for sd in seeds]))
                                  for k in E[(a, seeds[0])]["sizes"]["16"]["perturb"]} for a in arms}
        out["compute_control_n16"] = {a: {"traj16_em16": float(np.mean([E[(a, sd)]["sizes"]["16"]["em"]["16"] for sd in seeds])),
                                          "restart4x4_vote_em": float(np.mean([E[(a, sd)]["sizes"]["16"]["restart4x4_vote_em"] for sd in seeds])),
                                          "single_traj_em4": float(np.mean([E[(a, sd)]["sizes"]["16"]["em"]["4"] for sd in seeds]))} for a in arms}
        out["wall_s_16updates_n16"] = {a: float(np.mean([E[(a, sd)]["sizes"]["16"]["wall_s_16"] for sd in seeds])) for a in arms}
    else:
        out["verdict"] = "inconclusive (missing runs)"
    (REPO / "reports/science_v2/denoising_pilot_results.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({k: out[k] for k in ("missing", "verdict", "primary", "contrasts_at8", "gain_diff_4to8") if k in out}, indent=1, default=float))
    for a in arms:
        for n in map(str, SIZES):
            print(a, n, {r: [round(v, 3) for v in vs] for r, vs in out["em"][f"{a}_n{n}"].items()})


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "smoke":
        smoke()
    elif cmd == "profile":
        profile()
    elif cmd == "panels":
        panels()
    elif cmd == "train":
        train(json.loads(sys.argv[2]))
    elif cmd == "eval":
        eval_run(sys.argv[2])
    elif cmd == "analyze":
        analyze()
