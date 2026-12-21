"""One authorized random GREEN trajectory on zahedi. No arbitrary size or input options."""

from dataclasses import asdict
import json
import math
import os
from pathlib import Path
import subprocess
import time
import sys
from statistics import median

import numpy as np
import torch
import torch.distributed as dist
import torch.multiprocessing as mp
from torch import nn
from torch.nn import functional as fn

from track_d.model import Block, Config, Decoder, parameter_count
from .corpus import sha
from .guard import ROOT, check, require_gpu_admission
from .release import stamp, verify_checkpoint
from .release_audit import write
from .e_stage import verify_pack
from .f2_pack import length
from .rehearse import GLOBAL, WORLD, supervise, optimizer, rate
from .train import ordered_mean, stream, publish, compare

BASE = ROOT / "release-1"
GREEN = ROOT / "green-2"
STORE = GREEN / "packed"
DEST = ROOT / "demo29"
PIN = "fe6a7b2c68cd6b88f8881a202a69dbe529c44c5174d9901dbb9a6629fb9d0641"
CFG = Config(8192, 768, 12, 17, 2048, 4096)
SEED = 29
DENSE = 30
SFT = 185
LAST = DENSE + SFT


def guard():
    require_gpu_admission()
    check()
    if (
        os.environ.get("D2_GUARD") != "demo29"
        or parameter_count(CFG) != 126642432
        or WORLD != 3
        or GLOBAL != 98304
        or (ROOT / "REVOKED").exists()
    ):
        raise RuntimeError("approved demonstrator only")


class Demonstrator(nn.Module):
    """Same reference block and forward pass. Isolated size approval, no change to Track D."""

    readout = Decoder.readout
    forward = Decoder.forward

    def __init__(self):
        guard()
        super().__init__()
        c = CFG
        head = c.width // c.heads
        freq = 10000 ** (-torch.arange(0, head, 2).float() / head)
        theta = torch.outer(torch.arange(c.context), freq)
        self.register_buffer("cos", theta.cos(), persistent=False)
        self.register_buffer("sin", theta.sin(), persistent=False)
        self.logit_scale = 1.0
        self.embed = nn.Embedding(c.vocab, c.width)
        self.layers = nn.ModuleList(Block(c) for _ in range(c.depth))
        self.norm = nn.RMSNorm(c.width, eps=1e-5)
        nn.init.normal_(self.embed.weight, std=0.02)
        for layer in self.layers:
            for mod in (layer.qkv, layer.gate, layer.proj, layer.down):
                scale = math.sqrt(2 * c.depth) if mod in (layer.proj, layer.down) else 1
                nn.init.normal_(mod.weight, std=0.02 / scale)
        if sum(p.numel() for p in self.parameters()) != 126642432:
            raise RuntimeError("model drift")


def plan():
    check()
    graph, m = verify_pack(BASE, GREEN)
    if (
        sha(GREEN / "manifest.json") != PIN
        or m["status"] != "GREEN"
        or m["vocab"] != CFG.vocab
        or divmod(m["dense_positions"] - 1, GLOBAL) != (DENSE, 21260)
        or m["updates"] != SFT
        or m["supervised_rows"] != 17672
    ):
        raise ValueError("unpinned inputs")
    schedule = json.loads((STORE / "schedule.json").read_bytes())
    if cursor(LAST, schedule) != dict(dense=2949120, batches=185, rows=17672, labels=712212):
        raise ValueError("schedule")
    return graph, m, schedule


def cursor(step, schedule):
    if not 0 <= step <= LAST:
        raise ValueError("cursor")
    blocks = schedule[: max(0, step - DENSE)]
    return dict(
        dense=min(step, DENSE) * GLOBAL,
        batches=len(blocks),
        rows=sum(map(len, blocks)),
        labels=sum(r[3] for b in blocks for r in b),
    )


def specification():
    graph, m, schedule = plan()
    if subprocess.check_output(
        ["git", "branch", "--show-current"]
    ).strip() != b"track-d2-zahedi" or subprocess.check_output(["git", "status", "--porcelain"]):
        raise ValueError("uncommitted or wrong code")
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    return dict(
        seed=SEED,
        model=asdict(CFG),
        world=WORLD,
        global_dense=GLOBAL,
        torch=str(torch.__version__),
        git=source,
        software=stamp(
            {
                s: sha(Path(s))
                for s in (
                    "track_d2/demo.py",
                    "track_d2/rehearse.py",
                    "track_d2/train.py",
                    "track_d/model.py",
                    "track_d2/guard.py",
                    "track_d2/environment.lock",
                )
            }
        ),
        processing=stamp(
            {
                s: sha(Path("track_d2") / s)
                for s in ("green_pack.py", "release.py", "release_audit.py", "f2_pack.py")
            }
        ),
        manifest=PIN,
        rights=m["rights"],
        tokenizer=graph["tokenizer"],
        stages=[DENSE, SFT],
        controls=m["controls"],
        schedule=m["files"]["schedule.json"],
        optimizer="fused-adamw-ordered-bf16-v1",
    )


def batches(step, rank, dev, data, labels, schedule, c):
    if step < DENSE:
        for j in range(4):
            yield (*stream(data, step * GLOBAL + j * GLOBAL // 4, rank, 4, 2048, dev), GLOBAL)
    else:
        block = schedule[step - DENSE]
        width = length(block)
        local = block[rank::WORLD]
        denom = sum(r[3] for r in block)
        batch = 8192 // width
        for j in range(0, len(local), batch):
            rows = local[j : j + batch]
            x, y = supervise([labels[p : p + n + 1].tolist() for _, p, n, _ in rows], width, c)
            if int((y != -100).sum()) != sum(r[3] for r in rows):
                raise ValueError("mask")
            yield x.to(dev), y.to(dev), denom


def clipped(norms, step):
    warm = 20 if step <= DENSE else DENSE + 24
    return step - warm >= 100 and sum(v > 1 for v in norms[-100:]) > 95


def read_image(name, spec, g, schedule):
    file = DEST / (name + ".pt")
    h = sha(file)
    if file.with_suffix(".sha256").read_text().strip() != h:
        raise ValueError("checkpoint digest")
    receipt = json.loads(file.with_suffix(".rights.json").read_bytes())
    key = receipt["root"]
    images = receipt["images"]
    verify_checkpoint(images, key, g["lineage"])
    node = images[key]
    state = torch.load(file, weights_only=True, map_location="cpu", mmap=True)
    if (
        node["sha256"] != h
        or node["tokenizer"] != g["tokenizer"]
        or node["training_software"] != spec["software"]
        or node["processing_software"] != spec["processing"]
        or state["spec"] != spec
        or state["cursor"] != cursor(state["step"], schedule)
        or node["parent"] != state["parent"]
        or len(state["norms"]) != state["step"]
        or state["step"] != node["step"]
    ):
        raise ValueError("trajectory or lineage")
    return state, images, key


def save(name, spec, step, g, schedule, previous, images, model, opt, norms):
    guard()
    path = DEST / (name + ".pt")
    pos = cursor(step, schedule)
    state = dict(
        spec=spec,
        step=step,
        cursor=pos,
        parent=previous,
        norms=norms,
        model=model.state_dict(),
        optimizer=opt.state_dict(),
        cpu_rng=torch.get_rng_state(),
        cuda_rng=torch.cuda.get_rng_state(),
    )
    start = time.monotonic()
    h = publish(path, state)
    inputs = [
        dict(root=root, use="pretraining" if role.startswith("dense") else "supervision")
        for role, root in g["packs"].items()
        if step > DENSE or role.startswith("dense")
    ]
    node = dict(
        kind="checkpoint",
        sha256=h,
        step=step,
        initialization="resume" if previous else "random",
        parent=previous,
        processing_software=spec["processing"],
        training_software=spec["software"],
        tokenizer=g["tokenizer"],
        inputs=inputs,
        weight_rights="PENDING",
        data_review="GREEN",
        release_approved=False,
    )
    key = stamp(node)
    images[key] = node
    verify_checkpoint(images, key, g["lineage"])
    receipt = write(
        path.with_suffix(".rights.json"), dict(root=key, images=images, graph=spec["rights"])
    )
    print(
        json.dumps(
            dict(
                image=name,
                step=step,
                sha256=h,
                lineage=receipt,
                parent=previous,
                cursor=pos,
                save_s=time.monotonic() - start,
            )
        ),
        flush=True,
    )
    return key


def review_alarm(norms, end):
    # A new crossing is a new episode. For the reviewed, ongoing episode,
    # monitor both peak and central tendency on every additional update.
    if end <= 154 or end > LAST or len(norms) != end:
        raise ValueError("outside reviewed interval")
    crossing = clipped(norms, end) and not clipped(norms[:-1], end - 1)
    return crossing or norms[-1] > 21.31 or median(norms[-20:]) > 4.66


def worker(rank, phase, parent, stop, spec, prior_spec=None):
    guard()
    g, m, schedule = plan()
    dev = torch.device("cuda", rank)
    torch.cuda.set_device(dev)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)
    dist.init_process_group(
        "nccl", init_method=(DEST / phase).as_uri(), world_size=WORLD, rank=rank, device_id=dev
    )
    try:
        data = np.memmap(STORE / "dense.bin", mode="r", dtype="<u2")
        labels = np.memmap(STORE / "sft.bin", mode="r", dtype="<u2")
        base = Demonstrator().to(dev)
        opt = optimizer(base)
        begin = 0
        prev = None
        images = {}
        norms = []
        if parent:
            state, images, prev = read_image(parent, prior_spec or spec, g, schedule)
            begin = state["step"]
            base.load_state_dict(state["model"])
            opt.load_state_dict(state["optimizer"])
            torch.set_rng_state(state["cpu_rng"])
            torch.cuda.set_rng_state(state["cuda_rng"], dev)
            norms = state["norms"]
            del state
        if prior_spec and (begin != 154 or parent != "pause" or phase != "completed" or stop != LAST):
            raise ValueError("wrong continuation")
        if not begin < stop <= LAST:
            raise ValueError("stage")
        limit = torch.cuda.get_device_properties(dev).total_memory * 0.85
        for step in range(begin, stop):
            guard()
            if step == DENSE:
                opt = optimizer(base)
            lr = rate(step, DENSE, 20, 3e-4) if step < DENSE else rate(step - DENSE, SFT, 24, 3e-5)
            for group in opt.param_groups:
                group["lr"] = lr
            opt.zero_grad(set_to_none=True)
            loss_total = torch.zeros((), dtype=torch.float64, device=dev)
            start = time.monotonic()
            for x, y, n in batches(step, rank, dev, data, labels, schedule, m["controls"]):
                with torch.autocast("cuda", torch.bfloat16):
                    logits = base(x)
                    loss = fn.cross_entropy(logits.flatten(0, 1), y.flatten(), reduction="sum")
                loss_total += loss.detach().double() / n
                (loss * (WORLD / n)).backward()
                del logits, loss
            dist.all_reduce(loss_total)
            if not math.isfinite(float(loss_total)):
                raise ValueError("loss")
            ordered_mean(base, WORLD)
            norm = float(nn.utils.clip_grad_norm_(base.parameters(), 1.0, error_if_nonfinite=True))
            norms.append(norm)
            opt.step()
            # Fail before publishing if a parameter or AdamW slot is nonfinite.
            values = [*base.parameters(), *(v for state in opt.state.values() for v in state.values())]
            with torch.no_grad():
                finite = torch.isfinite(torch.stack(torch._foreach_norm(values, float("inf")))).all()
            peak = torch.tensor(
                [torch.cuda.max_memory_allocated(), torch.cuda.max_memory_reserved()], device=dev
            )
            dist.all_reduce(peak, op=dist.ReduceOp.MAX)
            if not bool(finite) or int(peak[1]) > limit:
                raise ValueError("state or memory")
            end = step + 1
            pause = review_alarm(norms, end) if prior_spec else clipped(norms, end)
            if rank == 0:
                print(
                    json.dumps(
                        dict(
                            phase=phase,
                            step=end,
                            loss=float(loss_total),
                            norm=norm,
                            lr=lr,
                            seconds=time.monotonic() - start,
                            peak=peak.tolist(),
                            pause=pause,
                            clip_window=clipped(norms, end),
                        )
                    ),
                    flush=True,
                )
            if end == stop or end in (DENSE, DENSE + 100) or pause:
                dist.barrier(device_ids=[rank])
                if rank == 0:
                    name = (
                        ("alarm" if prior_spec else "pause")
                        if pause
                        else phase if end == stop else "step" + str(end)
                    )
                    prev = save(name, spec, end, g, schedule, prev, images, base, opt, norms)
                dist.barrier(device_ids=[rank])
            if pause:
                break
    finally:
        dist.destroy_process_group()


def run():
    guard()
    spec = specification()
    DEST.mkdir(mode=0o700)
    write(DEST / "spec.json", spec)
    print(json.dumps(dict(spec=spec)), flush=True)
    for phase, parent, end in [
        ("reference", None, 16),
        ("cut", None, 8),
        ("restart", "cut", 16),
        ("final", "restart", LAST),
    ]:
        guard()
        mp.spawn(worker, args=(phase, parent, end, spec), nprocs=WORLD)
        if phase == "restart":
            compare(DEST / "reference.pt", DEST / "restart.pt")
            print(json.dumps(dict(preflight="exact")), flush=True)
    print(json.dumps(dict(outcome="review" if (DEST / "pause.pt").exists() else "finished")), flush=True)


def continuation():
    guard()
    spec = specification()
    old = json.loads((DEST / "spec.json").read_bytes())
    review = Path("reports/track_d2/demo/clip_review.json")
    signed = json.loads(Path("reports/track_d2/demo/pause.json").read_bytes())
    if (
        old != signed["spec"]
        or old["git"] != "8d15d0b875a093cbf4b7ddc1dcac39d1960890de8bd721bc4aa51f1bbd9331b2"
        or sha(DEST / "pause.pt") != "2b8b1df9676148a7b413256323441a44fe8a72dbdae8cd36c80c92722b858899"
        or sha(DEST / "pause.rights.json")
        != "fd743df305c99bb74f0f7be73e282e3bb787dcbc545de752333f30affe43852d"
        or sha(ROOT / "demo29.log") != signed["raw_log_sha256"]
        or not signed["all_finite"]
        or sha(review) != "c5830d43fec6cb6f661b36589dab15756aa2ebf23568274b7d28b58bb0e2f869"
    ):
        raise ValueError("reviewed parent or decision drift")
    if {**spec, "software": old["software"], "git": old["git"]} != old:
        raise ValueError("training specification drift")
    spec.update(review=sha(review), original=old["git"])
    write(DEST / "reviewed.json", spec)
    print(json.dumps(dict(continuation=spec)), flush=True)
    mp.spawn(worker, args=("completed", "pause", LAST, spec, old), nprocs=WORLD)
    print(json.dumps(dict(outcome="review" if (DEST / "alarm.pt").exists() else "finished")), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["reviewed"]:
        continuation()
    elif not sys.argv[1:]:
        run()
    else:
        raise ValueError("unknown invocation")
