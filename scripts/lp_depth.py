#!/usr/bin/env python3
"""Learning pilot 2 (director aea628e6; 42M draft programme_c/depth_curriculum_prereg_draft.md §3), model change as a
SUBCLASS so the frozen TacGen code is untouched. Importing this module registers the family in
train_tacgen.model_from_spec (spec keys "lp_inj": bool, "lp_K": int) and a KV-cached path in kv_decode.

DepthTacGen = TacGen R-LN loop family plus
  (a) no depth limit (TacGen has none; the Programme C fit.py cap of 6 does not apply here);
  (b) input re-injection: each core pass reads A [s; e], A in R^{d x 2d} initialised to [I, 0] (function-preserving),
      e = prelude output; s <- loop_ln(core(A [s; e]));
  (c) truncated backpropagation: in training, when r > K the first r - K core passes run without gradient and the
      carried state is detached; at r <= K the step is identical to the untruncated one.
Self-test (CPU fp32): lp_depth.py  -> parity tests P1-P5, JSON on stdout, exit 1 on any failure."""
import json, sys
from pathlib import Path
import torch
import torch.nn as nn
sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_tacgen as TG


class DepthTacGen(TG.TacGen):
    def __init__(self, nv, inj=False, K=None, **kw):
        super().__init__(nv, **kw)
        assert self.loop and self.loop.get('ln'), 'DepthTacGen extends the R-LN loop family'
        d = self.emb.weight.shape[1]
        self.K = K
        self.inj = None
        if inj:
            self.inj = nn.Linear(2 * d, d, bias=False)
            with torch.no_grad():
                self.inj.weight.zero_(); self.inj.weight[:, :d] = torch.eye(d)

    def load_state_dict(self, sd, strict=True, **kw):
        if self.inj is not None and 'inj.weight' not in sd:       # base checkpoint without A: keep A = [I, 0]
            sd = dict(sd); sd['inj.weight'] = self.inj.weight.detach().clone()
        return super().load_state_dict(sd, strict=strict, **kw)

    def _core_pass(self, x, e, run):
        if self.inj is not None:
            x = self.inj(torch.cat([x, e], -1))
        a, nb = self.loop['pre'], self.loop['core']
        for b in list(self.blocks)[a:a + nb]:
            x = run(b, x)
        return self.loop_ln(x)

    def forward(self, ids, keep=None, hidden=False):
        x = self.emb(ids); mask = None; T = ids.shape[1]
        if keep is not None:
            cau = torch.ones(T, T, dtype=torch.bool, device=ids.device).tril()[None] & keep[:, None, :]
            mask = (cau | torch.eye(T, dtype=torch.bool, device=ids.device)[None])[:, None]
        run = lambda b, x: b(x, self.rope, mask=mask) if mask is not None else b(x, self.rope)
        a, nb = self.loop['pre'], self.loop['core']; bl = list(self.blocks)
        for b in bl[:a]:
            x = run(b, x)
        e = x
        r = self.r_now if self.training else self.r_eval
        n_ng = r - self.K if (self.training and self.K and r > self.K) else 0
        if n_ng:
            with torch.no_grad():
                for _ in range(n_ng):
                    x = self._core_pass(x, e, run)
            x = x.detach()
        for _ in range(r - n_ng):
            x = self._core_pass(x, e, run)
        for b in bl[a + nb:]:
            x = run(b, x)
        x = self.ln(x)
        return (self.head(x), x) if hidden else self.head(x)


_base_from_spec = TG.model_from_spec


def model_from_spec(sp, nv, vocab=None):
    if not (sp.get('lp_inj') or sp.get('lp_K')):
        return _base_from_spec(sp, nv, vocab)
    return DepthTacGen(nv, inj=bool(sp.get('lp_inj')), K=sp.get('lp_K'), d=sp.get('d', 320), L=sp.get('L', 4),
                       h=sp.get('h', 8), ffn=sp.get('ffn', 1280), loop=sp.get('loop'))


TG.model_from_spec = model_from_spec

import kv_decode as KV  # noqa: E402
_base_fc = KV.forward_cached


def forward_cached(m, ids, p0, caches):
    if not isinstance(m, DepthTacGen):
        return _base_fc(m, ids, p0, caches)
    x = m.emb(ids); out = []; a, nb = m.loop['pre'], m.loop['core']; bl = list(m.blocks)
    i = 0
    for b in bl[:a]:
        x, kv = KV._block(b, m, x, p0, caches[i] if caches else None); out.append(kv); i += 1
    e = x
    for _ in range(m.r_eval):
        if m.inj is not None:
            x = m.inj(torch.cat([x, e], -1))
        for b in bl[a:a + nb]:
            x, kv = KV._block(b, m, x, p0, caches[i] if caches else None); out.append(kv); i += 1
        x = m.loop_ln(x)
    for b in bl[a + nb:]:
        x, kv = KV._block(b, m, x, p0, caches[i] if caches else None); out.append(kv); i += 1
    return m.head(m.ln(x))[:, -1], out


KV.forward_cached = forward_cached


def _selftest():
    torch.manual_seed(0); torch.set_num_threads(8)
    LOOP = {'pre': 1, 'core': 2, 'coda': 1, 'r': 3, 'ln': True}
    kw = dict(d=64, h=4, ffn=128, loop=dict(LOOP))
    nv = 437; rep = {}
    base = TG.TacGen(nv, **kw).eval()
    dt = DepthTacGen(nv, inj=True, K=8, **kw); dt.load_state_dict(base.state_dict()); dt.eval()
    ids = torch.randint(4, nv, (3, 50))
    # P1: A = [I, 0] reproduces the unmodified model at every r in 1..6 (bit-exact expected)
    d1 = 0.0
    for r in range(1, 7):
        base.r_eval = dt.r_eval = r
        with torch.no_grad():
            d1 = max(d1, (base(ids) - dt(ids)).abs().max().item())
    rep['P1_inj_identity_r1to6_maxdiff'] = d1
    # P2: r = 48 forward equals 48 explicit core applications
    dt.r_eval = 48
    with torch.no_grad():
        run = lambda b, x: b(x, dt.rope)
        x = dt.emb(ids); x = run(dt.blocks[0], x); e = x
        for _ in range(48):
            x = dt.loop_ln(run(dt.blocks[2], run(dt.blocks[1], dt.inj(torch.cat([x, e], -1)))))
        x = dt.head(dt.ln(run(dt.blocks[3], x)))
        rep['P2_r48_explicit_maxdiff'] = (x - dt(ids)).abs().max().item()
    # P3: at r <= K a truncated training step equals the untruncated one (gradients identical)
    def grads(m, r):
        m.train(); m.r_now = r; m.zero_grad()
        tgt = torch.randint(4, nv, (3, 50))
        torch.manual_seed(1); loss = nn.functional.cross_entropy(m(ids).view(-1, nv), tgt.view(-1)); loss.backward()
        return {n: p.grad.clone() for n, p in m.named_parameters() if p.grad is not None}
    full = DepthTacGen(nv, inj=True, K=None, **kw); full.load_state_dict(dt.state_dict())
    torch.manual_seed(5); g_t = grads(dt, 8); torch.manual_seed(5); g_f = grads(full, 8)
    rep['P3_trunc_eq_full_at_r8_maxgraddiff'] = max((g_t[n] - g_f[n]).abs().max().item() for n in g_f)
    # P4: at r = 20 > K the truncated step equals a manual detach-after-(r-K) reference
    torch.manual_seed(5); g_t = grads(dt, 20)
    class Ref(DepthTacGen):
        def forward(self, ids, keep=None, hidden=False):
            run = lambda b, x: b(x, self.rope)
            x = run(self.blocks[0], self.emb(ids)); e = x
            for i in range(self.r_now):
                if i == self.r_now - self.K:
                    x = x.detach()
                x = self._core_pass(x, e, run)
            return self.head(self.ln(run(self.blocks[3], x)))
    ref = Ref(nv, inj=True, K=8, **kw); ref.load_state_dict(dt.state_dict())
    torch.manual_seed(5); g_r = grads(ref, 20)
    rep['P4_trunc_r20_vs_manual_maxgraddiff'] = max((g_t[n] - g_r[n]).abs().max().item() for n in g_r)
    rep['P4_param_sets_equal'] = sorted(g_t) == sorted(g_r)
    # P5: KV-cached decoding equals the uncached forward (logits; fp32) for the injected model at r = 12
    dt.eval(); dt.r_eval = 12
    seq = ids[0].tolist()
    with torch.no_grad():
        fullL = dt(torch.tensor([seq]))[0]
        lg, c = KV.forward_cached(dt, torch.tensor([seq[:20]]), 0, None); d5 = (lg[0] - fullL[19]).abs().max().item()
        for j in range(20, 50):
            lg, c = KV.forward_cached(dt, torch.tensor([[seq[j]]]), j, c); d5 = max(d5, (lg[0] - fullL[j]).abs().max().item())
    rep['P5_kv_vs_full_r12_maxlogitdiff'] = d5
    rep['params_added'] = dt.inj.weight.numel()
    ok = (rep['P1_inj_identity_r1to6_maxdiff'] == 0.0 and rep['P2_r48_explicit_maxdiff'] < 1e-5 and
          rep['P3_trunc_eq_full_at_r8_maxgraddiff'] == 0.0 and rep['P4_trunc_r20_vs_manual_maxgraddiff'] < 1e-6 and
          rep['P4_param_sets_equal'] and rep['P5_kv_vs_full_r12_maxlogitdiff'] < 1e-4)
    rep['ok'] = ok
    print(json.dumps(rep, indent=1))
    return ok


if __name__ == '__main__':
    sys.exit(0 if _selftest() else 1)
