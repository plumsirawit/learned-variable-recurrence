"""Bounded three-rank rehearsal only. Never create a demonstrator here."""

from dataclasses import asdict
import json
import math
import os
import time

import numpy as np
import torch
import torch.distributed as dist
import torch.multiprocessing as mp
from torch.nn import functional as F

from track_d.model import Config, Decoder, parameter_count
from .guard import check
from .f2_data import evidence, F as HOME
from .corpus import sha
from .train import stream, publish, ordered_mean, compare
from .f2_pack import length, validate

GLOBAL = 98304
WORLD = 3
CUTS = (32, 40, 52)
SEED = 20261221
STORE = HOME / "packed"


def shape(context):
    vocab = evidence("packed")["vocab"]
    return Config(vocab, 512, 8, 12 if vocab <= 16384 else 10, 1376, context)


def supervise(examples, length, c):
    tokens = torch.full((len(examples), length + 1), c["pad"], dtype=torch.long)
    y = torch.full_like(tokens[:, 1:], -100)
    for j, ids in enumerate(examples):
        if (
            len(ids) > length + 1
            or ids[0] not in (c["whole"], c["segment"], c["action"])
            or ids[-1] != c["eos"]
            or ids.count(c["response"]) != 1
        ):
            raise ValueError("bad formal channel")
        split = ids.index(c["response"])
        if (
            split <= 1
            or split >= len(ids) - 2
            or any(t < 0 or t >= c["bos"] for t in ids[1:split] + ids[split + 1 : -1])
        ):
            raise ValueError("unexpected control or empty field")
        tokens[j, : len(ids)] = torch.tensor(ids)
        y[j, split : len(ids) - 1] = tokens[j, split + 1 : len(ids)]
    return tokens[:, :-1], y


def controls():
    check()
    info = validate()
    if info["dense_positions"] <= 40 * GLOBAL:
        raise ValueError("insufficient distinct stream")
    return dict(
        representation="F2",
        model=asdict(shape(4096)),
        seed=SEED,
        world=WORLD,
        global_dense=GLOBAL,
        cuts=list(CUTS),
        init="random",
        algorithm="ordered-bf16-F2-v1",
        identities=dict(tokenizer=info["tokenizer"], records=info["records"], files=info["files"]),
        source=sha(__file__),
        torch=str(torch.__version__),
    )


def cursor(step, blocks):
    if not 0 <= step <= CUTS[-1]:
        raise ValueError("bad step")
    done = blocks[: max(0, step - CUTS[1])]
    return dict(
        dense=min(step, CUTS[1]) * GLOBAL,
        batches=len(done),
        rows=sum(map(len, done)),
        labels=sum(x[3] for b in done for x in b),
    )


def batches(step, rank, device, data, labels, blocks, codes):
    if step < CUTS[1]:
        width = 2048 if step < CUTS[0] else 4096
        offset = step * GLOBAL if width == 2048 else len(data) - 1 - (CUTS[1] - step) * GLOBAL
        for i in range(4):
            yield (*stream(data, offset + i * GLOBAL // 4, rank, 8192 // width, width, device), GLOBAL)
    else:
        block = blocks[step - CUTS[1]]
        n = length(block)
        local = block[rank::WORLD]
        denom = sum(x[3] for x in block)
        batch = 8192 // n
        for i in range(0, len(local), batch):
            rows = local[i : i + batch]
            ids = [labels[off : off + size + 1].tolist() for _, off, size, *_ in rows]
            x, y = supervise(ids, n, codes)
            if (y != -100).sum().item() != sum(x[3] for x in rows):
                raise ValueError("loss mask")
            yield x.to(device), y.to(device), denom


def optimizer(base):
    return torch.optim.AdamW(base.parameters(), lr=3e-4, betas=(0.9, 0.95), weight_decay=0.1, fused=True)


def rate(i, total, warm, peak):
    if i < warm:
        return peak * (i + 1) / warm
    return peak * (0.55 + 0.45 * math.cos(math.pi * (i + 1 - warm) / (total - warm)))


def load(path, spec, base, opt, dev, blocks):
    receipt = path.with_suffix(".sha256").read_text().strip()
    if sha(path) != receipt:
        raise ValueError("checkpoint checksum")
    s = torch.load(path, weights_only=True, map_location="cpu")
    if s["spec"] != spec or s["cursor"] != cursor(s["step"], blocks):
        raise ValueError("checkpoint trajectory")
    base.load_state_dict(s["model"])
    opt.load_state_dict(s["optimizer"])
    torch.set_rng_state(s["cpu_rng"])
    torch.cuda.set_rng_state(s["cuda_rng"], dev)
    return s["step"], receipt


def worker(rank, dest, part, resume, stop, spec):
    check()
    dev = torch.device("cuda", rank)
    torch.cuda.set_device(dev)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)
    dist.init_process_group(
        "nccl", init_method=(dest / part).as_uri(), rank=rank, world_size=WORLD, device_id=dev
    )
    try:
        data = np.memmap(STORE / "dense.bin", mode="r", dtype="<u2")
        labels = np.memmap(STORE / "sft.bin", mode="r", dtype="<u2")
        schedule = json.loads((STORE / "schedule.json").read_text())
        codes = evidence("packed")["controls"]
        longest = max(schedule, key=length)
        blocks = [b for b in schedule if b != longest][:11] + [longest]
        base = Decoder(shape(4096)).to(dev)
        opt = optimizer(base)
        begin, parent = (
            load(dest / (resume + ".pt"), spec, base, opt, dev, blocks) if resume else (0, None)
        )
        if not begin < stop <= 52:
            raise ValueError("smoke cap")

        def sync():
            dist.barrier(device_ids=[rank])
            torch.cuda.synchronize()

        for step in range(begin, stop):
            check()
            if step in (begin, *CUTS):
                sync()
                torch.cuda.reset_peak_memory_stats()
                start = time.monotonic()
                first = step
                norms = []
            if step == 40:
                opt = optimizer(base)
            lr = rate(step, 40, 2, 3e-4) if step < 40 else rate(step - 40, 12, 1, 3e-5)
            for group in opt.param_groups:
                group["lr"] = lr
            opt.zero_grad(set_to_none=True)
            for x, y, denom in batches(step, rank, dev, data, labels, blocks, codes):
                with torch.autocast("cuda", torch.bfloat16):
                    logits = base(x)
                    loss = F.cross_entropy(logits.flatten(0, 1), y.flatten(), reduction="sum")
                # ordered_mean divides by world. Varying response lengths require
                # a single denominator over all ranks and accumulation steps.
                (loss * (WORLD / denom)).backward()
                del logits
            ordered_mean(base, WORLD)
            norms.append(
                float(torch.nn.utils.clip_grad_norm_(base.parameters(), 1.0, error_if_nonfinite=True))
            )
            opt.step()
            end = step + 1
            if end in (*CUTS, stop):
                sync()
                seconds = time.monotonic() - start
                peaks = torch.tensor(
                    [torch.cuda.max_memory_allocated(), torch.cuda.max_memory_reserved()], device=dev
                )
                dist.all_reduce(peaks, op=dist.ReduceOp.MAX)
                if rank == 0:
                    delta = {k: v - cursor(first, blocks)[k] for k, v in cursor(end, blocks).items()}
                    print(
                        json.dumps(
                            dict(
                                part=part,
                                begin=first,
                                end=end,
                                seconds=seconds,
                                **delta,
                                norms=norms,
                                peak_bytes=peaks.tolist(),
                            )
                        ),
                        flush=True,
                    )
        sync()
        start = time.monotonic()
        if rank == 0:
            h = publish(
                dest / (part + ".pt"),
                dict(
                    spec=spec,
                    step=stop,
                    cursor=cursor(stop, blocks),
                    parent=parent,
                    model=base.state_dict(),
                    optimizer=opt.state_dict(),
                    cpu_rng=torch.get_rng_state(),
                    cuda_rng=torch.cuda.get_rng_state(),
                ),
            )
            print(
                json.dumps(dict(part=part, sha=h, save_s=time.monotonic() - start, parent=parent)),
                flush=True,
            )
        sync()
    finally:
        dist.destroy_process_group()


def run(dest):
    if os.environ.get("D2_GUARD") != "active" or parameter_count(shape(4096)) > 50_000_000:
        raise RuntimeError("guard required")
    spec = controls()
    for part, prior, stop in [
        ("control", None, 52),
        ("dense", None, 16),
        ("transition", "dense", 46),
        ("restart", "transition", 52),
    ]:
        check()
        mp.spawn(worker, args=(dest, part, prior, stop, spec), nprocs=WORLD)
    compare(dest / "control.pt", dest / "restart.pt")
    print(json.dumps(dict(recovered=True, spec=spec)), flush=True)
