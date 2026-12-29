#!/usr/bin/env python3
"""Programme S stage 2 pre-training checks (CPU): environment self-check, E equivalence (g == 0 reproduces R-LN
exactly), float64 gradcheck of E's modulated path, parameter and FLOP matching (torch FlopCounterMode, forward +
backward). Writes reports/science_v2/programme_s/stage2_tests.json."""
import json
import os
import sys
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
import torch  # noqa: E402
from torch.utils.flop_counter import FlopCounterMode  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ps2_env  # noqa: E402
import ps2_models as PM  # noqa: E402

torch.set_num_threads(2)
OUT = Path(__file__).resolve().parent.parent / "reports/science_v2/programme_s/stage2_tests.json"
res = {}

res["env_self_check"] = ps2_env.self_check()

# 1. Equivalence: E with its zero-initialised g2 equals R-LN carrying the same shared weights, bit for bit.
torch.manual_seed(0)
rln, e = PM.Net("RLN"), PM.Net("E")
missing, unexpected = e.load_state_dict(rln.state_dict(), strict=False)
assert not unexpected
assert all(k.endswith((".U", ".V")) or k.startswith(("lng", "g1", "g2")) for k in missing), missing
x = torch.randint(1, 5, (16, 1 + 2 * 12)); x[:, 0] = 0
rln.eval(); e.eval()
with torch.no_grad():
    outs = [(a - b).abs().max().item() for a, b in zip(rln(x, 12), e(x, 12))]
    outs_T = [(a - b).abs().max().item() for T in (1, 6) for a, b in zip(rln(x, 12, T), e(x, 12, T))]
res["equivalence_max_abs_diff_T3"] = max(outs)
res["equivalence_max_abs_diff_T1_T6"] = max(outs_T)
assert max(outs) == 0.0 and max(outs_T) == 0.0
with torch.no_grad():                                   # sanity: a nonzero g changes the output
    g = torch.randn(16, 8, e.rho)
    res["nonzero_g_changes_output"] = (e(x, 12, force_g=g)[0] - rln(x, 12)[0]).abs().max().item()
assert res["nonzero_g_changes_output"] > 1e-4

# 2. float64 gradcheck of E (small geometry; g2 given nonzero weights so the hypernetwork path is live).
torch.manual_seed(1)
small = PM.Net("E", d=16, h=2, f=32, rho=2, g_hidden=8).double()
with torch.no_grad():
    small.g2.weight.normal_(0, 0.5)
xs = torch.randint(1, 5, (2, 1 + 2 * 5)); xs[:, 0] = 0
emb = small.emb


def f_emb(W, U0, g2w):
    """Loss-like scalar outputs as a function of the embedding table, one U and the hypernetwork's last layer."""
    sd = {"emb.weight": W, "core.0.qkv.U": U0, "g2.weight": g2w}
    return torch.func.functional_call(small, sd, (xs, 5))


inputs = (emb.weight.detach().clone().requires_grad_(True),
          small.core[0].qkv.U.detach().clone().requires_grad_(True),
          small.g2.weight.detach().clone().requires_grad_(True))
res["gradcheck_float64"] = bool(torch.autograd.gradcheck(lambda *a: tuple(f_emb(*a)), inputs, eps=1e-6,
                                                         atol=1e-5, rtol=1e-4))

# 3. Parameters and FLOPs (forward + backward, batch 256, n = 12, all three heads in the loss).
def flops(m, n=12, bs=256):
    x = torch.randint(1, 5, (bs, 1 + 2 * n)); x[:, 0] = 0
    with FlopCounterMode(display=False) as fc:
        t, p, w = m(x, n)
        (t.sum() + p.sum() + w.sum()).backward()
    m.zero_grad(set_to_none=True)
    return fc.get_total_flops()


torch.manual_seed(0)
models = {a: PM.Net(a) for a in ("D8", "D4", "RLN", "E")}
res["params"] = {a: PM.n_params(m) for a, m in models.items()}
res["train_flops_fwd_bwd_bs256_n12"] = {a: flops(m) for a, m in models.items()}
res["block_apps"] = {a: m.block_apps() for a, m in models.items()}
P, Fl = res["params"], res["train_flops_fwd_bwd_bs256_n12"]
res["ratios"] = {
    "RLN_vs_D8_flops": Fl["RLN"] / Fl["D8"], "E_vs_D8_flops": Fl["E"] / Fl["D8"],
    "RLN_vs_D4_params": P["RLN"] / P["D4"], "E_vs_D4_params": P["E"] / P["D4"],
    "D8_vs_RLN_params": P["D8"] / P["RLN"], "D4_vs_D8_flops": Fl["D4"] / Fl["D8"]}
R = res["ratios"]
res["matched_within_5pct"] = all(abs(R[k] - 1) <= 0.05 for k in
                                 ("RLN_vs_D8_flops", "E_vs_D8_flops", "RLN_vs_D4_params", "E_vs_D4_params"))
OUT.write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps(res, indent=1))
assert res["matched_within_5pct"] and res["gradcheck_float64"]
