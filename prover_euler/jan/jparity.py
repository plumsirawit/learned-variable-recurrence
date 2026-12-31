#!/usr/bin/env python3
"""Gradient-equivalence gates for the January runner (Eigen's note section 3.3), torchrun --nproc_per_node 2.
Batch: the first 2*N dev rows (fixed). Loss exactly as jtrain.py: sum CE over tactic+EOS / global supervised count,
x WORLD under DDP averaging. r fixed at r_mean (eval depth) for the comparison; model in train mode.
  1. Accumulation parity (rank 0, no DDP): full batch in one micro-batch vs the runner's token-budget packing.
  2. DDP parity: each rank takes half the rows and packs them into micro-batches (no_sync on all but the last);
     the all-reduced DDP gradient is compared with rank 0's single-process full-batch gradient (same init).
  Both in fp32 (autocast off: exact algebra, tolerance 1e-5 relative) and bf16 autocast (informational).
  3. One AdamW step from the DDP gradient vs from the single-process gradient: parameter max abs difference.
  python jparity.py AUX ARCH D HEADS PRE CORE CODA BLOCKS N MB_TOKENS"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch
import torch.distributed as dist
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "pd_fp16"))
import jdata as J  # noqa: E402

aux, arch = sys.argv[1], sys.argv[2]
d, heads, pre, core, coda, blocks, N, mbt = map(int, sys.argv[3:11])
dist.init_process_group("nccl"); R, Wd = dist.get_rank(), dist.get_world_size()
L = int(os.environ["LOCAL_RANK"]); dev = torch.device("cuda", L); torch.cuda.set_device(dev)
torch.backends.cuda.matmul.allow_tf32 = False; torch.backends.cudnn.allow_tf32 = False
sys.argv = [sys.argv[0]]
import train_tacgen as TG  # noqa: E402
import pd_tacgen  # noqa: E402,F401
TG.GOAL_MAX, TG.TAC_MAX = J.W_DEFAULT, 192
vocab = J.load_vocab(os.path.join(aux, "vocab.json")); NV = len(vocab) + 4
spec = ({"d": d, "h": heads, "ffn": 4 * d, "L": pre + core + coda, "loop": {"pre": pre, "core": core, "coda": coda, "r": 3, "ln": True}, "pd": "inj"}
        if arch == "rln_inj" else {"d": d, "h": heads, "ffn": 4 * d, "L": blocks})
rows = [json.loads(l) for l in open(os.path.join(aux, "dev.jsonl"))][:2 * N]
exs = [J.encode(r["goal"], r["tactic"], vocab) for r in rows]


def build():
    torch.manual_seed(1)
    m = TG.model_from_spec(spec, NV, vocab).to(dev)
    if arch == "rln_inj":
        with torch.no_grad():
            m.gamma.normal_(0, 0.1)          # non-zero injection gate so its gradient path is exercised
        m.r_now = 3
    m.train()
    return m


def batchify(es):
    T = max(len(s) for s, _ in es)
    ids = torch.zeros((len(es), T), dtype=torch.long); tgt = torch.full((len(es), T), -100, dtype=torch.long)
    for i, (s, p) in enumerate(es):
        st = torch.from_numpy(s.astype(np.int64)); ids[i, :len(s)] = st; tgt[i, p - 1:len(s) - 1] = st[p:]
    return ids.to(dev), tgt.to(dev)


def pack(es):
    srt = sorted(es, key=lambda e: -len(e[0])); mbs, cur = [], []
    for e in srt:
        if cur and max(len(cur[0][0]), len(e[0])) * (len(cur) + 1) > mbt:
            mbs.append(cur); cur = []
        cur.append(e)
    return mbs + ([cur] if cur else [])


def grads(m, mbs, scale_world=1, ddp=None, nglob=None, amp=False):
    m.zero_grad(set_to_none=True)
    net = ddp or m
    for i, mb in enumerate(mbs):
        ids, tgt = batchify(mb)
        ctx = ddp.no_sync() if (ddp is not None and i < len(mbs) - 1) else torch.enable_grad()
        with ctx:
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=amp):
                lg = net(ids)
            l = F.cross_entropy(lg.float().view(-1, NV), tgt.view(-1), ignore_index=-100, reduction="sum")
            (l * (scale_world / nglob)).backward()
    return torch.cat([p.grad.reshape(-1).float() for p in m.parameters()])


def cmp(a, b):
    return {"max_abs": float((a - b).abs().max()), "rel_l2": float((a - b).norm() / b.norm())}


from torch.nn.attention import sdpa_kernel, SDPBackend  # noqa: E402
res = {}
_k = sdpa_kernel([SDPBackend.EFFICIENT_ATTENTION, SDPBackend.FLASH_ATTENTION]); _k.__enter__()   # fp32 without T x T matrices
for amp in (False, True):
    tag = "bf16" if amp else "fp32"
    ref_m = build()
    nsup = sum(len(s) - p for s, p in exs)
    if R == 0:
        g_full = grads(ref_m, [exs], 1, None, nsup, amp)
        g_acc = grads(ref_m, pack(exs), 1, None, nsup, amp)
        res[f"accum_{tag}"] = dict(cmp(g_acc, g_full), n_microbatches=len(pack(exs)))
    m = build()
    ddp = torch.nn.parallel.DistributedDataParallel(m, device_ids=[L], broadcast_buffers=False)
    mine = exs[R::Wd]
    cnt = torch.tensor([float(sum(len(s) - p for s, p in mine))], device=dev); dist.all_reduce(cnt)
    g_ddp = grads(m, pack(mine), Wd, ddp, float(cnt), amp)
    if R == 0:
        res[f"ddp_{tag}"] = dict(cmp(g_ddp, g_full), n_microbatches_rank0=len(pack(mine)))
        if not amp:
            o1 = torch.optim.AdamW(ref_m.parameters(), lr=1e-3, betas=(0.9, 0.95), weight_decay=0.01)
            o2 = torch.optim.AdamW(m.parameters(), lr=1e-3, betas=(0.9, 0.95), weight_decay=0.01)
            grads(ref_m, [exs], 1, None, nsup, False); o1.step(); o2.step()
            diff = max(float((p - q).abs().max()) for p, q in zip(ref_m.parameters(), m.parameters()))
            res["adamw_step_param_max_abs_fp32"] = diff
    dist.barrier()
if R == 0:
    ok = all(res[f"{k}_fp32"]["rel_l2"] < 1e-5 for k in ("accum", "ddp"))
    print("PARITY", json.dumps({"arch": arch, "d": d, "rows": len(exs), "mb_tokens": mbt, "pass_fp32": ok, **res}), flush=True)
dist.destroy_process_group()
