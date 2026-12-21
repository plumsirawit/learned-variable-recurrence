"""Three independent CPU loaders, full coverage tail and digest-bound restart rehearsal."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import torch

from . import f2_pack, policy_v4, rehearse, response_balance
from .corpus import sha
from .night import OUT, active
from .policy_v4 import PACK, SOURCES, PACK_PIN, verify_pack
from .release import stamp, encode
from .release_audit import write

WORLD, BLOCK, MICRO, WIDTH = 3, 98304, 8192, 2048
STORE = PACK / "packed"
CUTS = [14, 15, 62, 110]


def dense(data, step, rank, pad):
    """Adjacent (x,y) pairs with the same rank assignment as the original full blocks."""
    start = step * BLOCK
    stop = min(len(data) - 1, start + BLOCK)
    if not 0 <= rank < WORLD or not 0 <= start < stop:
        raise ValueError("bounds")
    for base in range(start, stop, WORLD * MICRO):
        first = min(base + rank * MICRO, stop)
        size = min(MICRO, stop - first)
        x = torch.full((MICRO,), pad, dtype=torch.long)
        y = torch.full_like(x, -100)
        z = torch.from_numpy(data[first : first + size + 1].astype(np.int64))
        x[:size], y[:size] = z[:-1], z[1:]
        yield first, size, x.view(-1, WIDTH), y.view(-1, WIDTH), stop - start


def supervised(data, step, rank, controls):
    rows = step[rank]
    seq = [data[p : p + n + 1].tolist() for _, p, n, _ in rows]
    x, y = rehearse.supervise(seq, f2_pack.length(rows), controls)
    if x.numel() > MICRO or (y != -100).sum(1).tolist() != [r[3] for r in rows]:
        raise ValueError("rank mask")
    return x, y, sum(map(response_balance.labels, step))


def plan():
    active()
    _, m = verify_pack(SOURCES, PACK)
    schedule = json.loads((STORE / "schedule.json").read_bytes())
    steps = response_balance.per_rank(schedule)
    original = Counter(tuple(r) for b in schedule for r in b)
    current = Counter(tuple(r) for s in steps for b in s for r in b)
    n = m["dense_positions"] - 1
    losses = [min(BLOCK, n - start) for start in range(0, n, BLOCK)]
    sft = [sum(map(response_balance.labels, s)) for s in steps]
    if (
        n != 1400051
        or (len(losses), len(sft), sum(sft)) != (15, 95, 323244)
        or len({r[0] for r in original}) != 9087
        or sum(original.values()) != 9087
        or current != original
        or any(len(s) != WORLD for s in steps)
        or rehearse.WORLD != WORLD
        or rehearse.GLOBAL != BLOCK
    ):
        raise ValueError("population")
    code = [
        sha(Path(path))
        for path in (
            __file__,
            policy_v4.__file__,
            response_balance.__file__,
            rehearse.__file__,
            f2_pack.__file__,
        )
    ]
    spec = dict(
        pack=PACK_PIN,
        rights=m["rights"],
        tokenizer=m["tokenizer"],
        code=code,
        world=WORLD,
        width=WIDTH,
        block=BLOCK,
        micro=MICRO,
        order=stamp(steps),
        dense=losses,
        sft=sft,
        uses=[],
        release_approved=False,
        weights=False,
    )
    return spec, steps, m["controls"]


def cursor(spec, step):
    d, s = spec["dense"], spec["sft"]
    if type(step) != int or not 0 <= step <= len(d) + len(s):
        raise ValueError("step")
    i = max(0, step - len(d))
    return dict(completed=step, dense=sum(d[:step]), supervised=i, labels=sum(s[:i]))


def receipt(spec, step, history):
    if len(history) != WORLD or any(len(h) != step for h in history):
        raise ValueError("rank sync")
    return dict(plan=stamp(spec), cursor=cursor(spec, step), chains=[stamp(h) for h in history])


def restore(obj, pin, spec, start, rank):
    if (
        stamp(obj) != pin
        or obj["plan"] != stamp(spec)
        or obj["cursor"] != cursor(spec, start)
        or len(obj["chains"]) != WORLD
        or not 0 <= rank < WORLD
    ):
        raise ValueError("restart")
    return obj["chains"][rank]


def fingerprint(x, y):
    return sha256(x.numpy().tobytes() + y.numpy().tobytes()).hexdigest()


def worker(root, rank, start, stop, pin):
    torch.set_num_threads(1)
    spec, steps, c = plan()
    state = json.loads((root / f"cursor-{start}.json").read_bytes())
    chain = restore(state, pin, spec, start, rank)
    if not start < stop <= CUTS[-1] or stop not in CUTS:
        raise ValueError("segment")
    raw = np.memmap(STORE / "dense.bin", dtype="<u2", mode="r")
    sft = np.memmap(STORE / "sft.bin", dtype="<u2", mode="r")
    if len(raw) != sum(spec["dense"]) + 1:
        raise ValueError("stream length")
    produced = []
    for i in range(start, stop):
        active()
        hashes = []
        count = 0
        positions = 0
        spans = []
        if i < len(spec["dense"]):
            for first, size, x, y, total in dense(raw, i, rank, c["pad"]):
                spans.append([first, size])
                if int((y != -100).sum()) != size or torch.any(x.flatten()[size:] != c["pad"]):
                    raise ValueError("padding")
                hashes.append(fingerprint(x, y))
                count += size
                positions += x.numel()
        else:
            x, y, total = supervised(sft, steps[i - len(spec["dense"])], rank, c)
            hashes.append(fingerprint(x, y))
            count = int((y != -100).sum())
            positions = x.numel()
        produced.append(
            dict(
                step=i,
                rank=rank,
                targets=count,
                positions=positions,
                total=total,
                spans=spans,
                tensors=hashes,
            )
        )
    print(json.dumps(dict(restart=chain, rows=produced)))


def execute(root, start, stop, pin):
    def run(rank):
        p = subprocess.run(
            [
                sys.executable,
                "-m",
                "track_d2.data_recovery",
                root.name,
                str(rank),
                str(start),
                str(stop),
                pin,
            ],
            stdout=subprocess.PIPE,
            timeout=150,
            check=True,
        )
        return json.loads(p.stdout)

    with ThreadPoolExecutor(WORLD) as pool:
        return list(pool.map(run, range(WORLD)))


def compare(spec, hist):
    goals = spec["dense"] + spec["sft"]
    pos = 0
    for i, group in enumerate(zip(*hist, strict=True)):
        if sum(r["targets"] for r in group) != goals[i] or any(
            r["total"] != goals[i] or r["step"] != i or r["rank"] != k for k, r in enumerate(group)
        ):
            raise ValueError("global denominator")
        if i < len(spec["dense"]):
            for first, size in sorted(s for r in group for s in r["spans"]):
                if first != pos or not 0 <= size <= MICRO:
                    raise ValueError("coverage")
                pos += size
        elif any(r["spans"] for r in group):
            raise ValueError("phase")
    if pos != sum(spec["dense"]) or len(hist) != WORLD or len(hist[0]) != len(goals):
        raise ValueError("incomplete")


def negative(state, spec):
    pin = stamp(state)
    step = state["cursor"]["completed"]
    cases = [
        (state, "0" * 64, spec, step),
        (state, pin, dict(spec, order="wrong"), step),
        (state, pin, dict(spec, rights="revoked"), step),
        (state, pin, spec, step - 1),
        (dict(state, chains=state["chains"][::-1]), pin, spec, step),
    ]
    for field in state["cursor"]:
        obj = dict(state, cursor=dict(state["cursor"]))
        obj["cursor"][field] += 1
        cases.append((obj, stamp(obj), spec, step))
    for args in cases:
        try:
            restore(*args, 0)
        except ValueError:
            continue
        raise ValueError("negative accepted")
    return len(cases)


def main():
    spec, _, _ = plan()
    root = OUT / "data_recovery"
    root.mkdir(mode=0o700)
    write(root / "spec.json", spec)
    history = [[] for _ in range(WORLD)]
    state = receipt(spec, 0, history)
    write(root / "cursor-0.json", state)
    ref = execute(root, 0, CUTS[-1], stamp(state))
    if any(r["restart"] != stamp([]) for r in ref):
        raise ValueError("initial")
    ref = [r["rows"] for r in ref]
    compare(spec, ref)
    receipts = {}
    start = 0
    blocked = 0
    for stop in CUTS:
        active()
        rows = execute(root, start, stop, stamp(state))
        for k, r in enumerate(rows):
            if r["restart"] != stamp(history[k]) or r["rows"] != ref[k][start:stop]:
                raise ValueError("mismatch")
            history[k].extend(r["rows"])
        state = receipt(spec, stop, history)
        blocked += negative(state, spec)
        receipts[str(stop)] = write(root / f"cursor-{stop}.json", state)
        start = stop
    compare(spec, history)
    if history != ref or plan()[0] != spec:
        raise ValueError("drift")
    write(root / "rank_history.json", history)
    result = dict(
        pack=spec["pack"],
        spec=stamp(spec),
        history=stamp(history),
        processes=WORLD * (1 + len(CUTS)),
        cuts=CUTS,
        restarts=len(CUTS) - 1,
        receipts=receipts,
        negative=blocked,
        cursor=state["cursor"],
        tail=[r[len(spec["dense"]) - 1]["targets"] for r in history],
        sft_positions=sum(r["positions"] for h in history for r in h[len(spec["dense"]) :]),
        weights=False,
        uses=[],
        release_approved=False,
    )
    write(root / "receipt.json", result)
    print(encode(result).decode())


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main()
    elif len(sys.argv) == 6 and sys.argv[1] == "data_recovery":
        worker(OUT / sys.argv[1], *map(int, sys.argv[2:5]), sys.argv[5])
    else:
        raise SystemExit("arguments")
