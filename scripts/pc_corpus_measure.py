#!/usr/bin/env python3
"""Programme C: measurements of the historical Science goal-tactic training corpus as the C0 trainer saw it
(train_tacgen.load("train", "auto") with goal_max 1200, TAC_MAX 192, historical vocabulary), plus the C0 exposure
under its i.i.d. with-replacement sampler (30,000 steps x 64, random.choice on the default RNG, seed set by
train_tacgen's set_seed). Writes reports/science_v2/programme_c/corpus_measurements.json. Aggregates only."""
import gzip, json, os, random, statistics, sys
from collections import Counter
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
REPO = Path(__file__).resolve().parent.parent
sv = sys.argv; sys.argv = [sv[0], json.dumps({"device": "cpu"})]; sys.path.insert(0, str(REPO / "scripts"))
import train_tacgen as TG  # noqa: E402
sys.argv = sv
TG.GOAL_MAX = 1200
vocab = json.loads(Path("/tmp/lvr-spongn/runs_m4/vocab.json").read_text())
raw = sum(1 for _ in gzip.open(TG.DS / "train.jsonl.gz", "rt"))
tr = TG.load("train", "auto")
files, decls = Counter(), set()
for l in gzip.open(TG.DS / "train.jsonl.gz", "rt"):
    r = json.loads(l)
    if r["tactic"].strip() and len(r["tactic"]) <= TG.TAC_MAX and r["goal"].strip():
        files[r["file"]] += 1; decls.add((r["file"], r.get("decl_line"), r["decl"]))
def q(xs, ps=(50, 90, 95, 99, 99.9)):
    s = sorted(xs); n = len(s)
    return {"mean": sum(s) / n, **{f"p{p}": s[min(n - 1, int(p / 100 * n))] for p in ps}, "max": s[-1]}
gl = [len(g) for g, _ in tr]; tl = [len(t) for _, t in tr]
seq = [min(a, 1200) + 1 + b + 1 for a, b in zip(gl, tl)]
unk = sum(ch not in vocab for g, t in tr for ch in g[-1200:] + t); tot_chars = sum(min(a, 1200) + b for a, b in zip(gl, tl))
pairs = Counter(tr)
out = {
    "source": "/tmp/lvr-spongn/mathlib_ds/train.jsonl.gz (scripts/trace_mathlib.py -> scripts/mathlib_dataset.py), C0 loader",
    "raw_train_records": raw, "usable_pairs": len(tr), "dropped_empty_or_tac_gt192": raw - len(tr),
    "unique_pairs": len(pairs), "duplicate_pair_records": len(tr) - len(pairs), "max_pair_multiplicity": max(pairs.values()),
    "unique_goals": len({g for g, _ in tr}), "unique_tactics": len({t for _, t in tr}),
    "files": len(files), "declarations": len(decls),
    "utf8_bytes_goal_full": sum(len(g.encode()) for g, _ in tr), "utf8_bytes_tactic": sum(len(t.encode()) for _, t in tr),
    "goal_chars_full": q(gl), "goal_truncated_frac_at_1200": sum(a > 1200 for a in gl) / len(gl),
    "tactic_chars": q(tl), "sequence_positions": q(seq),
    "nonpad_positions_per_pass": sum(seq), "supervised_tactic_chars_incl_eos_per_pass": sum(tl) + len(tl),
    "unk_rate_chars": unk / tot_chars, "vocab_symbols": len(vocab),
}
# C0 exposure: 30k steps x 64 with replacement; padded positions = batch max length x 64
random.seed(1); S, B = 30000, 64
cnt = Counter(); pad = nonpad = sup = 0
for st in range(S):
    idx = [random.randrange(len(tr)) for _ in range(B)]
    L = [seq[i] for i in idx]; pad += max(L) * B; nonpad += sum(L); sup += sum(tl[i] + 1 for i in idx)
    cnt.update(idx)
n = len(tr); seen = len(cnt)
out["c0_exposure"] = {"steps": S, "bs": B, "example_draws": S * B, "passes_equiv": S * B / n,
    "distinct_examples_seen": seen, "frac_never_seen": 1 - seen / n,
    "draws_per_example_dist": dict(sorted(Counter(cnt.values()).items())), "padded_positions": pad, "nonpad_positions": nonpad,
    "pad_efficiency": nonpad / pad, "supervised_chars_incl_eos": sup,
    "note": "simulated with an RNG stream of the same law, not the exact C0 stream (random.choice consumes differently)"}
for k in (1, 2, 4):
    out[f"shuffled_pass_{k}"] = {"example_draws": k * n, "steps_bs64": k * n / 64, "supervised_chars_incl_eos": k * (sum(tl) + n)}
p = REPO / "reports/science_v2/programme_c/corpus_measurements.json"; p.write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: v for k, v in out.items() if k != "c0_exposure"}, indent=1)); print(json.dumps(out["c0_exposure"])[:900])
