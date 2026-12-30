#!/usr/bin/env python3
"""CPU checks for f4_v64.py: (1) extended model's policy logits == parent's at init (exact); (2) value/control
training steps run and change the weights; (3) gate path computes. Uses tiny synthetic labels in a temp LAB.
  CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=8 F4_LAB=<tmp> F4_RUNS=<tmp> python scripts/f4_tests.py"""
import gzip, json, os, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import f4_v64 as V
torch = V.torch; dev = torch.device("cpu")
PAR = "/tmp/lvr-spongn/learnpilots/runs/lp1_atom4p_s1"
LAB = Path(os.environ["F4_LAB"])
psp = V.load_parent_spec(PAR); vocab = json.loads((Path(PAR) / "vocab.json").read_text())
m = V.build(psp, vocab, dev); V.load_parent_into(m, PAR, dev); m.eval(); m.r_eval = 3
p = V.TG.model_from_spec(psp, len(vocab) + 4, vocab); p.load_state_dict(torch.load(Path(PAR) / "weights.pt", map_location=dev)); p.eval(); p.r_eval = 3
s, _ = V.TG.encode("x : ℕ\n⊢ x + 0 = x", "simp", vocab); ids = torch.tensor([s])
with torch.no_grad():
    a, b = m(ids), p(ids)
assert torch.equal(a, b), "policy logits differ at init"
print("parity ok", tuple(a.shape))
rows = [{"goal": f"x : ℕ\n⊢ x + {i} = {i} + x", "v": (0.9 if i % 2 else 0.0), "pos": i % 2, "key": ["F", i]} for i in range(40)]
for sp_ in ("train", "val", "cal", "ood"):
    with gzip.open(LAB / f"labels_{sp_}.jsonl.gz", "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
for name, vf in (("t_v64", 0.25), ("t_c", 0.0)):
    V.train({"name": name, "parent": PAR, "seed": 1, "steps": 2, "bs": 8, "value_frac": vf, "lr": 1e-4, "warmup": 1,
             "eval_every": 2, "device": "cpu", "mb": 4})
    sd = torch.load(V.RUNS / name / "weights.pt")
    ch = any(not torch.equal(sd[k], m.state_dict()[k]) for k in sd if k != "vhead.weight" and k != "emb.weight")
    torch.manual_seed(1); m0 = V.build(psp, vocab, dev)          # train() seeds torch before build: same vhead init
    vh = not torch.equal(sd["vhead.weight"], m0.state_dict()["vhead.weight"])
    print(name, "policy params changed", ch, "vhead changed", vh)
    assert ch and (vh == (vf > 0)), name
mm, _ = V.load_run(V.RUNS / "t_v64", dev)
print("values", [round(x, 4) for x in V.values(mm, [r["goal"] for r in rows[:4]], vocab, dev)])
V.gate([str(V.RUNS / "t_v64")], dev=dev, nboot=50)
print("ALL OK")
