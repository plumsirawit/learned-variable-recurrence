"""Pilot V: labels + hidden states + head training for ONE parent (spec V §3-§4).
Input: the parent's trace-search result files (rp_search --trace-all, seed 301, split part 'trace').
Calibration slice: 10% of the trace targets' files, chosen with random.Random(7) over sorted file names.
Output (private): OUT_DIR/head.pt, OUT_DIR/hidden_cache.pt; stdout + OUT_DIR/metrics.json: aggregates only
(label base rates, n states, calibration log-loss/Brier/ECE/AUC, gate V0 = AUC > 0.6, positives >= 200).
Usage: rp_train_head.py --bundle B --repo R --pe-dir PE --ckpt CKPT.pt --join J --out-dir D RESULTS.jsonl [...]"""
import argparse, glob, json, os, random, sys
ap = argparse.ArgumentParser()
for a in ("bundle", "repo", "pe_dir", "ckpt", "out_dir"):
    ap.add_argument("--" + a.replace("_", "-"), dest=a, required=True)
ap.add_argument("--join", default="\\n", help="goal join; the bundle uses a newline (search.py)")
ap.add_argument("--device", default="cuda")
ap.add_argument("results", nargs="+")
A = ap.parse_args()
here = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(A.bundle, "code/evaldev"), os.path.join(A.bundle, "code/anc12"), A.repo, A.pe_dir, here):
    sys.path.insert(0, p)
import torch  # noqa: E402
import rp_value  # noqa: E402
from pe_kvpolicy import CachedPolicy  # noqa: E402
rp_value.JOIN = A.join.encode().decode("unicode_escape")
os.makedirs(A.out_dir, exist_ok=True)

recs = [json.loads(l) for f in A.results for fn in sorted(glob.glob(f)) for l in open(fn)]
recs = [r for r in recs if "trace" in r]
files = sorted({r["rel"] for r in recs}); random.Random(7).shuffle(files)
cal_files = set(files[:max(1, round(0.1 * len(files)))])
pol = CachedPolicy(A.ckpt, device=A.device, cached=True)
texts, ys, cal = [], [], []
for r in recs:
    lab = rp_value.labels(r["trace"])
    for goals, y in zip(r["trace"]["states"], lab):
        texts.append(rp_value.JOIN.join(goals)); ys.append(y); cal.append(r["rel"] in cal_files)
chk = max(rp_value.hidden_check(pol, t) for t in texts[:16])        # forward identity vs decoder K (spec V §7)
if chk > 1e-3:
    sys.exit(f"ABORT: value forward differs from decoder K prefill by {chk:.2e} (> 1e-3)")
cache = os.path.join(A.out_dir, "hidden_cache.pt")
if os.path.exists(cache):
    X = torch.load(cache)
else:
    X = torch.stack([rp_value.pooled_hidden(pol, t).cpu() for t in texts]); torch.save(X, cache)
os.chmod(cache, 0o600)
y = torch.tensor(ys); c = torch.tensor(cal)
head, met = rp_value.train_head(X[~c], y[~c], X[c], y[c], seed=0)
torch.save(head.state_dict(), os.path.join(A.out_dir, "head.pt"))
met.update(searches=len(recs), searches_solved=sum(r.get("solved_at") is not None for r in recs),
           states=len(ys), positives=int(y.sum()), cal_files=len(cal_files), hidden_check_max_abs_logit=chk,
           gate_V0_auc_gt_0_6=bool(met["auc"] > 0.6), enough_positives=bool(int(y.sum()) >= 200))
json.dump(met, open(os.path.join(A.out_dir, "metrics.json"), "w"), indent=1)
print(json.dumps(met))
