#!/usr/bin/env python3
"""Post-hoc completion of the follow-up's preregistered norm measurement (the eval logged only memory norms because of a
string-replacement bug in dn_followup.py; disclosed in the report). Existing checkpoints, CPU, blind inference on the
n = 16 follow-up panel (first 200 paired items), 32 updates; logs mean candidate / logit / memory norms per update."""
import importlib.util, json, sys
from pathlib import Path
import numpy as np, torch
HERE = Path(__file__).resolve().parent; sys.argv_s = sys.argv; sys.argv = [sys.argv[0]]
sp = importlib.util.spec_from_file_location("fu", str(HERE / "dn_followup.py")); fu = importlib.util.module_from_spec(sp); sp.loader.exec_module(fu)
sys.argv = sys.argv_s; torch.set_num_threads(8)
its = [it for it in fu.panels_fu()["16"] if it["type"] != "natural"][:200]
A, Bt, _ = fu.dn.batch_tensors([(it["a"], it["b"], it["y"]) for it in its], torch.device("cpu"))
out = {}
for a in fu.ARMS:
    for s in (17,):
        run = fu.ROOT / f"fu_{a}_s{s}"; spec = json.loads((run / "result.json").read_text())["spec"]
        m = fu.make_model(spec, torch.device("cpu")); m.load_state_dict(torch.load(run / "weights.pt", map_location="cpu")); m.eval()
        g = torch.Generator().manual_seed(16); rec = []
        with torch.no_grad():
            c = m.encode(A, Bt); z = torch.zeros(*A.shape, 10); h = torch.zeros(*A.shape, m.d)
            for k in range(32):
                lg, h = m.step(c, z, h, torch.randn(*A.shape, 10, generator=g)); z = m.cand(lg)
                rec.append([float(z.norm(dim=-1).mean()), float(lg.norm(dim=-1).mean()), float(h.norm(dim=-1).mean())])
        out[f"{a}_s{s}"] = rec
        print(a, "cand/logit/mem norms at u=1,4,8,16,32:", [[round(x, 1) for x in rec[i - 1]] for i in (1, 4, 8, 16, 32)], flush=True)
Path("reports/science_v2/interface_followup_norms.json").write_text(json.dumps(out, indent=1) + "\n")
