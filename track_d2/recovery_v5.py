"""Exercise CPU-only rank data recovery and global denoms using a private, local Gloo group."""

from collections import Counter
from datetime import timedelta
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
import torch.distributed as dist
import torch.multiprocessing as mp

from . import data_recovery as d, response_balance
from .amended import load
from .corpus import sha
from .night import active, OUT
from .release import authorize, portable_pack, stamp
from .release_audit import write
from .verify_v5 import MANIFEST, check

V5 = OUT / "v5b"
CUTS = [31, 32, 124, 217]


def plan():
    active()
    if sha(V5 / "manifest.json") != MANIFEST:
        raise ValueError("candidate")
    m = load(V5 / "manifest.json")
    if sha(V5 / "lineage.json") != m["rights"] or sha(V5 / "tokenizer.json") != m["tokenizer"]:
        raise ValueError("manifest")
    graph = load(V5 / "lineage.json")
    for name, h in m["files"].items():
        key = graph["packs"][name]
        if name.startswith("dense"):
            authorize(graph["lineage"], key, "pretraining")
        else:
            portable_pack(graph["lineage"], key)
        if sha(V5 / "packed" / name) != h or graph["lineage"][key]["sha256"] != h:
            raise ValueError("payload")
    schedule = load(V5 / "packed/schedule.json")
    steps = response_balance.per_rank(schedule)
    if (
        Counter(tuple(r) for b in schedule for r in b)
        != Counter(tuple(r) for s in steps for b in s for r in b)
        or len(steps) != 185
        or any(len(s) != 3 for s in steps)
    ):
        raise ValueError("coverage")
    n = m["dense_positions"] - 1
    a = [min(n - i, d.BLOCK) for i in range(0, n, d.BLOCK)]
    b = [sum(map(response_balance.labels, s)) for s in steps]
    if (sum(a), sum(b), a[-1]) != (3079034, 720660, 31610):
        raise ValueError("loss")
    spec = dict(
        pack=MANIFEST,
        rights=m["rights"],
        order=stamp(steps),
        dense=a,
        sft=b,
        world=d.WORLD,
        code=[sha(Path(p)) for p in (__file__, d.__file__, response_balance.__file__)],
        backend="gloo",
        weights=False,
        training_authorization=False,
        release_approved=False,
    )
    return spec, steps, m["controls"]


def ignored_control():
    # Deliberately artificial, no model, no gradient. Empty local means are undefined.
    loss = torch.nn.functional.cross_entropy(
        torch.zeros(8, 2), torch.full((8,), -100), reduction="sum"
    )
    if not torch.isfinite(loss) or loss.item() != 0:
        raise ValueError("all ignored")


def worker(rank, folder, start, stop, pin):
    torch.set_num_threads(1)
    ignored_control()
    spec, steps, c = plan()
    state = load(folder.parent / f"cursor-{start}.json")
    parent = d.restore(state, pin, spec, start, rank)
    raw = np.memmap(V5 / "packed/dense.bin", dtype="<u2", mode="r")
    labels = np.memmap(V5 / "packed/sft.bin", dtype="<u2", mode="r")
    dist.init_process_group(
        "gloo",
        init_method=(folder / "rendezvous").as_uri(),
        rank=rank,
        world_size=d.WORLD,
        timeout=timedelta(seconds=45),
    )
    try:
        result = []
        for i in range(start, stop):
            active()
            spans = []
            hashes = []
            count = positions = 0
            if i < len(spec["dense"]):
                for first, size, x, y, total in d.dense(raw, i, rank, c["pad"]):
                    if int((y != -100).sum()) != size or torch.any(x.flatten()[size:] != c["pad"]):
                        raise ValueError("tail")
                    count += size
                    positions += x.numel()
                    spans.append([first, size])
                    hashes.append(d.fingerprint(x, y))
            else:
                x, y, total = d.supervised(labels, steps[i - len(spec["dense"])], rank, c)
                count = int((y != -100).sum())
                positions = x.numel()
                hashes.append(d.fingerprint(x, y))
            summary = torch.tensor([count, 1, i], dtype=torch.int64)
            dist.all_reduce(summary)
            if summary.tolist() != [total, 3, 3 * i]:
                raise ValueError("denominator")
            result.append(
                dict(
                    rank=rank,
                    step=i,
                    targets=count,
                    total=total,
                    positions=positions,
                    tensors=hashes,
                    spans=spans,
                )
            )
        write(folder / f"rank-{rank}.json", dict(parent=parent, history=result))
        dist.barrier()
    finally:
        dist.destroy_process_group()


def run(label):
    if label not in {"gloo5a", "gloo5b"}:
        raise ValueError("scope")
    os.environ.update(
        CUDA_VISIBLE_DEVICES="",
        GLOO_SOCKET_IFNAME="lo",
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
    check()
    spec, _, _ = plan()
    folder = OUT / label
    folder.mkdir(mode=0o700)
    write(folder / "spec.json", spec)
    empty = [[] for _ in range(d.WORLD)]
    state = d.receipt(spec, 0, empty)
    write(folder / "cursor-0.json", state)

    def segment(name, start, stop):
        active()
        path = folder / name
        path.mkdir(mode=0o700)
        mp.spawn(worker, args=(path, start, stop, stamp(state)), nprocs=d.WORLD)
        data = [load(path / f"rank-{k}.json") for k in range(d.WORLD)]
        if [v["parent"] for v in data] != state["chains"]:
            raise ValueError("resume")
        return [v["history"] for v in data]

    reference = segment("reference", 0, CUTS[-1])
    d.compare(spec, reference)
    start = negative = 0
    history = empty
    for end in CUTS:
        rows = segment(f"to-{end}", start, end)
        for i, h in enumerate(rows):
            if h != reference[i][start:end]:
                raise ValueError("drift")
            history[i].extend(h)
        state = d.receipt(spec, end, history)
        negative += d.negative(state, spec)
        write(folder / f"cursor-{end}.json", state)
        start = end
    d.compare(spec, history)
    if history != reference or plan()[0] != spec:
        raise ValueError("lineage")
    result = dict(
        manifest=MANIFEST,
        plan=stamp(spec),
        history=stamp(history),
        cursor=state["cursor"],
        restarts=CUTS[:-1],
        negative=negative,
        collective_counts=2 * CUTS[-1],
        tail=[[n for _, n in r[31]["spans"]] for r in history],
        min_labels=min(spec["sft"]),
        max_labels=max(spec["sft"]),
        backend="gloo",
        world=3,
        training_authorization=False,
        weights=False,
        release_approved=False,
    )
    write(folder / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
