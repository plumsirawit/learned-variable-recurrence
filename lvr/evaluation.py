"""Evaluation: static schedules, learned policies (argmax + global beta cost bias),
shuffled-schedule controls and (non-deployable) oracle.  Deterministic argmax outputs."""
from __future__ import annotations

import itertools

import numpy as np
import torch

from . import data as D
from .models import GateI, GateII, GateIII, Untied, fwd_flops
from .training import exact_match, per_example_ce

BETAS = [-4, -2, -1, 0, 1, 2, 4, 8]
SHUFFLE_SEED = 4242


def to_dev(split: dict, device):
    xs, ys, ts, ds = [], [], [], []
    for t in sorted(split):
        a = split[t]
        xs.append(torch.as_tensor(a["tokens"].astype(np.int64)))
        ys.append(torch.as_tensor(a["labels"].astype(np.int64)))
        ts.append(torch.full((len(a["tokens"]),), t))
        ds.append(torch.as_tensor(a["difficulty"].astype(np.int64)))
    return [torch.cat(v).to(device) for v in (xs, ys, ts, ds)]


@torch.no_grad()
def _batched(fn, x, y, bs=512):
    em, ce, extra = [], [], []
    for i in range(0, len(x), bs):
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=x.is_cuda):
            out, ex = fn(x[i:i + bs])
        em.append(exact_match(out, y[i:i + bs])); ce.append(per_example_ce(out, y[i:i + bs]))
        extra.append(ex)
    return torch.cat(em), torch.cat(ce), extra


def summarize(em, ce, flops, tk, df, sched=None) -> dict:
    em, ce = em.float().cpu(), ce.float().cpu()
    tk, df = tk.cpu(), df.cpu()
    flops = torch.as_tensor(flops, dtype=torch.float64).cpu()
    if flops.dim() == 0:
        flops = flops.expand(len(em))
    per_task = {}
    for t in sorted(tk.unique().tolist()):
        s = tk == t
        per_task[t] = {"em": float(em[s].mean()), "ce": float(ce[s].mean()),
                       "by_diff": {int(d): float(em[s & (df == d)].mean()) for d in df[s].unique().tolist()}}
        if sched is not None:
            per_task[t]["mean_sched"] = sched[s.to(sched.device)].float().mean(0).tolist()
    res = {"macro_em": float(np.mean([v["em"] for v in per_task.values()])), "per_task": per_task,
           "mean_flops": float(flops.mean()), "n": len(em)}
    if sched is not None:
        res["sched_hist"] = _hist(sched)
    return res


def _hist(sched):
    keys, counts = torch.unique(sched.cpu(), dim=0, return_counts=True)
    return {",".join(map(str, k.tolist())): int(c) for k, c in zip(keys, counts)}


def static_grid(model) -> list[tuple[int, ...]]:
    if isinstance(model, GateI):
        return [(k,) for k in range(1, 9)]
    if isinstance(model, GateII):
        n = len(model.R)
        g = set(itertools.product([1, 2, 4, 8], repeat=n)) | {(k,) * n for k in range(1, 9)}
        return sorted(s for s in g if all(1 <= v <= K for v, K in zip(s, model.node_K)))
    if isinstance(model, GateIII):
        return [(r, a, b) for r in (1, 2, 3, 6) for a in (1, 2, 3, 5) for b in (1, 2, 3, 5)]
    return []


@torch.no_grad()
def eval_untied(model, x, y, tk, df):
    model.eval()
    em, ce, _ = _batched(lambda xb: (model(xb), None), x, y)
    return summarize(em, ce, fwd_flops(model), tk, df), em


@torch.no_grad()
def eval_schedule(model, x, y, sched_all: torch.Tensor):
    model.eval()
    ems, ces = [], []
    for i in range(0, len(x), 512):
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=x.is_cuda):
            out = model.run_schedule(x[i:i + 512], sched_all[i:i + 512])
        ems.append(exact_match(out, y[i:i + 512])); ces.append(per_example_ce(out, y[i:i + 512]))
    return torch.cat(ems), torch.cat(ces)


def _node_costs(model, device):
    tot = model.node_K[0] if isinstance(model, GateI) else sum(model.node_K)
    return [torch.arange(1, K + 1, device=device).float() / tot for K in model.node_K]


@torch.no_grad()
def policy_schedules(model, x, beta: float = 0.0):
    """Argmax of each head with additive bias -beta*normalized_step_cost(k)."""
    model.eval()
    costs = _node_costs(model, x.device)
    scheds = []

    def policy(i, logits):
        return (logits.float() - beta * costs[i]).argmax(-1) + 1

    for i in range(0, len(x), 512):
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=x.is_cuda):
            _, s, _ = model.head_logits_and_run(x[i:i + 512], policy)
        scheds.append(s)
    return torch.cat(scheds)


def shuffle_within_task(sched, tk, seed=SHUFFLE_SEED, global_=False):
    g = torch.Generator().manual_seed(seed)
    out = sched.clone()
    groups = [torch.ones_like(tk, dtype=torch.bool)] if global_ else [tk == t for t in tk.unique()]
    for s in groups:
        idx = s.nonzero(as_tuple=True)[0]
        perm = idx[torch.randperm(len(idx), generator=g).to(idx.device)]
        out[idx] = sched[perm]
    return out


def full_eval(model, split_t: list, tag: str, arrays: dict | None = None) -> dict:
    """Everything for one model on one split (tensors from to_dev).  If `arrays` is given,
    per-example correctness (and schedules) are stored there for paired statistics."""
    x, y, tk, df = split_t
    arrays = {} if arrays is None else arrays
    arrays[f"{tag}/task"], arrays[f"{tag}/difficulty"] = tk.cpu().numpy(), df.cpu().numpy()
    res = {"split": tag}
    if isinstance(model, Untied):
        res["untied"], em = eval_untied(model, x, y, tk, df)
        arrays[f"{tag}/untied/em"] = em.cpu().numpy()
        return res
    grid = static_grid(model)
    em_mat, cost_mat = [], []
    res["static"] = {}
    for s in grid:
        sch = torch.tensor(s, device=x.device).expand(len(x), -1)
        em, ce = eval_schedule(model, x, y, sch)
        fl = fwd_flops(model, sch[:1]).item()
        res["static"][",".join(map(str, s))] = summarize(em, ce, fl, tk, df)
        em_mat.append(em.cpu()); cost_mat.append(fl)
        arrays[f"{tag}/static/{','.join(map(str, s))}/em"] = em.cpu().numpy()
    em_mat = torch.stack(em_mat)                           # [S, N]
    cost = torch.tensor(cost_mat, dtype=torch.float64)
    # oracle over static grid: cheapest correct schedule; if none correct, cheapest schedule
    big = torch.where(em_mat, cost[:, None], torch.full_like(em_mat, float("inf"), dtype=torch.float64))
    best = big.min(0)
    any_ok = em_mat.any(0)
    ofl = torch.where(any_ok, best.values, cost.min())
    res["oracle"] = {"upper_bound_em_macro": float(np.mean([any_ok[(tk == t).cpu()].float().mean()
                                                           for t in tk.unique().tolist()])),
                     "mean_flops": float(ofl.mean()), "grid_size": len(grid),
                     "note": "non-deployable; uses gold labels; restricted to static grid"}
    # learned policy frontier
    res["policy"] = {}
    for beta in BETAS:
        sch = policy_schedules(model, x, beta)
        em, ce = eval_schedule(model, x, y, sch)
        r = summarize(em, ce, fwd_flops(model, sch), tk, df, sched=sch)
        arrays[f"{tag}/policy/{beta}/em"] = em.cpu().numpy()
        arrays[f"{tag}/policy/{beta}/sched"] = sch.cpu().numpy()
        arrays[f"{tag}/policy/{beta}/flops"] = fwd_flops(model, sch).cpu().numpy()
        r["sched_by_diff"] = {t: {int(d): sch[(tk == t) & (df == d)].float().mean(0).tolist()
                                  for d in df[tk == t].unique().tolist()} for t in tk.unique().tolist()}
        r["var_within_task_diff"] = {t: float(np.mean([sch[(tk == t) & (df == d)].float().sum(1).var().item()
                                                       for d in df[tk == t].unique().tolist()]))
                                     for t in tk.unique().tolist()}
        if beta == 0:
            shuf = shuffle_within_task(sch, tk)
            em2, ce2 = eval_schedule(model, x, y, shuf)
            r["shuffled_within_task"] = summarize(em2, ce2, fwd_flops(model, shuf), tk, df)
            arrays[f"{tag}/policy/shuffled/em"] = em2.cpu().numpy()
            shg = shuffle_within_task(sch, tk, global_=True)
            em3, ce3 = eval_schedule(model, x, y, shg)
            r["shuffled_global"] = summarize(em3, ce3, fwd_flops(model, shg), tk, df)
            # within-task depth variance conditional on nominal difficulty
            r["within_task_var"] = {t: float(sch[(tk == t)].float().sum(1).var())
                                    for t in tk.unique().tolist()}
        res["policy"][str(beta)] = r
    return res


@torch.no_grad()
def parity_check(model, x, atol=2e-2) -> float:
    """Hard grouped (compacted) vs masked dense reference on random legal schedules."""
    model.eval()
    g = torch.Generator().manual_seed(0)
    sch = torch.stack([torch.randint(1, K + 1, (len(x),), generator=g) for K in model.node_K], 1).to(x.device)
    a = model.run_schedule(x, sch, compact=True)
    b = model.run_schedule(x, sch, compact=False)
    return float((a - b).abs().max())
