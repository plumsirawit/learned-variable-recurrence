#!/usr/bin/env python3
"""Training-depth ablation (spec train_depth_ablation_spec.md + director amendments A1-A6), Euler launcher.
Training uses pd_fp16/train_tacgen.py = the byte copy of main e17c0544 plus only Euler addendum 1's change (spec
"amp": "fp16" -> fp16 autocast + GradScaler; without it every scaler call is the identity and bf16 is unchanged),
and pd_tacgen.py unchanged (sigma = 0, as the 2x2). The trainer's own memory guard (micro-batches of <= 8 block applications, whole-batch token-sum
normalisation) already makes large r-bar fit; no TBPTT. Additions, all outside the trainer's arithmetic:
  A1  at each of the trainer's evaluations (every eval_every = 5,000 steps and the last step), save the weights to
      RUN/ckpt_step<N>.pt and log dev NLL per char at r = r-bar and r = 3 (trainer's 2,000-example dev subsample,
      bf16 autocast as the trainer) to RUN/ckpt_log.jsonl. The hook is the model's eval->train switch that the trainer
      makes right after each evaluation; the RNG streams (python random, rrng, torch) are not touched.
  A2  stop (exit 3) on a non-finite NLL or NLL(r-bar) > 2 x the r-bar = 3 reference (2x2 INJ, same seed) at the same
      step fraction (nearest of the reference's 5k evaluations); the job reruns once with lr 5e-4 ("lrhalf").
Modes: train SPEC_JSON (spec keys as the trainer + "a2_ref": path of the reference log.jsonl)
       depth RUN OUT_JSON RLIST   (pd_depth.py measurement with the r list extended and the step diagnostics at max r)
       greedy RUN OUT_JSON R1 R2  (greedy agreement R1 vs R2 on 200 dev goals, as in the 2x2)
Env: PD_DS, PD_RUNS."""
import json, math, os, random, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
mode = sys.argv[1]
if mode == "train":
    sys.argv = [sys.argv[0], sys.argv[2]]
import train_tacgen as TG                       # noqa: E402
TG.DS = Path(os.environ["PD_DS"]); TG.ROOT = Path(os.environ["PD_RUNS"])
import pd_tacgen                                # noqa: E402,F401
import torch                                    # noqa: E402
import torch.nn.functional as F                 # noqa: E402


def dev_subsample(sp):
    dv = TG.load("dev", sp["track"]); return random.Random(7).sample(dv, min(2000, len(dv)))


@torch.no_grad()
def nll_at(m, dev_b, V, r, dev):
    if m.loop:
        m.r_eval = r
    tot = n = 0
    for i in range(0, len(dev_b), 64):
        ids, tgt = TG.batchify(dev_b[i:i + 64], dev)
        with torch.autocast(dev.type, dtype=TG.AMP_DTYPE, enabled=dev.type == "cuda"):
            l = F.cross_entropy(m(ids).float().view(-1, V), tgt.view(-1), ignore_index=-100, reduction="sum")
        tot += float(l); n += int((tgt != -100).sum())
    return tot / n


if mode == "train":
    sp = TG.SPEC; base = TG.model_from_spec
    ref = [json.loads(l) for l in open(sp["a2_ref"])] if sp.get("a2_ref") else []
    ref = [(r["step"] / 30000, r["dev_nll_char"]) for r in ref]

    def model_from_spec(s, nv, vocab=None):
        m = base(s, nv, vocab); st = {"k": 0, "dev_b": None, "t0": time.time()}
        out = TG.ROOT / s["name"]; ee = s.get("eval_every", 5000); steps = s["steps"]
        rbar = s["loop"]["r"] if s.get("loop") else None
        orig_train = m.train

        def train(mode=True):
            was_eval = not m.training
            res = orig_train(mode)
            if mode and was_eval:                   # right after one of the trainer's evaluations
                st["k"] += 1; step = min(st["k"] * ee, steps)
                dev = next(m.parameters()).device
                torch.save(m.state_dict(), out / f"ckpt_step{step}.pt")
                if st["dev_b"] is None:
                    st["dev_b"] = [TG.encode(g, t, vocab) for g, t in dev_subsample(s)]
                orig_train(False); rr = rbar or 0
                rec = {"step": step, "frac": round(step / steps, 4), "s": round(time.time() - st["t0"])}
                if rbar:
                    rec["nll_rbar"] = nll_at(m, st["dev_b"], nv, rbar, dev); rec["nll_r3"] = nll_at(m, st["dev_b"], nv, 3, dev)
                    m.r_eval = rbar
                else:
                    rec["nll_rbar"] = rec["nll_r3"] = nll_at(m, st["dev_b"], nv, 3, dev)
                orig_train(True)
                bad = not math.isfinite(rec["nll_rbar"])
                # A2 comparison only where the reference has a point: its evaluations are at fractions 1/6 ... 1, so a
                # checkpoint earlier than 1/6 - 0.05 is not compared (the smoke showed early-step NLL vs the 5k point).
                if ref and not bad and rec["frac"] >= ref[0][0] - 0.05:
                    rv = min(ref, key=lambda x: abs(x[0] - rec["frac"]))[1]; rec["a2_ref"] = rv
                    bad = rec["nll_rbar"] > 2 * rv
                rec["a2_stop"] = bad
                with open(out / "ckpt_log.jsonl", "a") as f:
                    f.write(json.dumps(rec) + "\n")
                print("CKPT " + json.dumps(rec), flush=True)
                if bad:
                    (out / "A2_DIVERGED").write_text(json.dumps(rec)); os._exit(3)
                if os.environ.get("TDA_STOP_AT") and step >= int(os.environ["TDA_STOP_AT"]):   # smoke only
                    print("SMOKE_STOP", step, flush=True); os._exit(0)
            return res
        m.train = train
        return m
    TG.model_from_spec = model_from_spec
    TG.main()
elif mode in ("depth", "greedy"):
    run, outp = Path(sys.argv[2]), Path(sys.argv[3]); dev = torch.device("cuda")
    sp = json.loads((run / "result.json").read_text())["spec"]; vocab = json.loads((run / "vocab.json").read_text())
    TG.GOAL_MAX = sp.get("goal_max", TG.GOAL_MAX); V = len(vocab) + 4
    TG.AMP_DTYPE = torch.float16 if (os.environ.get("TDA_AMP") or sp.get("amp")) == "fp16" else torch.bfloat16  # eval in the run's class
    m = TG.model_from_spec(sp, V, vocab).to(dev); m.load_state_dict(torch.load(run / "weights.pt", map_location=dev)); m.eval()
    dsub = dev_subsample(sp)
    if mode == "depth":
        rl = [int(x) for x in sys.argv[4].split(",")]
        dev_b = [TG.encode(g, t, vocab) for g, t in dsub]
        res = {"run": run.name, "pd": sp.get("pd", "rln" if sp.get("loop") else "dense"), "nll_by_r": {}}
        if not m.loop:
            res["nll_by_r"] = {"dense": nll_at(m, dev_b, V, 0, dev)}
        else:
            for r in rl:
                res["nll_by_r"][r] = nll_at(m, dev_b, V, r, dev); print(r, round(res["nll_by_r"][r], 5), flush=True)
            # pd_depth.py diagnostics, run to the largest r: relative step, turning cosine, pre-LN norm (fp32, 200 ex.)
            R = max(rl); a, nb = m.loop["pre"], m.loop["core"]; bl = list(m.blocks); pdf = sp.get("pd")
            rel = [[] for _ in range(R)]; turn = [[] for _ in range(R)]
            with torch.no_grad():
                for i in range(0, min(200, len(dev_b)), 20):
                    ids, tgt = TG.batchify(dev_b[i:i + 20], dev); sel = tgt != -100
                    x = m.emb(ids)
                    for b in bl[:a]: x = b(x, m.rope)
                    h0 = x; hs = [x]
                    for t in range(R):
                        y = x + m.gamma * h0 if pdf == "inj" else x
                        for b in bl[a:a + nb]: y = b(y, m.rope)
                        x = m.loop_ln(y); hs.append(x)
                    for t in range(1, R + 1):
                        d1 = (hs[t] - hs[t - 1])[sel]; rel[t - 1].append(float((d1.norm(dim=-1) / hs[t - 1][sel].norm(dim=-1)).mean()))
                        if t >= 2:
                            d0 = (hs[t - 1] - hs[t - 2])[sel]; turn[t - 1].append(float(F.cosine_similarity(d1, d0, dim=-1).mean()))
            mean = lambda v: sum(v) / len(v) if v else None
            res["diag_maxr"] = {"R": R, "rel_step": [mean(v) for v in rel], "turn_cos": [mean(v) for v in turn]}
            if pdf == "inj": res["gamma_absmean"] = float(m.gamma.detach().abs().mean())
        outp.write_text(json.dumps(res, indent=1) + "\n"); print(json.dumps({"run": run.name, "done": True}))
    else:
        r1, r2 = int(sys.argv[4]), int(sys.argv[5]); inv = {i: ch for ch, i in vocab.items()}; sub = dsub[:200]; outs = {}
        with torch.no_grad():
            for r in (r1, r2):
                m.r_eval = r; o = []
                for i in range(0, len(sub), 50):
                    o += TG.greedy_batch(m, [g for g, _ in sub[i:i + 50]], vocab, inv, dev)
                outs[r] = o
        res = {"run": run.name, "r1": r1, "r2": r2, "agree": sum(a == b for a, b in zip(outs[r1], outs[r2])) / len(sub),
               "greedy_em": {r: sum(a == t for a, (_, t) in zip(outs[r], sub)) / len(sub) for r in outs}}
        outp.write_text(json.dumps(res, indent=1) + "\n"); print(json.dumps(res))
