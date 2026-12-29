"""Pilot N, DIV: DivPolicy = pe_kvpolicy.CachedPolicy (decoder K, bc1824e9) with only the first sampling step changed
to rp_gumbel.first_tokens (cap copies per token, row 0 greedy). Every later step, the seeding call, EOS handling, the
192 cap, PAD/SEP/UNK rejection, dedup and the returned [(tactic, logprob)] ordering are K's, line for line
(pe_kvpolicy.CachedPolicy.sample). The candidate score stays the model's log-probability of the whole tactic.
Requires on sys.path: the bundle's code/evaldev (eval_policy) and the prover_euler dir holding pe_kvpolicy.py."""
import zlib
import torch
from eval_policy import GOAL, PAD, SEP, EOS, UNK, TACW
from pe_kvpolicy import CachedPolicy
from rp_gumbel import first_tokens


class DivPolicy(CachedPolicy):
    def __init__(self, ckpt_path, device="cpu", cap=2):
        super().__init__(ckpt_path, device=device, cached=True)
        self.cap = cap
        self.stats = {"calls": 0, "distinct_first": 0, "distinct_first_char": 0, "distinct_cands": 0}

    def sample(self, goal, k=8, temp=1.0, sample_seed=None, file="", decl="", maxt=TACW):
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
                if it == 0:                                          # the only change: diverse first token
                    nxt = first_tokens(logits[0], k, self.cap, temp)
                else:
                    nxt = torch.multinomial(torch.softmax(logits / temp, -1), 1)[:, 0]
                    nxt[0] = logp[0].argmax()
                nxt = torch.where(done, torch.full_like(nxt, EOS), nxt)
                lp += torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0])
                outs.append(nxt)
                done |= nxt == EOS
                if bool(done.all()):
                    break
                if it + 1 < maxt:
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
            self.stats["calls"] += 1
            self.stats["distinct_first"] += len(set(outs[0].tolist()))
            self.stats["distinct_first_char"] += len({t[:1] for t in res})
            self.stats["distinct_cands"] += len(res)
            return sorted(res.items(), key=lambda x: -x[1])


class CountingPolicy(CachedPolicy):
    """BASE / CYC arms: decoder K unchanged; counts distinct first tokens and candidates for the secondary table.
    The first-token count is read from the returned candidates (first character), so sampling is untouched."""
    def __init__(self, ckpt_path, device="cpu"):
        super().__init__(ckpt_path, device=device, cached=True)
        self.stats = {"calls": 0, "distinct_first_char": 0, "distinct_cands": 0}

    def sample(self, goal, **kw):
        res = super().sample(goal, **kw)
        self.stats["calls"] += 1
        self.stats["distinct_first_char"] += len({t[:1] for t, _ in res})
        self.stats["distinct_cands"] += len(res)
        return res
