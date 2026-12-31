"""KV-cached search policy for January runner checkpoints (Lean 4.37 + driver v2 harness).

Same sample() contract and sampling semantics as the bundle's EvalPolicy / pe_kvpolicy.CachedPolicy: seeding rule
torch.manual_seed(crc32(f"{sample_seed}|{file}|{decl}")), row 0 greedy, rows 1..k-1 multinomial at temperature temp,
the 192-token cap plus EOS, PAD/SEP/UNK rejection, dedup keeping the higher cumulative log-probability.
Differences, all required by the January models: the model is the runner's TacGen / TacGenD (R-LN-inj or dense, any
size, read from spec.json), and the goal text is projected with jdata.project_text (target-preserving, 1,200 characters)
instead of the tail window, exactly as in training.
  JanPolicy(run_dir, weights="weights_avg3.pt", device="cuda", r_test=None)
Self-test (python jpolicy.py RUN_DIR): cached logits vs the model's own full forward on a synthetic goal."""
import json
import sys
import zlib
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "pd_fp16"))
import jdata as J  # noqa: E402

PAD, SEP, EOS, UNK = 0, 1, 2, 3
TACW = 192


def _load_tg():
    argv = sys.argv; sys.argv = [argv[0]]
    import train_tacgen as TG
    import pd_tacgen  # noqa: F401
    sys.argv = argv
    return TG


def _rope(m, x, p0):
    T = x.shape[-2]
    c, s = m.cos[p0:p0 + T], m.sin[p0:p0 + T]
    x1, x2 = x[..., ::2], x[..., 1::2]
    return torch.stack((x1 * c - x2 * s, x1 * s + x2 * c), -1).flatten(-2)


def _blk(m, b, x, p0, cache, ci):
    B, T, D = x.shape
    q, k, v = b.qkv(b.ln1(x)).view(B, T, 3, b.h, D // b.h).permute(2, 0, 3, 1, 4)
    q, k = _rope(m, q, p0), _rope(m, k, p0)
    if len(cache["kv"]) <= ci:
        Kb = torch.empty(B, b.h, cache["cap"], D // b.h, device=x.device, dtype=k.dtype)
        cache["kv"].append([Kb, torch.empty_like(Kb)])
    Kb, Vb = cache["kv"][ci]
    Kb[:, :, p0:p0 + T] = k; Vb[:, :, p0:p0 + T] = v
    kk, vv = Kb[:, :, :p0 + T], Vb[:, :, :p0 + T]
    y = F.scaled_dot_product_attention(q, kk, vv) if T == 1 else F.scaled_dot_product_attention(q, kk, vv, is_causal=True)
    x = x + b.o(y.transpose(1, 2).reshape(B, T, D))
    return x + b.f2(F.gelu(b.f1(b.ln2(x))))


def run_cached(m, ids, p0, cache, r):
    """Mirror of TacGenD.forward (inj) / TacGen.forward (dense) over new positions, one KV cache per block application."""
    x = m.emb(ids); ci = 0; bl = list(m.blocks)
    if getattr(m, "loop", None):
        a, nb = m.loop["pre"], m.loop["core"]
        for b in bl[:a]:
            x = _blk(m, b, x, p0, cache, ci); ci += 1
        h0 = x
        for _ in range(r):
            y = x + m.gamma * h0 if getattr(m, "pd", None) == "inj" else x
            for b in bl[a:a + nb]:
                y = _blk(m, b, y, p0, cache, ci); ci += 1
            x = m.loop_ln(y)
        for b in bl[a + nb:]:
            x = _blk(m, b, x, p0, cache, ci); ci += 1
    else:
        for b in bl:
            x = _blk(m, b, x, p0, cache, ci); ci += 1
    return m.head(m.ln(x))


class JanPolicy:
    def __init__(self, run_dir, weights="weights_avg3.pt", device="cpu", r_test=None):
        run = Path(run_dir)
        self.spec = json.loads((run / "spec.json").read_text())
        self.vocab = json.loads((run / "vocab.json").read_text())
        self.inv = {i: c for c, i in self.vocab.items()}
        self.dev = torch.device(device)
        TG = _load_tg()
        TG.GOAL_MAX, TG.TAC_MAX = self.spec.get("goal_max", J.W_DEFAULT), self.spec.get("tac_max", TACW)
        self.m = TG.model_from_spec(self.spec, len(self.vocab) + 4, self.vocab).to(self.dev)
        self.m.load_state_dict(torch.load(run / weights, map_location="cpu", weights_only=False))
        self.m.eval()
        self.r = r_test or (self.spec["loop"]["r"] if self.spec.get("loop") else 1)
        self.W = self.spec.get("goal_max", J.W_DEFAULT)
        self.params = sum(p.numel() for p in self.m.parameters())
        self.arm = "JAN-" + self.spec.get("arch", "?")

    def prompt(self, goal):
        g, st = J.project_text(goal, self.W)
        if st == "drop":                                      # target alone exceeds the window: keep the target's tail
            g = goal[-self.W:]
        return [self.vocab.get(c, UNK) for c in g] + [SEP]

    @torch.no_grad()
    def sample(self, goal, k=8, temp=1.0, sample_seed=None, file="", decl="", maxt=TACW):
        if sample_seed is not None:
            sd = zlib.crc32(f"{sample_seed}|{file}|{decl}".encode())
            torch.manual_seed(sd)
            if self.dev.type == "cuda":
                torch.cuda.manual_seed_all(sd)
        prompt = self.prompt(goal)
        cache = {"cap": len(prompt) + maxt + 1, "kv": []}
        logits = run_cached(self.m, torch.tensor([prompt], device=self.dev), 0, cache, self.r)[:, -1].float()
        for kv in cache["kv"]:
            kv[0] = kv[0].repeat(k, 1, 1, 1); kv[1] = kv[1].repeat(k, 1, 1, 1)
        logits = logits.repeat(k, 1); pos = len(prompt)
        lp = torch.zeros(k, device=self.dev); done = torch.zeros(k, dtype=torch.bool, device=self.dev); outs = []
        for it in range(maxt):
            logp = torch.log_softmax(logits, -1)
            nxt = torch.multinomial(torch.softmax(logits / temp, -1), 1)[:, 0]
            nxt[0] = logp[0].argmax()
            nxt = torch.where(done, torch.full_like(nxt, EOS), nxt)
            lp += torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0])
            outs.append(nxt); done |= nxt == EOS
            if bool(done.all()):
                break
            if it + 1 < maxt:
                logits = run_cached(self.m, nxt[:, None], pos, cache, self.r)[:, -1].float(); pos += 1
        res = {}
        for row, l in zip(torch.stack(outs, 1).tolist(), lp.tolist()):
            if EOS not in row:
                continue
            body = row[:row.index(EOS)]
            if any(t in (PAD, SEP, UNK) for t in body):
                continue
            t = "".join(self.inv.get(i, "") for i in body)
            if t and t.strip() and (t not in res or res[t] < l):
                res[t] = l
        return sorted(res.items(), key=lambda x: -x[1])


if __name__ == "__main__":
    run, wts = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "weights_avg3.pt")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    pol = JanPolicy(run, wts, device=dev)
    goal = "case h\n" + "\n".join(f"h{i} : x{i} + {i} = y{i}" for i in range(80)) + "\n⊢ x0 + 0 = y0"   # synthetic, > 1,200 chars
    pr = pol.prompt(goal)
    ids = torch.tensor([pr + [5, 6, 7, 8]], device=pol.dev)
    with torch.no_grad():
        full = pol.m(ids).float()
        cache = {"cap": ids.shape[1] + 1, "kv": []}
        a = run_cached(pol.m, ids[:, :len(pr)], 0, cache, pol.r).float()
        steps = [run_cached(pol.m, ids[:, p:p + 1], p, cache, pol.r).float() for p in range(len(pr), ids.shape[1])]
        inc = torch.cat([a] + steps, 1)
    diff = float((full - inc).abs().max())
    cands = pol.sample(goal, k=8, sample_seed=41, file="fixture", decl="fixture")
    print(json.dumps({"JANPOLICY": "ok", "weights": wts, "arm": pol.arm, "params": pol.params, "r_eval": pol.r,
                      "prompt_len": len(pr), "goal_len": len(goal), "cached_vs_full_max_abs_logit_diff": diff,
                      "n_candidates": len(cands), "device": dev}))
