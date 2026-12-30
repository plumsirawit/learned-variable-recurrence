#!/usr/bin/env python3
"""Recurrent-state noise x input injection 2x2 (director note 2026-12-30_noise_injection_2x2_euler.md), Euler launcher.
train_tacgen.py, pd_tacgen.py and pd_depth.py in this directory are byte copies of LVR main e17c0544 (unchanged).
New spec key "noise_sigma" (default 0): during model.train() only, after every loop iteration's loop_ln, the carried
state becomes x + sigma * rms(x).detach() * eps, eps ~ N(0, I) fresh per iteration and token, rms per token over d.
It is a forward hook on loop_ln (state-dict keys unchanged; eval and r_eval untouched; for "inj" the anchor h0 is the
prelude output, taken before any loop_ln, so it stays clean). sigma = 0 registers no hook: the code path, RNG stream
and outputs are the unchanged recipe's. Paths: PD_DS = dataset dir ({train,dev}.jsonl.gz), PD_RUNS = runs dir
(holds the shared vocab.json); the copies' /tmp/lvr-spongn defaults are overridden here.
Usage: pd_noise.py train SPEC_JSON | pd_noise.py depth RUN_DIR OUT_JSON [--device cuda]"""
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
elif mode == "depth":
    sys.argv = [str(HERE / "pd_depth.py")] + sys.argv[2:]
    runpy.run_path(str(HERE / "pd_depth.py"), run_name="__main__")
