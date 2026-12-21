#!/usr/bin/env python3
"""2 x 2 isolation after the interface follow-up (owner-authorized 21 Dec 2026; reports/science_v2/isolation_prereg.md).
Decoy-corrected C-ADD, dev only. Reuses scripts/dn_pilot.py and scripts/dn_followup.py unchanged.

Single carried channel: NO candidate feedback (z = 0 at every update), so the memory h is the only state passed
between updates (as in C0's R, whose residual stream is the only carried state). Observation = pure noise (plain).
Factor 1, carried-state normalization:  "ln":  h' = LN_h(x)     "raw": h' = x  (unnormalized residual, as in C0's R)
Factor 2, supervision:                  "all": cross-entropy at every update   "fin": only at the final update (C0)
Training depth K ~ U{2..6} per step, the same sequence for every arm (C0 used 1 + Poisson(2) capped at 6).
Usage: dn_isolation.py smoke | train '<json>' | eval RUN_DIR | analyze
"""
import importlib.util, json, math, random, sys, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
_argv = sys.argv; sys.argv = [sys.argv[0]]
_s = importlib.util.spec_from_file_location("fu", str(HERE / "dn_followup.py")); fu = importlib.util.module_from_spec(_s); _s.loader.exec_module(fu)
sys.argv = _argv
dn = fu.dn; ROOT = dn.ROOT
READS = (1, 2, 4, 6, 8, 12, 16, 32)
KMIN, KMAX = 2, 6


class NetIso(dn.Net):
    def __init__(s, d=416, J=2, mem="ln"):
        super().__init__(d, J); s.mem = mem; s.iface = "none"

    def step(s, c, z, h, q):
        x = s.wc(c) + s.wz(z) + s.wq(q) + h
        for _ in range(s.J):
            x = s.block(x)
        return s.wo(s.ln_o(x)), (s.ln_h(x) if s.mem == "ln" else x)

    def cand(s, lg):
        return torch.zeros_like(lg)                              # no candidate feedback: memory is the only channel


def make_model(spec, dev):
    return NetIso(spec.get("d", 416), spec.get("J", 2), spec["mem"]).to(dev)


def train(spec):
    seed, steps, bs = spec["seed"], spec.get("steps", 20000), spec.get("bs", 256)
    out = ROOT / spec["name"]; out.mkdir(parents=True, exist_ok=True)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.backends.cuda.matmul.allow_tf32 = True; torch.backends.cudnn.allow_tf32 = True
    torch.manual_seed(seed); m = make_model(spec, dev); npar = sum(p.numel() for p in m.parameters())
    excl = {dn.key(it["a"], it["b"]) for pn in (dn.panels(), fu.panels_fu()) for s_ in pn.values() for it in s_}
    draw = fu.sampler_fu(seed, excl); krng = random.Random(seed * 31 + 7)
    gen = torch.Generator(device=dev); gen.manual_seed(seed * 13 + 5)
    opt = torch.optim.AdamW(m.parameters(), lr=spec.get("lr", 1e-3), betas=(0.9, 0.99), weight_decay=0.01)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 500) * 0.5 * (1 + math.cos(math.pi * min(1, s / steps))))
    log = open(out / "train_log.jsonl", "w"); t0 = time.time(); nonfinite = 0
    for s in range(steps):
        K = krng.randint(KMIN, KMAX)
        A, Bt, Y = dn.batch_tensors(draw(bs), dev)
        eps = torch.randn(K, *Y.shape, 10, device=dev, generator=gen)
        outs = fu.rollout(m, m.encode(A, Bt), torch.zeros(bs, K, device=dev), torch.zeros(*Y.shape, 10, device=dev), eps, K)
        ce = [F.cross_entropy(lg.reshape(-1, 10), Y.reshape(-1), ignore_index=-100) for lg in outs]
        loss = sum(ce) / K if spec["sup"] == "all" else ce[-1]
        opt.zero_grad(set_to_none=True); loss.backward()
        gn = float(torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0))
        if not math.isfinite(gn) or not math.isfinite(float(loss)):
            nonfinite += 1; opt.zero_grad(set_to_none=True)
        else:
            opt.step()
        sched.step()
        if s % 500 == 0 or s == steps - 1:
            rec = {"step": s, "K": K, "loss": float(loss), "final_ce": float(ce[-1]), "gnorm": gn, "nonfinite": nonfinite, "s": round(time.time() - t0, 1)}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(spec["name"], rec, flush=True)
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps({"spec": spec, "n_params": npar, "train_s": round(time.time() - t0, 1),
                                                 "final_loss": float(loss), "nonfinite_steps": nonfinite}))


def primary_idx(its):
    """Items whose required updates exceed the training maximum depth (6): paired decoys with k >= 12."""
    return [i for i, it in enumerate(its) if it["type"] != "natural" and fu.required_updates(it["k"]) > KMAX]


def eval_run(run_dir):
    run = Path(run_dir); spec = json.loads((run / "result.json").read_text())["spec"]
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    m = make_model(spec, dev); m.load_state_dict(torch.load(run / "weights.pt", map_location=dev)); m.eval()
    pn = fu.panels_fu(); out = {"spec": spec, "sizes": {}}
    for n in dn.SIZES:
        its = pn[str(n)]; inp = [(it["a"], it["b"]) for it in its]
        preds, _, norms = fu.infer(m, inp, dev, max(READS), seed=n)
        rec = {"mem_norm_by_update": norms, "per_item": {}, "em": {}}
        for r in READS:
            em, _ = dn.score(preds[r - 1], its); rec["per_item"][r] = em; rec["em"][r] = float(np.mean(em))
        pi = primary_idx(its)
        rec["n_primary"] = len(pi)
        rec["em_primary"] = {r: float(np.mean([rec["per_item"][r][i] for i in pi])) if pi else None for r in READS}
        indist = [i for i, it in enumerate(its) if it["type"] != "natural" and fu.required_updates(it["k"]) <= KMAX]
        rec["em_within_trained_depth"] = {r: float(np.mean([rec["per_item"][r][i] for i in indist])) if indist else None for r in READS}
        req = {i: min([r for r in READS if r >= fu.required_updates(its[i]["k"])] or [32]) for i in range(len(its)) if its[i]["type"] != "natural"}
        ok = [i for i in req if rec["per_item"][req[i]][i]]
        rec["correct_at_required"] = float(np.mean([rec["per_item"][req[i]][i] for i in req]))
        rec["still_correct_at32_given_correct_at_required"] = float(np.mean([rec["per_item"][32][i] for i in ok])) if ok else None
        out["sizes"][str(n)] = rec
        print(run.name, n, {r: round(v, 3) for r, v in rec["em"].items()}, "primary", rec["em_primary"], flush=True)
    (run / "eval.json").write_text(json.dumps(out))


MEMS, SUPS, SEEDS = ("ln", "raw"), ("all", "fin"), (17, 18, 19)
ARMS = tuple(f"{m}-{s}" for m in MEMS for s in SUPS)


def analyze():
    E = {(a, s): json.loads((ROOT / f"iso_{a}_s{s}" / "eval.json").read_text()) for a in ARMS for s in SEEDS
         if (ROOT / f"iso_{a}_s{s}" / "eval.json").exists()}
    out = {"missing": [f"{a}{s}" for a in ARMS for s in SEEDS if (a, s) not in E]}
    if out["missing"]:
        out["verdict"] = "inconclusive (missing runs)"
    else:
        pn = fu.panels_fu(); rng = np.random.default_rng(0)
        # primary: pooled n = 16 and n = 20 items needing > 6 updates
        def vec(a, s, r):
            return np.concatenate([np.array(E[(a, s)]["sizes"][n]["per_item"][str(r)], float)[primary_idx(pn[n])] for n in ("16", "20")])
        N = len(vec(ARMS[0], 17, 16)); IDX = rng.integers(0, N, (2000, N))

        def contrast(x, y, r=16):
            per = [vec(x, s, r).mean() - vec(y, s, r).mean() for s in SEEDS]
            bt = [np.mean([vec(x, s, r)[ix].mean() - vec(y, s, r)[ix].mean() for s in SEEDS]) for ix in IDX]
            return {"per_seed": per, "mean": float(np.mean(per)), "n_pos": int(sum(v > 0 for v in per)),
                    "ci90": [float(np.quantile(bt, .05)), float(np.quantile(bt, .95))]}
        out["n_primary"] = N
        out["primary_em"] = {a: {r: [float(vec(a, s, r).mean()) for s in SEEDS] for r in READS} for a in ARMS}
        out["within_trained_depth_em_n16"] = {a: {r: [E[(a, s)]["sizes"]["16"]["em_within_trained_depth"][str(r)] for s in SEEDS] for r in READS} for a in ARMS}
        out["I1_norm_effect"] = {sp: contrast(f"ln-{sp}", f"raw-{sp}") for sp in SUPS}
        out["I2_supervision_effect"] = {mm: contrast(f"{mm}-all", f"{mm}-fin") for mm in MEMS}
        out["I3_stability_em32_minus_em16"] = {a: [float(vec(a, s, 32).mean() - vec(a, s, 16).mean()) for s in SEEDS] for a in ARMS}
        out["mem_norm_n16"] = {a: {s: [round(x, 2) for x in E[(a, s)]["sizes"]["16"]["mem_norm_by_update"]] for s in SEEDS} for a in ARMS}
        out["still_correct_at32_given_correct_at_required_n16"] = {a: [E[(a, s)]["sizes"]["16"]["still_correct_at32_given_correct_at_required"] for s in SEEDS] for a in ARMS}
        out["em_all_sizes"] = {a: {n: {r: [E[(a, s)]["sizes"][str(n)]["em"][str(r)] for s in SEEDS] for r in READS} for n in dn.SIZES} for a in ARMS}
        out["decisions"] = {
            "I1_normalization_matters": {sp: bool(out["I1_norm_effect"][sp]["mean"] >= 0.10 and out["I1_norm_effect"][sp]["n_pos"] >= 2) for sp in SUPS},
            "I2_per_iteration_supervision_matters": {mm: bool(out["I2_supervision_effect"][mm]["mean"] >= 0.10 and out["I2_supervision_effect"][mm]["n_pos"] >= 2) for mm in MEMS},
            "I3_stable_to_32": {a: bool(np.mean(out["I3_stability_em32_minus_em16"][a]) >= -0.02) for a in ARMS}}
        out["verdict"] = "see decisions"
    (HERE.parent / "reports/science_v2/isolation_results.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps({k: out.get(k) for k in ("missing", "verdict", "decisions", "primary_em", "I1_norm_effect", "I2_supervision_effect", "I3_stability_em32_minus_em16")}, indent=1, default=float))


def smoke():
    dev = torch.device("cpu"); torch.set_num_threads(8)
    exs = fu.sampler_fu(4713, set())(32)
    A, Bt, Y = dn.batch_tensors(exs, dev)
    for mem in MEMS:
        for sup in SUPS:
            torch.manual_seed(0); m = NetIso(mem=mem); opt = torch.optim.AdamW(m.parameters(), 1e-3); kr = random.Random(1)
            for st in range(300):
                K = kr.randint(KMIN, KMAX)
                outs = fu.rollout(m, m.encode(A, Bt), torch.zeros(32, K), torch.zeros(*Y.shape, 10), torch.randn(K, *Y.shape, 10), K)
                ce = [F.cross_entropy(lg.reshape(-1, 10), Y.reshape(-1), ignore_index=-100) for lg in outs]
                loss = sum(ce) / K if sup == "all" else ce[-1]
                opt.zero_grad(); loss.backward()
                if st == 0:
                    nog = [nm for nm, p in m.named_parameters() if p.grad is None or float(p.grad.abs().sum()) == 0]
                    allowed = {"wz.weight", "wz.bias"} | ({"ln_h.weight", "ln_h.bias"} if mem == "raw" else set())
                    assert set(nog) <= allowed, (mem, sup, nog)      # wz unused: no candidate feedback by design
                torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
            m.eval(); its = [{"a": a, "b": b, "y": y} for a, b, y in exs]
            p, _, nr = fu.infer(m, [(it["a"], it["b"]) for it in its], dev, 16, seed=3)
            print(mem, sup, "overfit final CE", round(float(ce[-1].detach()), 4), "EM@4/6/16",
                  [float(np.mean(dn.score(p[r - 1], its)[0])) for r in (4, 6, 16)], "mem norm @1,6,16", [round(nr[i], 1) for i in (0, 5, 15)])
    print("smoke ok")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "smoke":
        smoke()
    elif cmd == "train":
        train(json.loads(sys.argv[2]))
    elif cmd == "eval":
        eval_run(sys.argv[2])
    elif cmd == "analyze":
        analyze()
