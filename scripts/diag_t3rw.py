#!/usr/bin/env python3
"""Per-step diagnosis of T3 `rewrite` runs on dev_ood (depth 3) and dev_iid.
For each iteration i: rewrite exact-match given the ORACLE state (teacher-forced) and given the model's
own rollout; final answer EM from the oracle depth-1 state and from the model rollout.
Usage: diag_t3rw.py <run_name> [n=512]"""
import json, os, sys
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402
from lvr import bench_v2 as B, data as D  # noqa: E402
from lvr.configs import MODEL_CFGS  # noqa: E402
from lvr.models import build  # noqa: E402
from lvr.resources import REPO, ROOT  # noqa: E402

OPS = set(D.OP_TOK.values()); BSL = slice(1, D.QUERY_START)


def reduce_once(xn, P=7):
    out = xn.copy()
    for b in range(len(xn)):
        pos = [j for j in range(1, D.QUERY_START) if xn[b, j] != D.PAD]
        t = [int(xn[b, j]) for j in pos]
        for i in range(len(t) - 2):
            if t[i] in OPS and t[i + 1] not in OPS and t[i + 2] not in OPS:
                va, vb = t[i + 1] - D.NUM0, t[i + 2] - D.NUM0
                op = [o for o, c in D.OP_TOK.items() if c == t[i]][0]
                v = (va + vb) % P if op == "+" else (va - vb) % P if op == "-" else (va * vb) % P
                out[b, pos[i]] = D.NUM0 + v; out[b, pos[i + 1]] = D.PAD; out[b, pos[i + 2]] = D.PAD
    return out


def main():
    name = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 512
    torch.set_num_threads(4)
    run = ROOT / "runs_v2" / name
    m = build(dict(MODEL_CFGS["I"], pos="rope"))
    m.state_emb = torch.nn.Embedding(D.NUM_CLASSES + 1, MODEL_CFGS["I"]["d"])
    m.rw_head = torch.nn.Linear(MODEL_CFGS["I"]["d"], D.VOCAB_SIZE)
    if (run / "weights.pt").exists():
        sd, src = torch.load(run / "weights.pt", weights_only=True), "weights.pt"
    else:
        st = torch.load(run / "ckpt.pt", weights_only=False); sd, src = st["model"], f"ckpt@{st['step']}"
    m.load_state_dict(sd); m.eval()
    spec = json.loads((run / "result.json").read_text())["spec"] if (run / "result.json").exists() else \
        next(json.loads(l) for l in (REPO / "configs/v2B/probe_disc.jsonl").read_text().splitlines()
             if l.strip() and json.loads(l)["name"] == name)
    local = int(spec.get("local", 0))

    def compact(xc):
        out = np.full_like(xc, D.PAD); out[:, 0] = xc[:, 0]; out[:, D.QUERY_START:] = xc[:, D.QUERY_START:]
        for b in range(len(xc)):
            bb = [t for t in xc[b, BSL] if t != D.PAD]; out[b, 1:1 + len(bb)] = bb
        return out

    def step(xc):
        if local:
            xc = compact(xc)
        with torch.no_grad():
            x = torch.from_numpy(xc)
            if local:
                keep = x != D.PAD; ar = torch.arange(D.SEQ_LEN)
                band = (ar[:, None] - ar[None, :]).abs() <= local; band[D.QUERY_START:, :] = True
                mm = ((band[None] & keep[:, None, :]) | torch.eye(D.SEQ_LEN, dtype=torch.bool)[None])[:, None]
                z = m.enc(m.emb(x), mm)
            else:
                z, keep, mm = m.encode(x)
            zo = m.R(z, mm)
            ans = m.decode(zo, mm)[:, 0].argmax(-1).numpy()
            rl = m.rw_head(zo[:, BSL]).argmax(-1).numpy()
        nx = xc.copy(); live = xc[:, BSL] != D.PAD
        nx[:, BSL] = np.where(live, rl, D.PAD)
        return (compact(nx) if local else nx), ans

    res = {"run": name, "src": src}
    for sp in ("dev_iid", "dev_ood"):
        a = B.load(sp, 3); x, y, d = a["tokens"].astype(np.int64), a["labels"][:, 0], a["difficulty"]
        for dd in np.unique(d):
            idx = np.where(d == dd)[0][:n]; xo = x[idx]; xm = xo.copy(); r = {}
            for i in range(int(dd)):
                if local:
                    xo = compact(xo)
                po, ao = step(xo)          # model step on oracle state
                pm, am = step(xm)          # model step on own state
                to = reduce_once(xo)
                if local:
                    to = compact(to)
                if i < dd - 1:
                    r[f"step{i+1}_rewrite_oracle_in"] = round(float((po == to).all(1).mean()), 4)
                    tm = compact(reduce_once(xm)) if local else reduce_once(xm)
                    r[f"step{i+1}_rewrite_own_in"] = round(float((pm == tm).all(1).mean()), 4)
                    r[f"step{i+1}_own_state_correct"] = round(float((pm == to).all(1).mean()), 4) if i == 0 else None
                else:
                    r["answer_oracle_state"] = round(float((ao == y[idx]).mean()), 4)
                    r["answer_rollout"] = round(float((am == y[idx]).mean()), 4)
                xo, xm = to, pm
            res[f"{sp}_d{int(dd)}"] = r
    import random  # fresh deeper trees (not in any split), model rollout with k = depth
    rr = random.Random(4242)
    for dd in (4, 5, 6, 8, 10):
        es = []
        for _ in range(200 * n):
            try:
                e = B.gen(rr, 3, dd)
            except (AssertionError, ValueError, IndexError):
                continue
            if sum(1 for t in e.tokens[1:D.QUERY_START] if t != D.PAD) <= D.QUERY_START - 2:
                es.append(e)
            if len(es) == n:
                break
        if len(es) < n:
            continue
        xm = np.array([e.tokens for e in es], np.int64); yy = np.array([e.label[0] for e in es])
        x0 = xm.copy()
        for i in range(dd):
            xm, am = step(xm)
        res[f"fresh_d{dd}_answer_rollout"] = round(float((am == yy).mean()), 4)
        # halting with no depth given: iterate until the step's output body is a single token
        xh = x0; done = np.zeros(len(yy), bool); ah = np.full(len(yy), -1); it = np.zeros(len(yy), int)
        for i in range(3 * dd + 5):
            nx, a = step(xh)
            fin = ((nx[:, BSL] != D.PAD).sum(1) == 1) & ~done
            ah[fin] = a[fin]; it[fin] = i + 1; done |= fin; xh = nx
            if done.all():
                break
        res[f"fresh_d{dd}_halt_EM"] = round(float((ah == yy).mean()), 4)
        res[f"fresh_d{dd}_halt_iters_eq_depth"] = round(float((it == dd).mean()), 4)
    out = REPO / "reports" / "diag"; out.mkdir(parents=True, exist_ok=True)
    (out / f"t3rw_{name}.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
