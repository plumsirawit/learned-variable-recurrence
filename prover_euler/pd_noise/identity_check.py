"""sigma = 0 identity check (director note): compare two weights.pt files bit for bit, and check that a sigma > 0
model leaves eval forward unchanged. Usage: identity_check.py RUN_A RUN_B [RUN_C ...] -> pairwise max |diff| vs A.
       identity_check.py --eval RUN SIGMA   (eval logits with the noise hook registered == without, on 4 dev rows)"""
import json, os, sys
from pathlib import Path
import torch
if sys.argv[1] != "--eval":
    A = torch.load(Path(sys.argv[1]) / "weights.pt", map_location="cpu")
    for o in sys.argv[2:]:
        B = torch.load(Path(o) / "weights.pt", map_location="cpu")
        same = A.keys() == B.keys() and all(torch.equal(A[k], B[k]) for k in A)
        md = max(float((A[k].float() - B[k].float()).abs().max()) for k in A)
        print(json.dumps({"a": Path(sys.argv[1]).name, "b": Path(o).name, "bit_identical": same, "max_abs_diff": md}))
else:
    run, sig = Path(sys.argv[2]), float(sys.argv[3])
    sys.argv = [sys.argv[0], "x"]; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
    import train_tacgen as TG
    TG.DS = Path(os.environ["PD_DS"]); TG.ROOT = Path(os.environ["PD_RUNS"])
    import pd_tacgen  # noqa
    sp = json.loads((run / "result.json").read_text())["spec"]; vocab = json.loads((run / "vocab.json").read_text())
    TG.GOAL_MAX = sp.get("goal_max", TG.GOAL_MAX); V = len(vocab) + 4; dev = torch.device("cuda")
    m0 = TG.model_from_spec(sp, V, vocab).to(dev); m0.load_state_dict(torch.load(run / "weights.pt")); m0.eval()
    ns = {}
    src = open(HERE / "pd_noise.py").read(); s0 = src.index("def noise_hook"); s1 = src.index("base = TG.model_from_spec")
    exec(src[s0:s1], {"TG": TG}, ns)
    m1 = TG.model_from_spec(sp, V, vocab).to(dev); m1.load_state_dict(torch.load(run / "weights.pt"))
    m1.loop_ln.register_forward_hook(ns["noise_hook"](sig)); m1.eval()
    dv = TG.load("dev", sp["track"])[:4]; ids, tgt = TG.batchify([TG.encode(g, t, vocab) for g, t in dv], dev)
    with torch.no_grad():
        a = m0(ids); b = m1(ids)
    m1.train(); m1.r_now = m1.r_eval
    with torch.no_grad():
        c = m1(ids)
    print(json.dumps({"eval_bit_identical_with_hook": bool(torch.equal(a, b)), "train_mode_differs": bool(not torch.equal(a, c))}))
