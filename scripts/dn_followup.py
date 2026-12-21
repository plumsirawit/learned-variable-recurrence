#!/usr/bin/env python3
"""Interface follow-up to the denoising pilot (owner-authorized 21 Dec 2026; reports/science_v2/interface_followup_prereg.md).
3 x 2 factorial on decoy-corrected C-ADD, dev only. Reuses scripts/dn_pilot.py unchanged.

Candidate interface (the ONLY architectural difference; memory h' = LN_h(x) in every arm):
  S: softmax(logits)            (simplex, near-discrete; = the pilot's model)
  L: raw logits                 (unbounded continuous)
  N: logits / RMS(logits)       (continuous, scale-normalized per slot; not a simplex)
Training: A = ordinary recurrent training (observation is pure noise); D = ordered denoising curriculum
(0, .25, .5, .75) with 25% blind rollouts, exactly as in the pilot.
Data: the pilot's mixture plus PAIRED decoys: a run of k digit pairs summing to 9 whose deciding pair (just below the
run) generates a carry (sum >= 10, run digits 0) or not (sum <= 8, run digits 9); the two items of a pair differ only
at the deciding digit pair. Usage: dn_followup.py smoke | panels | train '<json>' | eval RUN_DIR | analyze
"""
import importlib.util, json, math, random, sys, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
_argv = sys.argv; sys.argv = [sys.argv[0]]
spec_ = importlib.util.spec_from_file_location("dn", str(HERE / "dn_pilot.py")); dn = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(dn)
sys.argv = _argv

ROOT = dn.ROOT
PANEL_SEED_FU = 2026122200
READS = (1, 2, 4, 8, 12, 16, 32)
KBINS = ((1, 4), (5, 8), (9, 99))
P_PAIR = 0.5                              # fraction of training draws that are (one member of) a paired decoy


class NetFU(dn.Net):
    def __init__(s, d=416, J=2, iface="S"):
        super().__init__(d, J); s.iface = iface                # step() is the pilot's: memory h' = LN_h(x)

    def cand(s, lg):
        if s.iface == "S":
            return lg.softmax(-1)
        if s.iface == "N":
            return lg / lg.pow(2).mean(-1, keepdim=True).add(1e-6).sqrt()
        return lg


def _fin(a, b):
    a, b = a + [0], b + [0]
    tot = int("".join(map(str, a[::-1]))) + int("".join(map(str, b[::-1])))
    return a, b, [int(c) for c in str(tot).zfill(len(a))[::-1]]


def pair_items(rng, n, k):
    """A carry and a no-carry item that differ only at the deciding pair s-1 below a 9-run at s..s+k-1."""
    a = [rng.randrange(10) for _ in range(n)]; b = [rng.randrange(10) for _ in range(n)]
    s = rng.randrange(1, n - k + 1)
    for i in range(s, s + k):
        a[i] = rng.randrange(10); b[i] = 9 - a[i]
    x = rng.randrange(1, 10); ac, bc = a[:], b[:]; ac[s - 1], bc[s - 1] = 9, x            # sum >= 10: carry
    y = rng.randrange(0, 9); an, bn = a[:], b[:]; an[s - 1], bn[s - 1] = y, rng.randrange(0, 9 - y)   # sum <= 8
    return _fin(ac, bc), _fin(an, bn)


def panels_fu():
    p = ROOT / "panels_fu.json"
    if p.exists():
        return json.loads(p.read_text())
    out = {}
    for n in dn.SIZES:
        rng = random.Random(PANEL_SEED_FU + n); seen = set(); items = []
        def add(a, b, y, typ, k):
            if dn.key(a, b) in seen:
                return False
            seen.add(dn.key(a, b)); items.append({"a": a, "b": b, "y": y, "type": typ, "k": k, "L": dn.carry_len(a, b)}); return True
        c = 0
        while c < 400:                                         # 400 pairs = 800 items, k uniform in 1..n-1
            k = rng.randint(1, n - 1); pc, pn_ = pair_items(rng, n, k)
            if dn.key(pc[0], pc[1]) in seen or dn.key(pn_[0], pn_[1]) in seen:
                continue
            add(*pc, "carry", k); add(*pn_, "nocarry", k); items[-1]["pair"] = items[-2]["pair"] = c; c += 1
        c = 0
        while c < 200:
            a, b, y = dn.ex_from_body(*dn.C.gen_add(rng, n, rng.choice([None] + list(range(1, n + 1)))))
            c += add(a, b, y, "natural", 0)
        out[str(n)] = items
        print(f"panel_fu n={n}: {len(items)}; decoy k hist", np.bincount([it['k'] for it in items if it['type'] == 'nocarry']).tolist(), flush=True)
    p.write_text(json.dumps(out))
    return out


def sampler_fu(seed, excl):
    rng = random.Random(seed)

    def draw(bs, nmax=8):
        exs = []
        while len(exs) < bs:
            n = rng.randint(1, nmax)
            if rng.random() < P_PAIR and n >= 2:
                pc, pn_ = pair_items(rng, n, rng.randint(1, n - 1))
                for it in (pc, pn_):                           # both members (balanced carry / no-carry)
                    if dn.key(it[0], it[1]) not in excl and len(exs) < bs:
                        exs.append(it)
                continue
            else:
                a, b, y = dn.ex_from_body(*dn.C.gen_add(rng, n, rng.choice([None] + list(range(1, n + 1)))))
            if dn.key(a, b) not in excl:
                exs.append((a, b, y))
        return exs
    return draw


def rollout(m, c, levels, y1h, eps, steps):
    Bn, T, _ = c.shape
    z = torch.zeros(Bn, T, 10, device=c.device); h = torch.zeros(Bn, T, m.d, device=c.device); outs = []
    for k in range(steps):
        ak = levels[:, k].view(-1, 1, 1)
        lg, h = m.step(c, z, h, ak * y1h + torch.sqrt(1 - ak ** 2) * eps[k])
        z = m.cand(lg); outs.append(lg)
    return outs


def make_model(spec, dev):
    return NetFU(spec.get("d", 416), spec.get("J", 2), spec["iface"]).to(dev)


def required_updates(k):
    """Updates needed for the deciding pair to reach the far end of a k-run at 2 slots per update (+1 to read)."""
    return math.ceil((k + 1) / 2) + 1


def train(spec):
    arm, seed, steps, bs = spec["arm"], spec["seed"], spec.get("steps", 20000), spec.get("bs", 256)
    out = ROOT / spec["name"]; out.mkdir(parents=True, exist_ok=True)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.backends.cuda.matmul.allow_tf32 = True; torch.backends.cudnn.allow_tf32 = True
    torch.manual_seed(seed); m = make_model(spec, dev); npar = sum(p.numel() for p in m.parameters())
    excl = {dn.key(it["a"], it["b"]) for pn in (dn.panels(), panels_fu()) for s in pn.values() for it in s}
    draw = sampler_fu(seed, excl); ctl = random.Random(seed * 7 + 3)
    gen = torch.Generator(device=dev); gen.manual_seed(seed * 13 + 5)
    opt = torch.optim.AdamW(m.parameters(), lr=spec.get("lr", 1e-3), betas=(0.9, 0.99), weight_decay=0.01)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 500) * 0.5 * (1 + math.cos(math.pi * min(1, s / steps))))
    log = open(out / "train_log.jsonl", "w"); t0 = time.time(); K = 4; nonfinite = 0
    for s in range(steps):
        A, Bt, Y = dn.batch_tensors(draw(bs), dev)
        lv = dn.arm_levels(arm, bs, ctl).to(dev)
        y1h = F.one_hot(Y.clamp_min(0), 10).float() * (Y >= 0).unsqueeze(-1)
        eps = torch.randn(K, *Y.shape, 10, device=dev, generator=gen)
        outs = rollout(m, m.encode(A, Bt), lv, y1h, eps, K)
        loss = sum(F.cross_entropy(lg.reshape(-1, 10), Y.reshape(-1), ignore_index=-100) for lg in outs) / K
        opt.zero_grad(set_to_none=True); loss.backward()
        gn = float(torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0))
        if not math.isfinite(gn):
            nonfinite += 1; opt.zero_grad(set_to_none=True)          # skip the step; counted and reported
        else:
            opt.step()
        sched.step()
        if s % 500 == 0 or s == steps - 1:
            rec = {"step": s, "loss": float(loss), "gnorm": gn, "nonfinite": nonfinite, "s": round(time.time() - t0, 1)}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(spec["name"], rec, flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps({"spec": spec, "n_params": npar, "train_s": round(time.time() - t0, 1),
                                                 "final_loss": float(loss), "nonfinite_steps": nonfinite}))


@torch.no_grad()
def infer(m, inp, dev, steps, seed, perturb_at=None, bs=500, mode="normal"):
    """mode: normal | no_cand (candidate fed back as zeros: memory only) | no_mem (memory reset each update)."""
    preds = [[] for _ in range(steps)]; pert = [[] for _ in range(steps)]; norms = [[] for _ in range(steps)]
    for s0 in range(0, len(inp), bs):
        chunk = inp[s0:s0 + bs]
        A, Bt, _ = dn.batch_tensors([(a, b, [0] * len(a)) for a, b in chunk], dev); Bn, T = A.shape
        eps = torch.stack([torch.randn(steps, T, 10, generator=torch.Generator().manual_seed(seed * 1_000_003 + s0 + i))
                           for i in range(Bn)], 1).to(dev)
        c = m.encode(A, Bt); z = torch.zeros(Bn, T, 10, device=dev); h = torch.zeros(Bn, T, m.d, device=dev); br = None
        for k in range(steps):
            lg, h = m.step(c, z, torch.zeros_like(h) if mode == "no_mem" else h, eps[k])
            z = torch.zeros_like(lg) if mode == "no_cand" else m.cand(lg)
            preds[k].append(lg.argmax(-1).cpu()); norms[k].append(float(h.norm(dim=-1).mean()))
            if perturb_at is not None:
                if k + 1 == perturb_at:
                    g = torch.Generator().manual_seed(seed + 99 + s0)
                    lens = torch.tensor([len(a) for a, _ in chunk]); slot = (torch.rand(Bn, generator=g) * lens).long()
                    cur = lg.argmax(-1); ar = torch.arange(Bn)
                    wrong = ((cur[ar, slot].cpu() + 1 + (torch.rand(Bn, generator=g) * 9).long()) % 10).to(dev)
                    zp = z.clone(); row = zp[ar, slot]
                    if m.iface == "S":
                        zp[ar, slot] = F.one_hot(wrong, 10).float()
                    else:                                              # swap argmax to the wrong digit, same scale
                        hi, lo = row.max(-1).values, row.min(-1).values
                        zp[ar, slot] = lo[:, None] + (hi - lo)[:, None] * F.one_hot(wrong, 10).float()
                    br = (zp, h.clone()); pert[k].append(cur.cpu())
                elif br is not None:
                    lgb, hb = m.step(c, br[0], br[1], eps[k]); br = (m.cand(lgb), hb); pert[k].append(lgb.argmax(-1).cpu())
    return preds, pert, [np.mean(v, 0).tolist() for v in norms]     # per update: (memory, candidate, logit) norms


def eval_run(run_dir):
    run = Path(run_dir); spec = json.loads((run / "result.json").read_text())["spec"]
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    m = make_model(spec, dev); m.load_state_dict(torch.load(run / "weights.pt", map_location=dev)); m.eval()
    pn = panels_fu(); out = {"spec": spec, "sizes": {}}
    for n in dn.SIZES:
        its = pn[str(n)]; inp = [(it["a"], it["b"]) for it in its]
        t0 = time.time(); preds, _, norms = infer(m, inp, dev, max(READS), seed=n)
        rec = {"wall_s": round(time.time() - t0, 2), "mem_norm_by_update": norms, "per_item": {}, "em": {}, "strata": {}}
        for r in READS:
            em, _ = dn.score(preds[r - 1], its); rec["per_item"][r] = em; rec["em"][r] = float(np.mean(em))
        for typ in ("carry", "nocarry", "natural"):
            for lo, hi in (KBINS if typ != "natural" else ((0, 0),)):
                idx = [i for i, it in enumerate(its) if it["type"] == typ and lo <= it["k"] <= hi]
                if idx:
                    rec["strata"][f"{typ}_k{lo}-{hi}"] = {"n": len(idx), **{r: float(np.mean([rec["per_item"][r][i] for i in idx])) for r in READS}}
        # stability beyond the required number of updates (paired decoys): correct at the required update and still at 32
        req = {i: min([r for r in READS if r >= required_updates(it["k"])] or [32]) for i, it in enumerate(its) if it["type"] != "natural"}
        rec["correct_at_required"] = float(np.mean([rec["per_item"][req[i]][i] for i in req]))
        rec["still_correct_at32_given_correct_at_required"] = float(np.mean([rec["per_item"][32][i] for i in req if rec["per_item"][req[i]][i]] or [np.nan]))
        both = [i for i, it in enumerate(its) if it["type"] == "carry"]
        pmap = {it["pair"]: i for i, it in enumerate(its) if it["type"] == "nocarry"}
        rec["pair_both_correct_by_update"] = {r: float(np.mean([rec["per_item"][r][i] * rec["per_item"][r][pmap[its[i]["pair"]]] for i in both])) for r in READS}
        e4, e8 = np.array(rec["per_item"][4]), np.array(rec["per_item"][8])
        rec["w2r_4to8"], rec["r2w_4to8"] = int(((e4 == 0) & (e8 == 1)).sum()), int(((e4 == 1) & (e8 == 0)).sum())
        if n == 16:
            _, pp, _ = infer(m, inp, dev, 8, seed=n, perturb_at=4); pe8, _ = dn.score(pp[7], its); ue8 = rec["per_item"][8]
            rec["perturb"] = {"unpert_em8": float(np.mean(ue8)), "pert_em8": float(np.mean(pe8)),
                              "recovery_given_unpert_correct": float(np.mean([p for p, u in zip(pe8, ue8) if u] or [np.nan]))}
            for md in ("no_cand", "no_mem"):                                # memory-bypass check
                pm, _, _ = infer(m, inp, dev, 16, seed=n, mode=md)
                rec[f"bypass_{md}"] = {r: float(np.mean(dn.score(pm[r - 1], its)[0])) for r in (4, 8, 16)}
                rec[f"bypass_{md}_k9plus"] = {r: float(np.mean([e for e, it in zip(dn.score(pm[r - 1], its)[0], its) if it["k"] >= 9 and it["type"] != "natural"])) for r in (8, 16)}
            fake = [(it["a"], it["b"]) for it in its]                       # answers never enter inference
            p2, _, _ = infer(m, fake, dev, 8, seed=n)
            rec["leakage_check_identical"] = all(torch.equal(x, y) for x, y in zip(p2[7], preds[7]))
        out["sizes"][str(n)] = rec
        print(run.name, n, {r: round(v, 3) for r, v in rec["em"].items()}, flush=True)
    (run / "eval.json").write_text(json.dumps(out))


IFACES, TRAINS, SEEDS = ("S", "L", "N"), ("A", "D"), (17, 18, 19)
ARMS = tuple(i + t for i in IFACES for t in TRAINS)


def analyze():
    E = {(a, s): json.loads((ROOT / f"fu_{a}_s{s}" / "eval.json").read_text()) for a in ARMS for s in SEEDS
         if (ROOT / f"fu_{a}_s{s}" / "eval.json").exists()}
    out = {"missing": [f"{a}{s}" for a in ARMS for s in SEEDS if (a, s) not in E]}
    if out["missing"]:
        out["verdict"] = "inconclusive (missing runs)"
    else:
        rng = np.random.default_rng(0)
        its = panels_fu()["16"]
        prim = np.array([i for i, it in enumerate(its) if it["type"] != "natural" and it["k"] >= 9])   # extrapolative
        P = lambda a, s, r: np.array(E[(a, s)]["sizes"]["16"]["per_item"][str(r)], float)[prim]
        IDX = rng.integers(0, len(prim), (2000, len(prim)))
        prim_em = {a: {r: [float(P(a, s, r).mean()) for s in SEEDS] for r in READS} for a in ARMS}

        def contrast(x, y, r=16):
            per = [P(x, s, r).mean() - P(y, s, r).mean() for s in SEEDS]
            bt = [np.mean([P(x, s, r)[ix].mean() - P(y, s, r)[ix].mean() for s in SEEDS]) for ix in IDX]
            return {"per_seed": per, "mean": float(np.mean(per)), "n_pos": int(sum(v > 0 for v in per)),
                    "ci90": [float(np.quantile(bt, .05)), float(np.quantile(bt, .95))]}
        out["n_primary_items"] = int(len(prim))
        out["primary_em_n16_k9plus"] = prim_em
        out["H1_S_minus_L_trainA"] = h1 = contrast("SA", "LA")
        out["H2a_N_minus_L_trainA"] = h2a = contrast("NA", "LA")
        out["H2b_S_minus_N_trainA"] = h2b = contrast("SA", "NA")
        out["H3_curriculum_D_minus_A"] = h3 = {i: contrast(i + "D", i + "A") for i in IFACES}
        out["H4_stability_em32_minus_em16"] = {a: [float(P(a, s, 32).mean() - P(a, s, 16).mean()) for s in SEEDS] for a in ARMS}
        g = lambda a, k, f=np.mean: float(f([E[(a, s)]["sizes"]["16"][k] for s in SEEDS]))
        out["stability_given_correct_at_required"] = {a: g(a, "still_correct_at32_given_correct_at_required") for a in ARMS}
        out["correct_at_required"] = {a: g(a, "correct_at_required") for a in ARMS}
        out["bypass_k9plus"] = {a: {md: {r: float(np.mean([E[(a, s)]["sizes"]["16"][f"bypass_{md}_k9plus"][str(r)] for s in SEEDS])) for r in (8, 16)}
                                    for md in ("no_cand", "no_mem")} for a in ARMS}
        out["norms_n16_mem_cand_logit"] = {a: np.mean([E[(a, s)]["sizes"]["16"]["mem_norm_by_update"] for s in SEEDS], 0).tolist() for a in ARMS}
        out["perturb_n16"] = {a: {k: float(np.mean([E[(a, s)]["sizes"]["16"]["perturb"][k] for s in SEEDS]))
                                  for k in ("unpert_em8", "pert_em8", "recovery_given_unpert_correct")} for a in ARMS}
        out["pair_both_correct_n16"] = {a: {r: float(np.mean([E[(a, s)]["sizes"]["16"]["pair_both_correct_by_update"][str(r)] for s in SEEDS])) for r in READS} for a in ARMS}
        out["strata_n16"] = {a: {k: {r: float(np.mean([E[(a, s)]["sizes"]["16"]["strata"][k][str(r)] for s in SEEDS])) for r in READS}
                                 for k in E[(a, 17)]["sizes"]["16"]["strata"]} for a in ARMS}
        out["em_all_sizes"] = {a: {n: {r: [E[(a, s)]["sizes"][str(n)]["em"][str(r)] for s in SEEDS] for r in READS} for n in dn.SIZES} for a in ARMS}
        out["leakage_all_identical"] = all(E[k]["sizes"]["16"]["leakage_check_identical"] for k in E)
        res = {"H1_interface_constraint_matters": bool(h1["mean"] >= 0.10 and h1["n_pos"] >= 2),
               "H2a_scale_normalization_recovers": bool(h2a["mean"] >= 0.10 and h2a["n_pos"] >= 2),
               "H2b_simplex_beyond_scale": bool(h2b["mean"] >= 0.10 and h2b["n_pos"] >= 2),
               "H3_curriculum_helps": {i: bool(h3[i]["mean"] >= 0.05 and h3[i]["n_pos"] >= 2) for i in IFACES},
               "H4_stable_to_32": {a: bool(np.mean(out["H4_stability_em32_minus_em16"][a]) >= -0.02) for a in ARMS},
               "memory_bypass_flag": {a: bool(out["bypass_k9plus"][a]["no_cand"][16] >= np.mean(prim_em[a][16]) - 0.05) for a in ARMS}}
        out["decisions"] = res
        out["verdict"] = "inconclusive (leakage check failed)" if not out["leakage_all_identical"] else "see decisions"
    (HERE.parent / "reports/science_v2/interface_followup_results.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({k: out.get(k) for k in ("missing", "verdict", "decisions", "primary_em_n16_k9plus", "H1_S_minus_L_trainA", "H2a_N_minus_L_trainA",
                                              "H2b_S_minus_N_trainA", "H3_curriculum_D_minus_A", "H4_stability_em32_minus_em16", "bypass_k9plus")}, indent=1, default=float))


def smoke():
    dev = torch.device("cpu"); torch.set_num_threads(8)
    rng = random.Random(4712)
    for _ in range(2000):                                          # paired items: arithmetic, carry/no-carry, single-pair difference
        n = rng.randint(2, 20); k = rng.randint(1, n - 1)
        for a, b, y in pair_items(rng, n, k):
            assert int("".join(map(str, y[::-1]))) == int("".join(map(str, a[::-1]))) + int("".join(map(str, b[::-1])))
        (ac, bc, yc), (an, bn, yn) = pair_items(random.Random(n * 1000 + k), n, k)
        diff = [i for i in range(len(ac)) if (ac[i], bc[i]) != (an[i], bn[i])]
        assert len(diff) == 1, diff
        s = diff[0] + 1
        assert all(d == 0 for d in yc[s:s + k]) and all(d == 9 for d in yn[s:s + k]), (yc, yn, s, k)
    exs = sampler_fu(4712, set())(32)
    for iface in IFACES:
        torch.manual_seed(0); m = NetFU(iface=iface); opt = torch.optim.AdamW(m.parameters(), 1e-3); ctl = random.Random(1)
        A, Bt, Y = dn.batch_tensors(exs, dev); y1h = F.one_hot(Y.clamp_min(0), 10).float() * (Y >= 0).unsqueeze(-1)
        for st in range(300):
            outs = rollout(m, m.encode(A, Bt), dn.arm_levels("D", 32, ctl), y1h, torch.randn(4, *Y.shape, 10), 4)
            loss = sum(F.cross_entropy(lg.reshape(-1, 10), Y.reshape(-1), ignore_index=-100) for lg in outs) / 4
            opt.zero_grad(); loss.backward()
            if st == 0:
                nog = [nm for nm, p in m.named_parameters() if p.grad is None or float(p.grad.abs().sum()) == 0]
                assert not nog, (iface, nog)
            opt.step()
        m.eval(); its = [{"a": a, "b": b, "y": y} for a, b, y in exs]
        p, _, nr = infer(m, [(it["a"], it["b"]) for it in its], dev, 8, seed=3)
        z = m.cand(torch.randn(3, 10) * 5)
        print(iface, "overfit loss", round(float(loss.detach()), 4), "blind EM@4", np.mean(dn.score(p[3], its)[0]),
              "cand norms of random logits", [round(float(v), 2) for v in z.norm(dim=-1)])
    print("smoke ok")


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"smoke": smoke, "panels": panels_fu, "analyze": analyze}.get(cmd, lambda: None)()
    if cmd == "train":
        train(json.loads(sys.argv[2]))
    elif cmd == "eval":
        eval_run(sys.argv[2])
