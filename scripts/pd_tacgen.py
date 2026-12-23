#!/usr/bin/env python3
"""Programme D 5M Lean pilot: R-LN variants for the Lean trainer and search (pilot_prereg.md).

Importing this module registers two families on top of train_tacgen's R-LN loop (spec "pd": "mom" | "inj"):
  mom: H[t+1] = LN_c(R(H[t]) + alpha (H[t] - H[t-1])), scalar alpha, alpha_0 = 0, H[-1] = H[0]
  inj: H[t+1] = LN_c(R(H[t] + gamma * H[0])),          gamma in R^d, gamma_0 = 0, H[0] = state after the prelude
alpha and gamma carry no weight decay (they are tagged; the patched AdamW builds two parameter groups).
Specs without "pd" are untouched. At initialisation both families equal R-LN exactly.
Usage (training): pd_tacgen.py train SPEC_JSON     (same spec as train_tacgen.py plus "pd")"""
import sys
from pathlib import Path
import torch
import torch.nn as nn

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _install(TG):
    if getattr(TG, "_pd_installed", False):
        return
    base_from_spec = TG.model_from_spec

    class TacGenD(TG.TacGen):
        def __init__(self, *a, pd=None, **kw):
            super().__init__(*a, **kw)
            assert self.loop and self.loop.get("ln"), "Programme D families extend R-LN"
            self.pd = pd
            d = self.emb.weight.shape[1]
            if pd == "mom":
                self.alpha = nn.Parameter(torch.zeros(())); self.alpha._no_decay = True
            elif pd == "inj":
                self.gamma = nn.Parameter(torch.zeros(d)); self.gamma._no_decay = True
            else:
                raise ValueError(pd)

        def forward(self, ids, keep=None, hidden=False):
            assert self.struct is None
            x = self.emb(ids); mask = None; T = ids.shape[1]
            if keep is not None:                      # same left-padding mask as TacGen.forward (greedy_batch)
                cau = torch.ones(T, T, dtype=torch.bool, device=ids.device).tril()[None] & keep[:, None, :]
                mask = (cau | torch.eye(T, dtype=torch.bool, device=ids.device)[None])[:, None]
            run = lambda b, x: b(x, self.rope, mask=mask) if mask is not None else b(x, self.rope)
            a, nb = self.loop["pre"], self.loop["core"]; bl = list(self.blocks)
            r = self.r_now if self.training else self.r_eval
            for b in bl[:a]:
                x = run(b, x)
            h0 = x; prev = x
            for _ in range(r):
                y = x + self.gamma * h0 if self.pd == "inj" else x
                for b in bl[a:a + nb]:
                    y = run(b, y)
                if self.pd == "mom":
                    y = y + self.alpha * (x - prev)
                prev = x
                x = self.loop_ln(y)
            for b in bl[a + nb:]:
                x = run(b, x)
            x = self.ln(x)
            return (self.head(x), x) if hidden else self.head(x)

    def model_from_spec(sp, nv, vocab=None):
        if not sp.get("pd"):
            return base_from_spec(sp, nv, vocab)
        return TacGenD(nv, d=sp.get("d", 320), L=sp.get("L", 4), h=sp.get("h", 8), ffn=sp.get("ffn", 1280),
                       loop=sp.get("loop"), pd=sp["pd"])

    base_adamw = torch.optim.AdamW

    def AdamW(params, *a, weight_decay=0.01, **kw):
        params = list(params)
        if params and isinstance(params[0], dict):
            return base_adamw(params, *a, weight_decay=weight_decay, **kw)
        dec = [p for p in params if not getattr(p, "_no_decay", False)]
        nod = [p for p in params if getattr(p, "_no_decay", False)]
        groups = [{"params": dec, "weight_decay": weight_decay}] + ([{"params": nod, "weight_decay": 0.0}] if nod else [])
        return base_adamw(groups, *a, **kw)

    TG.model_from_spec = model_from_spec
    TG.torch.optim.AdamW = AdamW
    TG.TacGenD = TacGenD
    TG._pd_installed = True


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "train":
    sys.argv = [sys.argv[0], sys.argv[2]]               # train_tacgen reads SPEC from argv[1] at import
    import train_tacgen as TG
    _install(TG)
    TG.main()
else:
    import train_tacgen as TG
    _install(TG)
