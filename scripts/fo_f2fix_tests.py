#!/usr/bin/env python3
"""CPU checks for the rev-4 F2 fix (Dante 31 Dec; Zahedi check-in 897: RoPE length 1,406 > table 1,394).
  CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 python scripts/fo_f2fix_tests.py
1. Reproduce: a real train row (goal >= GOAL_MAX, tactic <= TAC_MAX) whose augmented tactic exceeds TAC_MAX gives
   an encoded length > GOAL_MAX + TAC_MAX + 2 = 1,394 on the old path; on the fixed path it falls back to the
   unaugmented pair, and the length is <= 1,394.
2. Semantics: over 20,000 rows (p = 0.5, rename + shuffle) the fixed path equals the old path on every row it does
   not revert, and the rng stream is identical after every call (no extra draws).
3. Non-augmented batches are unchanged: fo_train with default keys stays bit-identical to pd_tacgen (re-run
   fo_tests.py check 1 for R-LN-inj and D4), and the fixed augment path never runs when `augment` is absent.
Aggregates only; no per-row text is printed."""
import copy
import random
import subprocess
import sys
from pathlib import Path

S = Path(__file__).resolve().parent
sys.path.insert(0, str(S))
import train_tacgen as TG  # noqa: E402
import fo_augment  # noqa: E402

TG.GOAL_MAX = 1200
LIM = TG.GOAL_MAX + TG.TAC_MAX + 2
assert LIM == 1394, LIM
tr = TG.load("train", "auto")
vocab = {ch: i for i, ch in enumerate(sorted({c for g, t in tr[:50000] for c in g + t}))}

# 1. reproduce the over-length case on a real row
found = None
long_goal = [(g, t) for g, t in tr if len(g) >= TG.GOAL_MAX and len(t) >= 150]
for g, t in long_goal:
    for seed in range(40):
        g2, t2 = fo_augment.augment(g, t, random.Random(seed), p=1.0)
        if len(t2) > TG.TAC_MAX:
            found = (g, t, seed); break
    if found:
        break
assert found, "no over-length augmented row found"
g, t, seed = found
old_len = len(TG.encode(*fo_augment.augment(g, t, random.Random(seed), p=1.0), vocab)[0])
gf, tf, fb = fo_augment.augment_windowed(g, t, random.Random(seed), TG.TAC_MAX, p=1.0)
new_len = len(TG.encode(gf, tf, vocab)[0])
assert old_len > LIM, old_len
assert fb and (gf, tf) == (g, t) and new_len <= LIM, (fb, new_len)
print(f"1 reproduce: old encoded length {old_len} > {LIM} (overflow); fixed: fell_back={fb}, length {new_len} <= {LIM}"
      f"; pair == unaugmented: True  PASS")

# 2. identical to the old path except reverted rows; rng stream unchanged
rng_old, rng_new = random.Random(2001), random.Random(2001)
n = changed = reverted = 0
for g, t in random.Random(5).sample(tr, 20000):
    o = fo_augment.augment(g, t, rng_old, p=0.5)
    gn, tn, fb = fo_augment.augment_windowed(g, t, rng_new, TG.TAC_MAX, p=0.5)
    assert rng_old.getstate() == rng_new.getstate(), "rng stream diverged"
    n += 1; changed += o != (g, t)
    if fb:
        reverted += 1
        assert len(o[1]) > TG.TAC_MAX and (gn, tn) == (g, t)
    else:
        assert (gn, tn) == o
print(f"2 semantics: {n} rows, {changed} augmented, {reverted} reverted ({100 * reverted / max(changed, 1):.3f}% of "
      f"augmented); all other rows identical to the old path; rng stream identical  PASS")

# 3. non-augmented training unchanged: rerun fo_tests.py (bit-identity vs pd_tacgen for R-LN-inj and D4, etc.)
r = subprocess.run([sys.executable, str(S / "fo_tests.py")], capture_output=True, text=True)
tail = [l for l in r.stdout.splitlines() if l.strip()][-8:]
print("3 fo_tests.py:", r.returncode, *tail, sep="\n  ")
assert r.returncode == 0, r.stderr[-2000:]
src = (S / "fo_train.py").read_text()
assert "if aug:" in src and "augment_windowed" in src.split("if aug:", 1)[1].split("exs = ", 1)[0]
print("3 the fixed path is only reachable under `if aug:`  PASS")
print("ALL PASS")
