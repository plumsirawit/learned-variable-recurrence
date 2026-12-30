"""KV-cached EvalPolicy.sample (director note 2026-12-29_kv_cache_decoder.md; Prover-Euler).

CachedPolicy subclasses the bundle's EvalPolicy (unchanged; loaded byte-for-byte) and overrides only sample() when
cached=True; cached=False calls the bundle's own sample(). Everything but the forward computation is the bundle's
loop, line for line: the same seeding call, k, temperature, row 0 greedy, the same torch.multinomial call on a
(k, V) fp32 tensor per step (so the RNG stream is consumed identically), EOS handling, the 192-token cap, PAD/SEP/UNK
rejection and dedup. The only change: instead of re-running the model on the whole sequence every step, the prompt
is run once (batch 1, fp32, the model's own masks: causal; G4's structural goal mask) and each new token is run at
its absolute position against cached keys/values, one cache per block application (R-LN at r = 3: blocks 1, 2 get a
cache per iteration). Prompt rows are identical across the k samples, so the prompt cache is computed once and
repeated k times.
Why the G4 prompt cache is exact: structure() makes every non-goal query (SEP and tactic tokens) plain causal, and the
goal rows depend only on goal tokens, so the prompt's keys/values do not change as tokens are appended.
"""
import torch
import torch.nn.functional as F
from eval_policy import EvalPolicy, GOAL, PAD, SEP, EOS, UNK, TACW
from track_d2.programme_c.model import structure


def program(m, arm, r=3):
    """Block order of the model's eval forward. r = the R-LN test-time loop count (model.py evaluates at r = 3;
    probe 1 Part B, probe1_rsweep_spec.md section 3, overrides only this count; D / G ignore it)."""
    if arm.startswith(("D", "G")):
        assert r == 3, "r override applies to R-LN only"
        return [("b", i) for i in range(len(m.blocks))]
    if arm.startswith("R"):
        assert r >= 1
        return [("b", 0)] + [("b", 1), ("b", 2), ("ln", None)] * r + [("b", 3)]   # eval depth r (default 3)
    raise ValueError(arm)


def _rope(m, x, p0):                 # x (B,h,T,hd) at absolute positions p0 .. p0+T-1 (the model's cos/sin tables)
    T = x.shape[-2]
    c, s = m.cos[p0:p0 + T], m.sin[p0:p0 + T]
    x1, x2 = x[..., ::2], x[..., 1::2]
    return torch.stack((x1 * c - x2 * s, x1 * s + x2 * c), -1).flatten(-2)


def _run(m, prog, x, p0, cache, mask):
    """One forward over new positions p0.. with the cache; mask: None (causal prefill / 1-token decode) or a bool
    attention mask for the prefill (G4)."""
    ci = 0
    for kind, i in prog:
        if kind == "ln":
            x = m.loop_ln(x); continue
        b = m.blocks[i]; B, T, D = x.shape
        q, k, v = b.qkv(b.ln1(x)).view(B, T, 3, b.h, D // b.h).permute(2, 0, 3, 1, 4)
        q, k = _rope(m, q, p0), _rope(m, k, p0)
        if len(cache["kv"]) <= ci:
            Kb = torch.empty(B, b.h, cache["cap"], D // b.h, device=x.device, dtype=k.dtype)
            cache["kv"].append([Kb, torch.empty_like(Kb)])
        Kb, Vb = cache["kv"][ci]
        Kb[:, :, p0:p0 + T] = k; Vb[:, :, p0:p0 + T] = v
        kk, vv = Kb[:, :, :p0 + T], Vb[:, :, :p0 + T]
        if T == 1:
            y = F.scaled_dot_product_attention(q, kk, vv)
        elif mask is None:
            y = F.scaled_dot_product_attention(q, kk, vv, is_causal=True)
        else:
            y = F.scaled_dot_product_attention(q, kk, vv, attn_mask=mask)
        x = x + b.o(y.transpose(1, 2).reshape(B, T, D))
        x = x + b.f2(F.gelu(b.f1(b.ln2(x))))
        ci += 1
    return m.head(m.ln(x))


class CachedPolicy(EvalPolicy):
    def __init__(self, ckpt_path, device="cpu", cached=True, r_test=3):
        super().__init__(ckpt_path, device=device)
        self.cached = cached
        self.r_test = r_test
        assert cached or r_test == 3, "r override needs the cached decoder"
        self.prog = program(self.m, self.arm, r_test)

    @torch.no_grad()
    def prefill(self, prompt, k):
        m = self.m; P = len(prompt)
        ids = torch.tensor([prompt], device=self.dev)
        mask = None
        if self.arm.startswith("G"):
            allowed = torch.ones(P, P, dtype=torch.bool, device=self.dev).tril()[None] & structure(ids, self.vocab)
            mask = (allowed | torch.eye(P, dtype=torch.bool, device=self.dev)[None])[:, None]
        cache = {"cap": P + TACW + 1, "kv": []}
        logits = _run(m, self.prog, m.emb(ids), 0, cache, mask)[:, -1].float()
        for kv in cache["kv"]:                                   # the k sample rows share the prompt
            kv[0] = kv[0].repeat(k, 1, 1, 1); kv[1] = kv[1].repeat(k, 1, 1, 1)
        return logits.repeat(k, 1), cache

    @torch.no_grad()
    def step(self, nxt, pos, cache):
        return _run(self.m, self.prog, self.m.emb(nxt[:, None]), pos, cache, None)[:, -1].float()

    def sample(self, goal, k=8, temp=1.0, sample_seed=None, file="", decl="", maxt=TACW):
        if not self.cached:
            return super().sample(goal, k=k, temp=temp, sample_seed=sample_seed, file=file, decl=decl, maxt=maxt)
        import zlib
        if sample_seed is not None:
            sd = zlib.crc32(f"{sample_seed}|{file}|{decl}".encode())
            torch.manual_seed(sd)
            if self.dev.type == "cuda":
                torch.cuda.manual_seed_all(sd)
        g = goal[-GOAL:] if len(goal) > GOAL else goal
        prompt = self._ids(g) + [SEP]
        with torch.no_grad():
            logits, cache = self.prefill(prompt, k)
            pos = len(prompt)
            lp = torch.zeros(k, device=self.dev)
            done = torch.zeros(k, dtype=torch.bool, device=self.dev)
            outs = []
            for it in range(maxt):
                logp = torch.log_softmax(logits, -1)
                nxt = torch.multinomial(torch.softmax(logits / temp, -1), 1)[:, 0]
                nxt[0] = logp[0].argmax()
                nxt = torch.where(done, torch.full_like(nxt, EOS), nxt)
                lp += torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0])
                outs.append(nxt)
                done |= nxt == EOS
                if bool(done.all()):
                    break
                if it + 1 < maxt:                                # the bundle loop computes logits only if it continues
                    logits = self.step(nxt, pos, cache); pos += 1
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
