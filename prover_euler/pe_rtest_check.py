"""Probe 1 Part B: check the r override of the cached program against the model's own loop (model.py forward with
r_now = r in train mode, which is the only place model.py runs r != 3; no dropout in the model). CPU, fp32.
For r in {1, 2, 4, 6}: max |logit diff| over a real prompt + 12 decoded tokens, cached prefill + steps vs full forward.
Usage: pe_rtest_check.py BUNDLE REPO CKPT"""
import json, os, sys
bundle, repo, ck = sys.argv[1:4]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(bundle, "code/anc12")); sys.path.insert(0, repo)
import torch
from pe_kvpolicy import CachedPolicy
torch.manual_seed(0)
out = {}
for r in (1, 2, 3, 4, 6):
    pol = CachedPolicy(ck, device="cpu", cached=True, r_test=r); m = pol.m
    assert not any(isinstance(x, torch.nn.Dropout) and x.p > 0 for x in m.modules())
    prompt = pol._ids("x y : ℕ\nh : x + 0 = y\n⊢ y = x") + [1]
    seq = prompt + [int(t) for t in torch.randint(4, len(pol.vocab) + 4, (12,))]
    with torch.no_grad():
        logits, cache = pol.prefill(prompt, 1); cached = [logits[0]]
        for j, t in enumerate(seq[len(prompt):-1]):
            cached.append(pol.step(torch.tensor([t]), len(prompt) + j, cache)[0])
        m.train(); m.r_now = r
        full = m(torch.tensor([seq]))[0].float(); m.eval()
    ref = full[len(prompt) - 1:len(seq) - 1]
    out[r] = float((torch.stack(cached) - ref).abs().max())
print(json.dumps({"max_abs_logit_diff_by_r": out}))
