#!/usr/bin/env python3
"""Programme C parity test: rebuild each tiny fixture from its spec and state dict with the Science TacGen and check
logits, loss and gradients (train mode at the fixture's r, eval mode at r = 3). An engineering implementation passes
if it reproduces the same tensors from the same state dict (tolerances below, fp32 CPU). Usage: pc_parity_test.py"""
import json, os, sys
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
REPO = Path(__file__).resolve().parent.parent
sv = sys.argv; sys.argv = [sv[0], json.dumps({"device": "cpu"})]; sys.path.insert(0, str(REPO / "scripts"))
import train_tacgen as TG  # noqa: E402
sys.argv = sv
import torch, torch.nn.functional as F  # noqa: E402
VOCAB = json.loads(Path("/tmp/lvr-spongn/runs_m4/vocab.json").read_text()); NV = len(VOCAB) + 4
ATOL, RTOL = 1e-5, 1e-4
ok = True
for fn in sorted((REPO / "reports/science_v2/programme_c/fixtures").glob("tiny_*.pt")):
    fx = torch.load(fn, weights_only=False)
    m = TG.model_from_spec(fx["spec"], NV, VOCAB); m.load_state_dict(fx["state_dict"])
    m.train()
    if fx["r_train"]: m.r_now = fx["r_train"]
    lg = m(fx["ids"], keep=fx["keep"]).float()
    loss = F.cross_entropy(lg.view(-1, NV), fx["tgt"].view(-1), ignore_index=-100); loss.backward()
    e_l = (lg - fx["train_logits"]).abs().max().item()
    e_g = max((p.grad - fx["grads"][k]).abs().max().item() for k, p in m.named_parameters() if k in fx["grads"])
    m.eval()
    if fx["r_eval"]: m.r_eval = fx["r_eval"]
    with torch.no_grad():
        e_e = (m(fx["ids"], keep=fx["keep"]).float() - fx["eval_logits"]).abs().max().item()
    good = e_l < ATOL and e_e < ATOL and e_g < ATOL and abs(loss.item() - fx["train_loss"]) < 1e-6
    ok &= good
    print(f"{fn.stem:16s} train_logit_err {e_l:.2e} eval_logit_err {e_e:.2e} grad_err {e_g:.2e} {'PASS' if good else 'FAIL'}")
sys.exit(0 if ok else 1)
