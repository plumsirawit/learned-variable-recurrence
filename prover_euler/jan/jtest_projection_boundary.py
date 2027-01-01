"""Boundary test of the tp1 projection at the window edge (Georgie, 3fb61070). Synthetic goals only; Slurm CPU.
For target lengths 1198..1201, with and without excess context (and with a trailing second goal), the projected prompt
must be <= W = 1,200 characters and end with the intact target (or be dropped when len(T) > W). Each kept prompt plus a
192-character tactic is then run through TacGen (dense and R-LN-inj, tiny width) so the rope window of 1,200 + 192 + 2
= 1,394 positions is exercised exactly as in training and search.
  python jtest_projection_boundary.py
"""
import os
import sys

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pd_fp16"))
if os.environ.get("JDATA_DIR"):                 # negative control: run against another jdata.py (e.g. the pre-fix one)
    sys.path.insert(0, os.environ["JDATA_DIR"])
import jdata as J  # noqa: E402

sys.argv = [sys.argv[0]]
import train_tacgen as TG  # noqa: E402
import pd_tacgen  # noqa: E402,F401

W = J.W_DEFAULT
TG.GOAL_MAX, TG.TAC_MAX = W, J.TAC_MAX
ctx = "case h\n" + "".join(f"h{i} : a{i} = b{i} + {'x' * 40}\n" for i in range(60))      # ~3,300 chars of context
vocab = {ch: i + 4 for i, ch in enumerate(sorted(set(ctx + "⊢ y=z+\n ⋯ab:c" + "exact foo")))}
tac = ("exact foo " * 20)[:J.TAC_MAX]
assert len(tac) == 192
torch.manual_seed(0)
models = {
    "dense": TG.model_from_spec({"d": 32, "h": 2, "ffn": 64, "L": 2}, len(vocab) + 4, vocab).eval(),
    "rln_inj": TG.model_from_spec({"d": 32, "h": 2, "ffn": 64, "L": 3, "pd": "inj",
                                   "loop": {"pre": 1, "core": 1, "coda": 1, "r": 3, "ln": True}},
                                  len(vocab) + 4, vocab).eval(),
}
fails = 0; n = 0
for L in (1198, 1199, 1200, 1201):
    for multiline in (False, True):
        T = ("⊢ " + "y" * (L - 2)) if not multiline else ("⊢ " + "y" * (L - 10) + "\n    z+z")
        assert len(T) == L
        for name, s in (("no_ctx", T), ("short_ctx", "a : b\n" + T), ("excess_ctx", ctx + T),
                        ("excess_ctx+goal2", ctx + T + "\nx : Nat\n⊢ x = x")):
            g, st = J.project_text(s, W); n += 1
            if L > W:
                ok = st == "drop"
            else:
                ok = st in ("fit", "proj") and len(g) <= W and g.endswith(T)
                if ok:
                    arr, p = J.encode(g, tac, vocab)
                    ids = torch.from_numpy(arr.astype("int64"))[None]
                    for mn, m in models.items():
                        try:
                            with torch.no_grad():
                                out = m(ids)
                            ok &= out.shape[1] == ids.shape[1] and bool(torch.isfinite(out).all())
                        except Exception as e:      # rope overflow would raise a shape error here
                            print("MODEL_FAIL", L, multiline, name, mn, len(g), ids.shape[1], repr(e)[:120]); ok = False
            marker = g is not None and J.MARK in g
            print(f"len(T)={L} multiline={multiline} {name:18s} status={st:4s} len={len(g) if g else None} "
                  f"seq={len(g) + 1 + len(tac) + 1 if g else None} marker={marker} ok={ok}")
            fails += not ok
# the failure mode the fix prevents: a 1,201-char prompt + 192-char tactic = 1,395 positions must not fit the rope window
arr, _ = J.encode("⊢ " + "y" * (W - 1), tac, vocab)
for mn, m in models.items():
    try:
        with torch.no_grad():
            m(torch.from_numpy(arr.astype("int64"))[None])
        print("ROPE_OVERFLOW_NOT_RAISED", mn, len(arr)); fails += 1
    except Exception as e:
        print("ROPE_OVERFLOW_CONFIRMED", mn, "seq", len(arr), type(e).__name__)
print(f"BOUNDARY_TEST cases={n} failures={fails}")
sys.exit(1 if fails else 0)
