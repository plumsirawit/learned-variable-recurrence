"""Probe 1 Part B loss diagnostic (probe1_rsweep_spec.md section 3): C1b-report teacher-forced NLL per tactic token
(the D2 metric and windows of pe_diag/d23_score.py) at test-time depth r, computed through the cached program of
pe_kvpolicy (the r-override path; full-sequence causal pass, fp32, eval mode). r = 3 must equal the D2 scorer's
value. Aggregates on stdout. Usage: pe_p1_nll.py BUNDLE REPO REPORT.jsonl LABEL=CKPT [...]"""
import json, os, sys
bundle, repo, rep = sys.argv[1:4]; cks = [a.split("=", 1) for a in sys.argv[4:]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(bundle, "code/anc12")); sys.path.insert(0, repo)
import torch, torch.nn.functional as F
from pe_kvpolicy import CachedPolicy, program, _run
PAD, SEP, EOS, GOAL, TACW = 0, 1, 2, 1200, 192
BS = int(os.environ.get("P1_BS", "32"))   # batch only (results unchanged); 42M at r = 12 needs 8 on an 11 GB card
recs = [json.loads(l) for l in open(rep, encoding="utf-8")]
def windows(pol, goals, tac):
    g = "\n".join(goals); g = g[-GOAL:] if len(g) > GOAL else g
    gi = pol._ids(g); ti = pol._ids(tac.strip()); n = max(1, (len(ti) + TACW - 1) // TACW); out = []
    for k in range(n):
        ch = ti[k * TACW:(k + 1) * TACW]
        out.append((gi + [SEP] + ch + ([EOS] if k == n - 1 else []), len(gi) + 1))
    return out
for label, ck in cks:
    pol = CachedPolicy(ck, device="cuda", cached=True); m = pol.m
    W = sorted((w for r in recs for w in windows(pol, r["g"], r["t"])), key=lambda w: len(w[0]))
    row = {"label": label}
    for r in (1, 2, 3, 4, 6, 8, 12):
        prog = program(m, pol.arm, r); s = 0.0; n = 0
        with torch.no_grad():
            for b0 in range(0, len(W), BS):
                mb = W[b0:b0 + BS]; T = max(len(q) for q, _ in mb)
                ids = torch.full((len(mb), T), PAD, dtype=torch.long)
                tgt = torch.full((len(mb), T), -100, dtype=torch.long)
                for i, (q, p) in enumerate(mb):
                    ids[i, :len(q)] = torch.tensor(q); tgt[i, p - 1:len(q) - 1] = torch.tensor(q[p:])
                lg = _run(m, prog, m.emb(ids.cuda()), 0, {"cap": T, "kv": []}, None).float()
                s += float(F.cross_entropy(lg.flatten(0, 1), tgt.cuda().flatten(), reduction="sum", ignore_index=-100))
                n += int((tgt >= 0).sum())
        row[f"r{r}"] = round(s / n, 6)
    row["argmin_r"] = min((1, 2, 3, 4, 6, 8, 12), key=lambda r: row[f"r{r}"])
    print(json.dumps(row), flush=True)
