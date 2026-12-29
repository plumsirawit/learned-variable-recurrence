#!/usr/bin/env python3
"""Programme S stage 2 runner: train one (arch, supervision, seed) cell by imitation, then evaluate verified success
on the fixed evaluation sets with the recursive proof state of ps2_env.Episode (greedy decisions).

Usage: ps2_train.py '<json spec>'; spec: arch (D8|D4|RLN|E), sup (s0|s1|s1sh), seed, [steps 4000, bs 256, lr 1e-3,
warmup 100, pool_n 200000, eval_seed 20261230, eval_n 500, device cuda, sweep_T [1,2,4,6] (RLN/E only, k4 and k6,
first 200 items), out]. Per-item records stay in /tmp (out dir); result.json holds aggregates and is written last."""
import json
import os
import pickle
import random
import sys
import time
from pathlib import Path

SPEC = json.loads(sys.argv[1])
if SPEC.get("device", "cuda") == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
if os.environ.get("LVR_CUDA_BLOCKING") == "1":       # blocking sync: the driver sleeps instead of spinning a core
    import ctypes, glob as _glob
    for _lib in _glob.glob(str(Path(sys.prefix) / "lib/python3*/site-packages/nvidia/cu*/lib/libcudart.so*")):
        try:
            ctypes.CDLL(_lib).cudaSetDeviceFlags(4)
            break
        except OSError:
            pass
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ps2_env as E  # noqa: E402
import ps2_models as PM  # noqa: E402

ROOT = Path("/tmp/lvr-spongn/programme_s/stage2")
CATS = ["k1", "k2seen", "k2unseen", "k3", "k4", "k5", "k6"]


def cached(path, fn):
    if path.exists():
        return pickle.load(open(path, "rb"))
    obj = fn()
    tmp = path.with_suffix(f".tmp{os.getpid()}")
    pickle.dump(obj, open(tmp, "wb")); os.replace(tmp, path)
    return obj


def build_arrays(pool, sup, seed):
    """{n: dict of int64 arrays cur, goal [N, n], typ, act [N], word [N, n] (0-based tokens, -100 = no target)}."""
    rng = random.Random(seed * 7 + 3)
    by = {}
    for inst in pool:
        n = len(inst["u"])
        for cur, goal, ty, a, w in E.decisions(inst, sup, rng):
            by.setdefault(n, []).append((cur, goal, ty, a, w))
    out = {}
    for n, ds in by.items():
        out[n] = {"cur": np.array([d[0] for d in ds], dtype=np.int64),
                  "goal": np.array([d[1] for d in ds], dtype=np.int64),
                  "typ": np.array([d[2] for d in ds], dtype=np.int64),
                  "act": np.array([max(d[3], 0) for d in ds], dtype=np.int64),
                  "word": np.array([[c - 1 for c in d[4]] if d[4] is not None else [-100] * n for d in ds],
                                   dtype=np.int64)}
    return out


def main():
    sp = SPEC
    arch, sup, seed = sp["arch"], sp["sup"], sp["seed"]
    steps, bs, lr, warm = sp.get("steps", 4000), sp.get("bs", 256), sp.get("lr", 1e-3), sp.get("warmup", 100)
    dev = torch.device(sp.get("device", "cuda"))
    torch.set_num_threads(sp.get("threads", 1))
    out = Path(sp.get("out", ROOT / "runs" / f"{arch}_{sup}_sd{seed}"))
    out.mkdir(parents=True, exist_ok=True)
    ROOT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    pool_n = sp.get("pool_n", 200000)
    pool = cached(ROOT / f"pool_seed{seed}_{pool_n}.pkl", lambda: E.train_pool(seed, pool_n))
    ev_seed, ev_n = sp.get("eval_seed", 20261230), sp.get("eval_n", 500)
    evs = cached(ROOT / f"eval_{ev_seed}_{ev_n}.pkl", lambda: E.eval_sets(ev_seed, ev_n))
    arrs = build_arrays(pool, sup, seed)
    ns = sorted(arrs)
    t_data = time.time() - t0

    torch.manual_seed(seed)
    m = PM.Net(arch).to(dev)
    decay = [p for nme, p in m.named_parameters() if p.dim() >= 2 and "emb" not in nme and "seg" not in nme]
    nodecay = [p for nme, p in m.named_parameters() if not (p.dim() >= 2 and "emb" not in nme and "seg" not in nme)]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": 0.01}, {"params": nodecay, "weight_decay": 0.0}],
                            lr=lr, betas=(0.9, 0.95))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / warm))
    brng = np.random.default_rng(seed)
    amp = dev.type == "cuda"
    log = open(out / "train_log.jsonl", "w")
    t1 = time.time()
    m.train()
    for step in range(steps):
        n = int(ns[brng.integers(len(ns))])
        A = arrs[n]
        idx = brng.integers(0, len(A["typ"]), bs)
        cur, goal = torch.from_numpy(A["cur"][idx]), torch.from_numpy(A["goal"][idx])
        x = torch.cat([torch.zeros(bs, 1, dtype=torch.long), cur, goal], 1).to(dev, non_blocking=True)
        typ = torch.from_numpy(A["typ"][idx]).to(dev)
        act = torch.from_numpy(A["act"][idx]).to(dev)
        word = torch.from_numpy(A["word"][idx]).to(dev)
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=amp):
            tl, pl, wl = m(x, n)
        tl, pl, wl = tl.float(), pl.float(), wl.float()
        l_type = F.cross_entropy(tl, typ)
        l_ptr = (F.cross_entropy(pl, act, reduction="none") * (typ == 0)).sum() / bs
        l_word = F.cross_entropy(wl.reshape(-1, PM.G), word.reshape(-1), ignore_index=-100, reduction="sum") / (bs * n)
        loss = l_type + l_ptr + l_word
        opt.zero_grad(set_to_none=True)
        loss.backward()
        gn = torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
        opt.step(); sched.step()
        if step % 250 == 0 or step == steps - 1:
            r = {"step": step, "loss": loss.item(), "type": l_type.item(), "ptr": l_ptr.item(),
                 "word": l_word.item(), "gnorm": gn.item(), "s": round(time.time() - t1, 1)}
            log.write(json.dumps(r) + "\n"); log.flush()
            if not np.isfinite(r["loss"]):
                raise SystemExit("non-finite loss")
    t_train = time.time() - t1

    m.eval()

    @torch.no_grad()
    def run_eps(items, T=None):
        eps = [E.Episode(it) for it in items]
        by_n = {}
        for i, it in enumerate(items):
            by_n.setdefault(len(it["u"]), []).append(i)
        for n, ids in by_n.items():
            while True:
                live = [i for i in ids if eps[i].result is None]
                if not live:
                    break
                x = torch.tensor([[0] + list(eps[i].cur) + list(eps[i].stack[-1]) for i in live], device=dev)
                with torch.autocast("cuda", dtype=torch.bfloat16, enabled=amp):
                    tl, pl, wl = m(x, n, T)
                ty = tl.float().argmax(-1).tolist()
                a = pl.float().argmax(-1).tolist()
                w = (wl.float().argmax(-1) + 1).tolist()
                for j, i in enumerate(live):
                    eps[i].step(ty[j], a[j], w[j])
        return eps

    t2 = time.time()
    agg, per = {}, open(out / "eval_items.jsonl", "w")
    for c in CATS:
        eps = run_eps(evs[c])
        succ = [bool(e.result) for e in eps]
        agg[c] = {"n": len(eps), "success": float(np.mean(succ)),
                  "uses_subgoal": float(np.mean([e.n_sub > 0 for e in eps])),
                  "mean_subgoals": float(np.mean([e.n_sub for e in eps])),
                  "mean_calls_success": float(np.mean([e.calls for e in eps if e.result])) if any(succ) else None}
        for i, e in enumerate(eps):
            per.write(json.dumps({"cat": c, "i": i, "ok": bool(e.result), "calls": e.calls, "nsub": e.n_sub}) + "\n")
    per.close()
    sweep = {}
    if arch in ("RLN", "E"):
        for T in sp.get("sweep_T", [1, 2, 4, 6]):
            sweep[str(T)] = {c: float(np.mean([bool(e.result) for e in run_eps(evs[c][:200], T)])) for c in ("k4", "k6")}
    t_eval = time.time() - t2
    unseen = ["k2unseen", "k3", "k4", "k5", "k6"]
    res = {"spec": sp, "arch": arch, "sup": sup, "seed": seed, "params": PM.n_params(m),
           "block_apps": m.block_apps(), "eval": agg, "unseen_mean": float(np.mean([agg[c]["success"] for c in unseen])),
           "T_sweep": sweep, "final_loss": r, "t_data_s": round(t_data, 1), "t_train_s": round(t_train, 1),
           "t_eval_s": round(t_eval, 1), "gpu_max_mem_mb": (torch.cuda.max_memory_allocated() / 2**20) if amp else 0}
    torch.save(m.state_dict(), out / "weights.pt")
    (out / "result.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("arch", "sup", "seed", "unseen_mean", "t_train_s", "t_eval_s")}),
          {c: round(agg[c]["success"], 3) for c in CATS}, flush=True)


if __name__ == "__main__":
    main()
