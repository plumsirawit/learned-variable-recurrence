#!/usr/bin/env python3
"""KV-cached sampling for TacGen (dense and R-LN loop families; not gmask/struct, not ptr). Opt-in for NEW runs.

Equivalent to m4_search.Policy.sample in distribution and, in fp32, numerically to ~1e-5. Under bf16 autocast it is
NOT bit-identical (cache vs recompute round differently), so it must never replace the uncached path inside a frozen
comparison. The shared prompt is encoded once (batch 1) and broadcast to the k rows.
Self-test (CPU): kv_decode.py RUN_DIR [n_goals]"""
import json, sys, time
from pathlib import Path
import torch
import torch.nn.functional as F
sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_tacgen as TG


def _apps(m):
    """Ordered block applications of one forward pass, with the loop LN marker (None = apply loop_ln)."""
    if m.loop and m.loop.get("ln"):
        a, nb = m.loop["pre"], m.loop["core"]; bl = list(m.blocks); r = m.r_now if m.training else m.r_eval
        seq = bl[:a]
        for _ in range(r):
            seq += bl[a:a + nb] + [None]
        return seq + bl[a + nb:]
    return list(m.block_seq())


def _rope_at(m, x, p0):
    T = x.shape[-2]; c, s = m.cos[p0:p0 + T], m.sin[p0:p0 + T]
    x1, x2 = x[..., ::2], x[..., 1::2]
    return torch.stack((x1 * c - x2 * s, x1 * s + x2 * c), -1).flatten(-2)


def _block(b, m, x, p0, cache):
    B, T, D = x.shape
    q, k, v = b.qkv(b.ln1(x)).view(B, T, 3, b.h, D // b.h).permute(2, 0, 3, 1, 4)
    q, k = _rope_at(m, q, p0), _rope_at(m, k, p0)
    if cache is not None:
        k = torch.cat([cache[0], k], 2); v = torch.cat([cache[1], v], 2)
    y = F.scaled_dot_product_attention(q, k, v, is_causal=cache is None and T > 1)
    x = x + b.o(y.transpose(1, 2).reshape(B, T, D))
    return x + b.f2(F.gelu(b.f1(b.ln2(x)))), (k, v)


def forward_cached(m, ids, p0, caches):
    """ids (B, T) at absolute positions p0..; caches: list per block application of (k, v) or None. Returns
    logits of the last position and the updated caches."""
    x = m.emb(ids); out = []
    for i, b in enumerate(_apps(m)):
        if b is None:
            x = m.loop_ln(x); out.append(None); continue
        x, kv = _block(b, m, x, p0, caches[i] if caches else None); out.append(kv)
    return m.head(m.ln(x))[:, -1], out


@torch.no_grad()
def sample(m, prompt, k, temp, maxt, eos, dev, autocast=True):
    ac = dict(device_type=dev.type, dtype=torch.bfloat16, enabled=autocast and dev.type == "cuda")
    with torch.autocast(**ac):
        logits, caches = forward_cached(m, torch.tensor([prompt], device=dev), 0, None)
    caches = [None if c is None else (c[0].expand(k, -1, -1, -1).contiguous(), c[1].expand(k, -1, -1, -1).contiguous())
              for c in caches]
    logits = logits.float().expand(k, -1)
    lp = torch.zeros(k, device=dev); done = torch.zeros(k, dtype=torch.bool, device=dev); outs = []; pos = len(prompt)
    for _ in range(maxt):
        logp = torch.log_softmax(logits, -1)
        nxt = torch.multinomial(torch.softmax(logits / temp, -1), 1)[:, 0]
        nxt[0] = logp[0].argmax()
        nxt = torch.where(done, torch.full_like(nxt, eos), nxt)
        lp += torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0])
        outs.append(nxt); done |= nxt == eos
        if bool(done.all()):
            break
        with torch.autocast(**ac):
            logits, caches = forward_cached(m, nxt[:, None], pos, caches)
        logits = logits.float(); pos += 1
    return torch.stack(outs, 1).tolist(), lp.tolist()


if __name__ == "__main__":
    run = Path(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    torch.set_num_threads(2)
    sp = json.loads((run / "result.json").read_text())["spec"]; vocab = json.loads((run / "vocab.json").read_text())
    TG.GOAL_MAX = sp.get("goal_max", TG.GOAL_MAX)
    m = TG.model_from_spec(sp, len(vocab) + 4, vocab); m.load_state_dict(torch.load(run / "weights.pt", map_location="cpu")); m.eval()
    dev = torch.device("cpu")
    goals = [json.loads(l)["goal"] for l in open("/tmp/lvr-spongn/mathlib_ds/dev_theorems.jsonl")][:n]
    rep = {"run": run.name, "max_logit_diff": 0.0, "goals": n, "sample_equal": 0, "t_full": 0.0, "t_kv": 0.0}
    for g in goals:
        s, _ = TG.encode(g, "", vocab); prompt = s[:-1]
        # teacher-forced logit check over 40 decoded positions
        seq = prompt + [vocab.get(c, 3) for c in "simp only [foo, bar] at h ⊢; exact h.trans le_rfl"[:40]]
        with torch.no_grad():
            full = m(torch.tensor([seq]))[0]
            lg, c = forward_cached(m, torch.tensor([prompt]), 0, None)
            d = (lg[0] - full[len(prompt) - 1]).abs().max().item()
            for j in range(len(prompt), len(seq)):
                lg, c = forward_cached(m, torch.tensor([[seq[j]]]), j, c)
                d = max(d, (lg[0] - full[j]).abs().max().item())
        rep["max_logit_diff"] = max(rep["max_logit_diff"], d)
        # sampling: same generator state, full-recompute vs cached
        def full_sample():
            ids = torch.tensor([prompt] * 8); lp = torch.zeros(8); done = torch.zeros(8, dtype=torch.bool); outs = []
            with torch.no_grad():
                for _ in range(160):
                    logits = m(ids)[:, -1].float(); logp = torch.log_softmax(logits, -1)
                    nxt = torch.multinomial(torch.softmax(logits, -1), 1)[:, 0]; nxt[0] = logp[0].argmax()
                    nxt = torch.where(done, torch.full_like(nxt, TG.EOS), nxt)
                    lp += torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0])
                    outs.append(nxt); done |= nxt == TG.EOS; ids = torch.cat([ids, nxt[:, None]], 1)
                    if bool(done.all()): break
            return torch.stack(outs, 1).tolist()
        torch.manual_seed(7); t = time.time(); a = full_sample(); rep["t_full"] += time.time() - t
        torch.manual_seed(7); t = time.time(); b, _ = sample(m, prompt, 8, 1.0, 160, TG.EOS, dev); rep["t_kv"] += time.time() - t
        rep["sample_equal"] += a == b
    rep["speedup"] = round(rep["t_full"] / max(rep["t_kv"], 1e-9), 2)
    print(json.dumps(rep))
