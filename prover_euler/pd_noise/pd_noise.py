#!/usr/bin/env python3
"""Recurrent-state noise x input injection 2x2 (director note 2026-12-30_noise_injection_2x2_euler.md), Euler launcher.
train_tacgen.py, pd_tacgen.py and pd_depth.py in this directory are byte copies of LVR main e17c0544 (unchanged).
New spec key "noise_sigma" (default 0): during model.train() only, after every loop iteration's loop_ln, the carried
state becomes x + sigma * rms(x).detach() * eps, eps ~ N(0, I) fresh per iteration and token, rms per token over d.
It is a forward hook on loop_ln (state-dict keys unchanged; eval and r_eval untouched; for "inj" the anchor h0 is the
prelude output, taken before any loop_ln, so it stays clean). sigma = 0 registers no hook: the code path, RNG stream
and outputs are the unchanged recipe's. Paths: PD_DS = dataset dir ({train,dev}.jsonl.gz), PD_RUNS = runs dir
(holds the shared vocab.json); the copies' /tmp/lvr-spongn defaults are overridden here.
greedy: Science amendment 4 - greedy agreement between r = 3 and r in {4, 6, 8} on the first 200 of the trainer's
2,000-example dev subsample (random.Random(7)), with the trainer's own greedy_batch; also greedy exact match per r.
Usage: pd_noise.py train SPEC_JSON | pd_noise.py depth RUN_DIR OUT_JSON [--device cuda] | pd_noise.py greedy RUN_DIR OUT_JSON"""
import os, runpy, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
mode = sys.argv[1]
if mode == "train":
    sys.argv = [sys.argv[0], sys.argv[2]]            # train_tacgen reads SPEC from argv[1] at import
import train_tacgen as TG                            # noqa: E402
TG.DS = Path(os.environ["PD_DS"]); TG.ROOT = Path(os.environ["PD_RUNS"])
import pd_tacgen                                     # noqa: E402,F401  (installs the pd families)


def noise_hook(sigma):
    def hook(mod, inp, out):
        if not mod.training:
            return out
        rms = out.detach().float().pow(2).mean(-1, keepdim=True).sqrt().to(out.dtype)
        return out + sigma * rms * TG.torch.randn_like(out)
    return hook


base = TG.model_from_spec


def model_from_spec(sp, nv, vocab=None):
    m = base(sp, nv, vocab)
    s = float(sp.get("noise_sigma", 0.0))
    if s > 0:
        assert getattr(m, "loop", None) and m.loop.get("ln"), "noise_sigma needs an R-LN loop"
        m.loop_ln.register_forward_hook(noise_hook(s))
    return m


TG.model_from_spec = model_from_spec
if mode == "train":
    TG.main()
elif mode == "greedy":
    import json, random
    import torch
    run, outp = Path(sys.argv[2]), Path(sys.argv[3]); dev = torch.device("cuda")
    sp = json.loads((run / "result.json").read_text())["spec"]; vocab = json.loads((run / "vocab.json").read_text())
    TG.GOAL_MAX = sp.get("goal_max", TG.GOAL_MAX); inv = {i: ch for ch, i in vocab.items()}
    m = TG.model_from_spec(sp, len(vocab) + 4, vocab).to(dev); m.load_state_dict(torch.load(run / "weights.pt", map_location=dev)); m.eval()
    dv = TG.load("dev", sp["track"]); sub = random.Random(7).sample(dv, min(2000, len(dv)))[:200]
    outs = {}
    with torch.no_grad():
        for r in (3, 4, 6, 8):
            m.r_eval = r; o = []
            for i in range(0, len(sub), 50):
                o += TG.greedy_batch(m, [g for g, _ in sub[i:i + 50]], vocab, inv, dev)
            outs[r] = o
    res = {"run": run.name, "n": len(sub), "greedy_em": {r: sum(a == t for a, (_, t) in zip(outs[r], sub)) / len(sub) for r in outs},
           "agree_with_r3": {r: sum(a == b for a, b in zip(outs[3], outs[r])) / len(sub) for r in (4, 6, 8)}}
    outp.write_text(json.dumps(res, indent=1) + "\n"); print(json.dumps(res))
elif mode == "depth":
    sys.argv = [str(HERE / "pd_depth.py")] + sys.argv[2:]
    runpy.run_path(str(HERE / "pd_depth.py"), run_name="__main__")
