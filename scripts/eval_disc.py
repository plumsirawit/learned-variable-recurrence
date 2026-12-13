#!/usr/bin/env python3
"""Evaluate a discrete-interface-state Gate I model (train_v2 option "disc") on T1/T4 at long depths.
Loads weights.pt (or ckpt.pt mid-run). Reports dev_far EM by difficulty, plus EM on freshly generated
chains of hop count H in {20, 24, 31} (not in any split; same generator), with k = H iterations.
Usage: eval_disc.py <run_name> [n_fresh=500]"""
import json
import os
import random
import sys
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402

from lvr import bench_v2 as B  # noqa: E402
from lvr import data as D  # noqa: E402
from lvr.configs import MODEL_CFGS  # noqa: E402
from lvr.models import build  # noqa: E402
from lvr.resources import REPO, ROOT  # noqa: E402


def main():
    name = sys.argv[1]
    nf = int(sys.argv[2]) if len(sys.argv) > 2 else 500
    torch.set_num_threads(4)
    run = ROOT / "runs_v2" / name
    if (run / "result.json").exists():
        spec = json.loads((run / "result.json").read_text())["spec"]
    else:
        lines = (REPO / "configs" / "v2B" / "probe_disc.jsonl").read_text().splitlines()
        spec = next(json.loads(ln) for ln in lines if ln.strip() and json.loads(ln)["name"] == name)
    task = spec["task"]
    m = build(dict(MODEL_CFGS["I"], pos="rope"))
    m.state_emb = torch.nn.Embedding(D.NUM_CLASSES + 1, MODEL_CFGS["I"]["d"])
    if (run / "weights.pt").exists():
        sd, src = torch.load(run / "weights.pt", weights_only=True), "weights.pt"
    else:
        st = torch.load(run / "ckpt.pt", weights_only=False)
        sd, src = st["model"], f"ckpt.pt@{st['step']}"
    m.load_state_dict(sd)
    m.eval()
    NULL, QS = D.NUM_CLASSES, D.QUERY_START

    def hide(x):  # runs trained with mask_hops never see the hop-count value token
        if spec.get("mask_hops"):
            x = x.copy(); x[np.arange(len(x)), np.argmax(x == D.HOPS, axis=1) + 1] = D.PAD
        return x

    def rollout(x, k):
        x = hide(x)
        with torch.no_grad():
            z0, keep, mm = m.encode(torch.from_numpy(x))
            v = torch.full((len(x), D.N_QUERY), NULL, dtype=torch.long)
            used = torch.zeros_like(v, dtype=torch.bool); used[:, 0] = True
            for _ in range(k):
                zi = z0.clone()
                zi[:, QS:QS + D.N_QUERY] = zi[:, QS:QS + D.N_QUERY] + m.state_emb(v)
                lg = m.decode(m.R(zi, mm), mm)
                v = torch.where(used, lg.argmax(-1), torch.full_like(v, NULL))
        return v[:, 0].numpy()

    def rollout_halt(x, kmax=40):
        """No depth given: iterate until the state stops changing (fixed point), per example."""
        x = hide(x)
        with torch.no_grad():
            z0, keep, mm = m.encode(torch.from_numpy(x))
            v = torch.full((len(x), D.N_QUERY), NULL, dtype=torch.long)
            used = torch.zeros_like(v, dtype=torch.bool); used[:, 0] = True
            pred = torch.full((len(x),), -1, dtype=torch.long)
            steps = torch.full((len(x),), kmax, dtype=torch.long)
            for t in range(kmax):
                zi = z0.clone()
                zi[:, QS:QS + D.N_QUERY] = zi[:, QS:QS + D.N_QUERY] + m.state_emb(v)
                lg = m.decode(m.R(zi, mm), mm)
                nv = torch.where(used, lg.argmax(-1), torch.full_like(v, NULL))
                newly = (pred < 0) & (nv[:, 0] == v[:, 0])
                pred[newly] = nv[newly, 0]; steps[newly] = t
                v = nv
            pred[pred < 0] = v[pred < 0, 0]
        return pred.numpy(), steps.numpy()

    res = {"run": name, "weights": src, "task": task}
    if task == 4:  # absorbing terminals: report given-depth EM and fixed-point-halting EM
        for sp in ("dev_iid", "dev_ood"):
            a = B.load(sp, task)
            x, y, d = a["tokens"].astype(np.int64), a["labels"].astype(np.int64), a["difficulty"]
            by, byh, st = {}, {}, {}
            for dd in np.unique(d):
                idx = np.where(d == dd)[0]
                by[int(dd)] = round(float((rollout(x[idx], int(dd)) == y[idx, 0]).mean()), 4)
                ph, sh = rollout_halt(x[idx])
                byh[int(dd)] = round(float((ph == y[idx, 0]).mean()), 4)
                st[int(dd)] = round(float(sh.mean()), 2)
            res[sp + "_given_k_by_d"], res[sp + "_halt_by_d"], res[sp + "_halt_steps_by_d"] = by, byh, st
        rng = random.Random(4242)
        fr, frs = {}, {}
        for H in (8, 10, 12):  # fresh; the 3-terminal generator caps depth at 8 for n = 16, so use 1 distractor
            try:
                ex = [D._gen_t4_fixed(rng, H, 16, 1) for _ in range(nf)]
            except Exception as err:  # generator may not support this depth
                fr[H] = f"n/a ({type(err).__name__})"; continue
            xs = np.array([e.tokens for e in ex], np.int64); ys = np.array([e.label[0] for e in ex], np.int64)
            ph, sh = rollout_halt(xs)
            fr[H], frs[H] = round(float((ph == ys).mean()), 4), round(float(sh.mean()), 2)
        res["fresh_1term_halt_by_H"], res["fresh_1term_halt_steps_by_H"] = fr, frs
        p = REPO / "reports" / "diag" / f"evaldisc_{name}.json"
        p.write_text(json.dumps(res, indent=1))
        print(json.dumps(res))
        return
    a = B.load("dev_far", task)
    x, y, d = a["tokens"].astype(np.int64), a["labels"].astype(np.int64), a["difficulty"]
    by = {}
    for dd in np.unique(d):
        idx = np.where(d == dd)[0]
        by[int(dd)] = round(float((rollout(x[idx], int(dd)) == y[idx, 0]).mean()), 4)
    res["dev_far_by_d"] = by
    res["dev_far"] = round(float(np.mean(list(by.values()))), 4)
    rng = random.Random(4242)
    fresh = {}
    for H in (20, 24, 31):  # hop count is an input token; NUM tokens cap at 31
        ex = [B.gen(rng, task, H) for _ in range(nf)]
        xs = np.array([e.tokens for e in ex], np.int64)
        ys = np.array([e.label[0] for e in ex], np.int64)
        fresh[H] = round(float((rollout(xs, H) == ys).mean()), 4)
    res["fresh_by_H"] = fresh
    p = REPO / "reports" / "diag" / f"evaldisc_{name}.json"
    p.write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


if __name__ == "__main__":
    main()
