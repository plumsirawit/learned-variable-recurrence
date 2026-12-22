#!/usr/bin/env python3
"""Round-trip check of the portable JSON fixtures against Science TacGen (reads only the JSON files)."""
import json, os, sys
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
REPO = Path(__file__).resolve().parent.parent
sv = sys.argv; sys.argv = [sv[0], json.dumps({"device": "cpu"})]; sys.path.insert(0, str(REPO / "scripts"))
import train_tacgen as TG  # noqa: E402
sys.argv = sv
import torch, torch.nn.functional as F  # noqa: E402
TG.GOAL_MAX = 1200
D = REPO / "reports/science_v2/programme_c/portable"
A = json.loads((D / "alphabet.json").read_text()); V = A["vocab"]; NV = A["n_embeddings"]; ok = True
for c in json.loads((D / "encode_cases.json").read_text())["cases"]:
    if c["kept"]:
        s, p = TG.encode(c["goal"], c["tactic_stripped"], V); ok &= (s == c["ids"] and p == c["prompt_len"])
for f in sorted(D.glob("fixture_*.json")):
    fx = json.loads(f.read_text()); m = TG.model_from_spec(fx["spec"], NV, V)
    m.load_state_dict({k: torch.tensor(v["values"], dtype=torch.float32).view(v["shape"]) for k, v in fx["parameters"].items()})
    ids, keep, tgt = torch.tensor(fx["ids"]), torch.tensor(fx["keep"]), torch.tensor(fx["tgt"])
    m.train()
    if fx["train"]["r"]: m.r_now = fx["train"]["r"]
    lg = m(ids, keep=keep).float(); loss = F.cross_entropy(lg.view(-1, NV), tgt.view(-1), ignore_index=-100); loss.backward()
    e = (lg.flatten() - torch.tensor(fx["train"]["logits"])).abs().max().item()
    eg = max((p.grad.flatten() - torch.tensor(fx["train"]["grads"][k])).abs().max().item() for k, p in m.named_parameters())
    m.eval(); ee = 0.0
    for r, v in fx["eval"].items():
        if r != "default": m.r_eval = int(r)
        with torch.no_grad():
            ee = max(ee, (m(ids, keep=keep).float().flatten() - torch.tensor(v["logits"])).abs().max().item())
    sm = True if "struct_mask" not in fx else m.struct_mask(ids).int().tolist() == fx["struct_mask"]
    good = e <= 1e-5 and eg <= 1e-5 and ee <= 1e-5 and abs(loss.item() - fx["train"]["loss"]) <= 1e-6 and sm
    ok &= good; print(f.name, f"train {e:.1e} grad {eg:.1e} eval {ee:.1e} mask {sm}", "PASS" if good else "FAIL")
print("encode cases", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
