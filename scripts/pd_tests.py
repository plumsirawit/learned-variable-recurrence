#!/usr/bin/env python3
"""Programme D correctness tests (CPU, 1 thread): equivalence at init, gradients, causality, depth behaviour.
Writes reports/science_v2/programme_d/tests.json."""
import copy, json, os, sys
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import torch
torch.set_num_threads(1)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pd_models import RecLM, n_params  # noqa: E402
REPO = Path(__file__).resolve().parent.parent
V, T = 40, 24
out = {}
torch.manual_seed(0); ids = torch.randint(0, V, (3, T))

# 1. equivalence at initialization: every family reproduces R-LN exactly when started from R-LN's weights
torch.manual_seed(1); base = RecLM(V, family="rln").eval()
eq = {}
for fam in ("mom", "gate", "hist", "inj"):
    torch.manual_seed(1); m = RecLM(V, family=fam).eval()
    sd = m.state_dict(); sd.update({k: v for k, v in base.state_dict().items() if k in sd}); m.load_state_dict(sd)
    for r in (1, 3, 8):
        eq[f"{fam}_r{r}"] = (m(ids, r=r) - base(ids, r=r)).abs().max().item()
out["init_equivalence_maxabs"] = eq

# 2. gradient check (float64, tiny): analytic vs finite differences, incl. alpha / gate / mix parameters
gc = {}
for fam in ("rln", "mom", "gate", "hist", "inj"):
    torch.manual_seed(2); m = RecLM(V, d=8, h=2, f=16, family=fam).double().eval()
    with torch.no_grad():                                    # move off the init point so alpha/gate paths are active
        for p in m.parameters():
            p.add_(0.05 * torch.randn_like(p))
    x = torch.randint(0, V, (2, 7))
    def f(*ps):
        return torch.func.functional_call(m, dict(zip(names, ps)), (x,), {"r": 3}).logsumexp(-1).sum()
    names = [n for n, _ in m.named_parameters()]
    sel = [n for n in names if any(s in n for s in ("alpha", "g.", "mix", "gamma", "core.0.qkv", "ln_c"))]
    ps = [p.detach().clone().requires_grad_(n in sel) for n, p in m.named_parameters()]
    gc[fam] = bool(torch.autograd.gradcheck(lambda *q: f(*[q[sel.index(n)] if n in sel else p for n, p in zip(names, ps)]),
                                            [p for n, p in zip(names, ps) if n in sel], eps=1e-6, atol=1e-5))
out["gradcheck"] = gc

# 3. causality: changing tokens at positions >= j must not change logits at positions < j (all families, r up to 16)
ca = {}
for fam in ("rln", "mom", "gate", "hist", "inj"):
    torch.manual_seed(3); m = RecLM(V, family=fam).eval()
    with torch.no_grad():
        for p in m.parameters():
            p.add_(0.05 * torch.randn_like(p))
    worst = 0.0
    for r in (1, 3, 16):
        for j in (1, 8, 20):
            x2 = ids.clone(); x2[:, j:] = torch.randint(0, V, x2[:, j:].shape)
            worst = max(worst, (m(ids, r=r)[:, :j] - m(x2, r=r)[:, :j]).abs().max().item())
    ca[fam] = worst
out["causality_maxabs_leak"] = ca

# 4. parameter counts at the 5M pilot shape (C0 R geometry: d 320, h 8, ffn 1280, 1+2+1) and V = 437
out["params_5M"] = {fam: n_params(RecLM(437, d=320, h=8, f=1280, family=fam)) for fam in ("rln", "mom", "gate", "hist", "inj")}
out["params_5M_mom_channel"] = n_params(RecLM(437, d=320, h=8, f=1280, family="mom", alpha="channel"))
(REPO / "reports/science_v2/programme_d/tests.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
ok = all(v == 0.0 for v in eq.values()) and all(gc.values()) and all(v < 1e-6 for v in ca.values())
print("ALL PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
