"""sigma = 0 unit check (director note): at a fixed seed, the launcher's model (pd_noise.model_from_spec, sigma = 0)
vs the unchanged recipe's model (pd_tacgen-installed train_tacgen.model_from_spec): initial weights bit-identical and
train-mode forward logits bit-identical on 8 dev rows at r_now = 1..6 (forward on GPU is deterministic); sigma > 0:
train mode differs, eval mode bit-identical. RLN and INJ. Usage: unit_check.py (env PD_DS, PD_RUNS)"""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.argv = [sys.argv[0], "x"]
import torch
import train_tacgen as TG
TG.DS = Path(os.environ["PD_DS"]); TG.ROOT = Path(os.environ["PD_RUNS"])
import pd_tacgen  # noqa
base = TG.model_from_spec                                   # the unchanged recipe's constructor
src = open(HERE / "pd_noise.py").read(); ns = {"TG": TG, "base": base}
exec(src[src.index("def noise_hook"):src.index("TG.model_from_spec = model_from_spec")].replace("base = TG.model_from_spec\n", ""), ns)
new = ns["model_from_spec"]
vocab = json.loads((TG.ROOT / "vocab.json").read_text()); V = len(vocab) + 4; dev = torch.device("cuda")
TG.GOAL_MAX = 1200
dv = TG.load("dev", "auto")[:8]; ids, _ = TG.batchify([TG.encode(g, t, vocab) for g, t in dv], dev)
out = {}
for fam in ("rln", "inj"):
    sp = {"loop": {"pre": 1, "core": 2, "coda": 1, "r": 3, "ln": True}, **({"pd": "inj"} if fam == "inj" else {})}
    def build(f, s):
        torch.manual_seed(1); m = f(dict(sp, noise_sigma=s) if s is not None else sp, V, vocab).to(dev)
        if fam == "inj":
            with torch.no_grad(): m.gamma.normal_(0, 0.1, generator=torch.Generator().manual_seed(5)) if False else m.gamma.copy_(torch.linspace(-0.2, 0.2, m.gamma.numel()))
        return m
    a, b = build(base, None), build(new, 0.0)
    sa, sb = a.state_dict(), b.state_dict()
    row = {"init_bit_identical": sa.keys() == sb.keys() and all(torch.equal(sa[k], sb[k]) for k in sa)}
    a.train(); b.train(); same = True
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        for r in range(1, 7):
            a.r_now = b.r_now = r; same &= bool(torch.equal(a(ids), b(ids)))
    row["train_forward_bit_identical_r1_6"] = same
    c = build(new, 0.1); c.load_state_dict(sa)
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        c.train(); a.train(); a.r_now = c.r_now = 3; row["sigma0.1_train_differs"] = not torch.equal(a(ids), c(ids))
        c.eval(); a.eval(); row["sigma0.1_eval_bit_identical"] = bool(torch.equal(a(ids), c(ids)))
    out[fam] = row
print(json.dumps(out))
