"""KV-cached decoder validation steps (a) and (b) (director note 2026-12-29_kv_cache_decoder.md). Aggregates only.
(a) logits: on each state, the bundle loop's per-step logits (self.m(ids)[:, -1] over the whole sequence) along its own
    sampled trajectory vs the cached decoder fed the same tokens; max |diff| of logits and of log-softmax.
(b) tokens: EvalPolicy.sample (bundle) vs CachedPolicy.sample, same states x seeds; share of calls whose returned
    candidate lists differ, share of candidate texts not in both, max |logprob diff| on shared candidates; sample time.
States: training-split goals (D3-train set), never benchmark items.
Usage: pe_kv_validate.py BUNDLE REPO STATES.jsonl N_A N_B SEEDS OUT.json LABEL=CKPT [...]"""
import json, os, sys, time, zlib
bundle, repo, states_p, n_a, n_b, seeds, out_p = sys.argv[1:8]
cks = [a.split("=", 1) for a in sys.argv[8:]]
sys.path.insert(0, os.path.join(bundle, "code/anc12")); sys.path.insert(0, repo)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import torch
from eval_policy import EvalPolicy, GOAL, SEP, EOS, TACW
from pe_kvpolicy import CachedPolicy
recs = [json.loads(l) for l in open(states_p, encoding="utf-8")]
n_a, n_b = int(n_a), int(n_b); seeds = [int(s) for s in seeds.split(":")]
dev = "cuda" if torch.cuda.is_available() else "cpu"
OUT = {"device": torch.cuda.get_device_name(0) if dev == "cuda" else "cpu", "torch": torch.__version__}


def sync():
    if torch.cuda.is_available():
        torch.cuda.synchronize()


def goal_of(r):
    return "\n".join(r["g"])


@torch.no_grad()
def check_a(pol, recs_a, k=8):
    md = mdl = 0.0; steps = 0
    for qi, r in enumerate(recs_a):
        g = goal_of(r); g = g[-GOAL:] if len(g) > GOAL else g
        prompt = pol._ids(g) + [SEP]
        torch.manual_seed(zlib.crc32(f"kvA|{qi}".encode())); torch.cuda.manual_seed_all(zlib.crc32(f"kvA|{qi}".encode()))
        ids = torch.tensor([prompt] * k, device=pol.dev); done = torch.zeros(k, dtype=torch.bool, device=pol.dev)
        ref, toks = [], []
        for _ in range(TACW):                                   # the bundle loop, logits recorded
            logits = pol.m(ids)[:, -1].float(); ref.append(logits)
            nxt = torch.multinomial(torch.softmax(logits, -1), 1)[:, 0]
            nxt[0] = torch.log_softmax(logits, -1)[0].argmax()
            nxt = torch.where(done, torch.full_like(nxt, EOS), nxt); toks.append(nxt); done |= nxt == EOS
            ids = torch.cat([ids, nxt[:, None]], 1)
            if bool(done.all()):
                break
        logits, cache = pol.prefill(prompt, k); pos = len(prompt)
        for j, lr in enumerate(ref):
            if j:
                logits = pol.step(toks[j - 1], pos, cache); pos += 1
            md = max(md, float((logits - lr).abs().max()))
            mdl = max(mdl, float((torch.log_softmax(logits, -1) - torch.log_softmax(lr, -1)).abs().max())); steps += 1
    return {"states": len(recs_a), "steps": steps, "max_abs_logit_diff": md, "max_abs_logsoftmax_diff": mdl}


def check_b(old, new, recs_b):
    calls = diff_calls = cand_all = cand_only_one = 0; mlp = 0.0; t_old = t_new = 0.0
    for qi, r in enumerate(recs_b):
        g = goal_of(r)
        for s in seeds:
            t0 = time.perf_counter(); a = old.sample(g, k=8, temp=1.0, sample_seed=s, file="kvB", decl=str(qi))
            sync(); t1 = time.perf_counter()
            b = new.sample(g, k=8, temp=1.0, sample_seed=s, file="kvB", decl=str(qi))
            sync(); t2 = time.perf_counter()
            t_old += t1 - t0; t_new += t2 - t1; calls += 1
            diff_calls += [t for t, _ in a] != [t for t, _ in b]
            da, db = dict(a), dict(b); u = set(da) | set(db); cand_all += len(u); cand_only_one += len(set(da) ^ set(db))
            for t in set(da) & set(db):
                mlp = max(mlp, abs(da[t] - db[t]))
    return {"calls": calls, "calls_differing": diff_calls, "share_calls_differing": diff_calls / calls if calls else None,
            "candidates": cand_all, "candidates_not_in_both": cand_only_one, "max_abs_logprob_diff": mlp,
            "sample_s_old": round(t_old, 2), "sample_s_cached": round(t_new, 2), "speedup": round(t_old / t_new, 2) if t_new else None}


for label, ck in cks:
    old = EvalPolicy(ck, device=dev)
    new = CachedPolicy(ck, device=dev, cached=True)
    res = {"arm": new.arm, "a": check_a(new, recs[:n_a]), "b": check_b(old, new, recs[n_a:n_a + n_b])}
    OUT[label] = res
    print(json.dumps({label: res}), flush=True)
    del old, new; torch.cuda.empty_cache()
json.dump(OUT, open(out_p, "w"), indent=1); os.chmod(out_p, 0o600)
