"""CPU-only counterfactual batching. No model, scoring, fitting or changed snapshots."""

from collections import Counter
from itertools import chain
import json
import numpy as np

from .corpus import sha
from .demo import plan, STORE, DENSE, SFT, WORLD, ROOT
from .f2_pack import length
from .f2_scan import REPORT
from .night import active
from .rehearse import supervise
from .release import stamp


def labels(block):
    return sum(r[3] for r in block)


def microblocks(schedule, cap=1200):
    # Split consecutive length-sorted rows into rank-balanced sub-batches.
    # The only ragged group is the final group of at most five rows.
    rows = sorted(chain.from_iterable(schedule), key=lambda r: (-r[2], stamp(r[0])))
    current = []
    for i in range(0, len(rows), WORLD):
        group = rows[i : i + WORLD]
        if len(group) < WORLD:
            if not current or len(current) < WORLD:
                raise ValueError("ragged")
            yield from ([current[:-WORLD]] if len(current) > WORLD else [])
            yield current[-WORLD:] + group
            return
        if current and (
            labels(current) + labels(group) > cap
            or length(current) * (len(current) + WORLD) > 3 * 4096
        ):
            yield current
            current = []
        current.extend(group)
    if current:
        yield current


def balance(schedule):
    parts = list(microblocks(schedule))
    key = lambda b: (-labels(b), stamp(b))
    bins = [[] for _ in schedule]
    cost = [0 for _ in bins]
    sums = [0 for _ in bins]
    for part in sorted(parts, key=key):
        j = min(range(len(bins)), key=lambda j: (sums[j], cost[j], j))
        bins[j].append(part)
        sums[j] += labels(part)
        cost[j] += len(part) * length(part)
    if not min(sums):
        raise ValueError("missing step")
    return sorted(bins, key=lambda b: stamp(["response-v1", b]))


def per_rank(schedule):
    # One contiguous, length-sorted microbatch per rank. Recompute the
    # remaining target after rounding and after every memory cap.
    rows = sorted(chain.from_iterable(schedule), key=lambda r: (r[2], stamp(r[0])))
    parts = []
    left = sum(map(labels, schedule))
    first = 0
    for count in range(len(schedule) * WORLD, 0, -1):
        end, used = first, 0
        while end < len(rows) - count + 1:
            r = rows[end]
            width = ((r[2] + 63) // 64) * 64
            if width * (end + 1 - first) > 8192 or (
                end > first and used + r[3] / 2 >= left / count
            ):
                break
            used += r[3]
            end += 1
        if first == end:
            raise ValueError("empty rank")
        parts.append(rows[first:end])
        left -= used
        first = end
    if first != len(rows) or left:
        raise ValueError("rank capacity")
    steps = []
    # Group by equal padded cost, then balance label counts locally.
    parts.sort(key=lambda p: (len(p) * length(p), stamp(p)))
    for i in range(0, len(parts), WORLD * 12):
        group = parts[i : i + WORLD * 12]
        bins = [[] for _ in range(len(group) // WORLD)]
        for part in sorted(group, key=lambda b: -labels(b)):
            b = min((x for x in bins if len(x) < WORLD), key=lambda x: sum(map(labels, x)))
            b.append(part)
        steps.extend(bins)
    return sorted(steps, key=lambda s: stamp(["rank-1", s]))


def summary(values):
    return dict(
        zip(
            ("min", "p10", "median", "p90", "max"),
            map(float, np.quantile(values, [0, 0.1, 0.5, 0.9, 1])),
            strict=True,
        )
    )


def ranks(raw):
    # Average ranks of ties, zero-based.
    _, inverse, counts = np.unique(raw, return_inverse=True, return_counts=True)
    return (counts.cumsum() - (counts + 1) / 2)[inverse]


def compare(steps, schedule, controls, packed, independent=False, *, expected_labels=712212):
    if len(steps) != len(schedule):
        raise ValueError("update count")
    census = Counter(map(tuple, chain.from_iterable(schedule)))
    pad = []
    total = []
    launches = []
    synchronous = 0
    for step in steps:
        active()
        used = 0
        work = [0] * WORLD
        positions = [0] * WORLD
        if independent and len(step) != WORLD:
            raise ValueError("rank count")
        for index, part in enumerate(step):
            width = length(part)
            if width > 4096 or (not independent and len(part) < WORLD):
                raise ValueError("local shape")
            used += width * len(part)
            for rank in [index] if independent else range(WORLD):
                local = part if independent else part[rank::WORLD]
                positions[rank] += len(local) * width
                batch = 8192 // width
                for i in range(0, len(local), batch):
                    rows = local[i : i + batch]
                    work[rank] += 1
                    seq = [packed[p : p + n + 1].tolist() for _, p, n, _ in rows]
                    x, y = supervise(seq, width, controls)
                    if x.numel() > 8192 or (y != -100).sum(1).tolist() != [r[3] for r in rows]:
                        raise ValueError("mask")
                    census.subtract(map(tuple, rows))
        synchronous += max(positions) * WORLD
        pad.append(used)
        launches.extend(work)
        total.append(sum(map(labels, step)))
    if any(census.values()) or sum(total) != expected_labels:
        raise ValueError("loss label census")
    return dict(
        order=stamp(steps),
        steps=len(steps),
        labels=summary(total),
        exposure_ratio=max(total) / min(total),
        padded_positions=sum(pad),
        synchronous_positions_proxy=synchronous,
        padded_positions_per_step=summary(pad),
        rank_microbatches=sum(launches),
        maximum_per_rank=max(launches),
    )


def report():
    active()
    _, m, schedule = plan()
    ref = json.loads((REPORT.parent / "demo/result.json").read_bytes())
    events = []
    for fname, key in [("demo29", "raw_log_sha256"), ("demo29_reviewed", "continuation_log")]:
        path = ROOT / (fname + ".log")
        if sha(path) != ref[key]:
            raise ValueError("wrong run")
        for line in path.read_text().splitlines():
            if line.startswith("{"):
                e = json.loads(line)
                if e.get("phase") in ("final", "completed") and e["step"] > DENSE:
                    events.append(e)
    if [r["step"] for r in events] != list(range(DENSE + 1, DENSE + SFT + 1)):
        raise ValueError("chronology")
    idx = {}
    for row in (STORE / "sft.idx").read_text().splitlines():
        i, k, u, p, n, l = row.split()
        idx[int(i)] = k
    features = dict(
        targets=[labels(b) for b in schedule],
        rows=[len(b) for b in schedule],
        mean_length=[sum(x[2] for x in b) / len(b) for b in schedule],
        segment_fraction=[
            sum(x[3] for x in b if idx[x[0]] == "segment") / labels(b) for b in schedule
        ],
        step=[e["step"] for e in events],
        train_loss=[e["loss"] for e in events],
        lr=[e["lr"] for e in events],
    )
    n = np.array([e["norm"] for e in events])

    def profile(sl):
        norms = n[sl]
        data = {k: v[sl] for k, v in features.items()}
        return dict(
            updates=len(norms),
            norm=summary(norms),
            multiplier=summary(np.minimum(1, 1 / norms)),
            clips=int((norms > 1).sum()),
            spearman_with_norm={
                k: float(np.corrcoef(ranks(v), ranks(norms))[0, 1])
                for k, v in data.items()
                if len(set(v)) > 1
            },
            quartiles_by_targets=[
                dict(
                    n=len(q),
                    targets=summary(np.array(data["targets"])[q]),
                    median_norm=float(np.median(norms[q])),
                    clips=int((norms[q] > 1).sum()),
                )
                for q in np.array_split(np.argsort(data["targets"], kind="stable"), 4)
            ],
        )

    proposed = balance(schedule)
    rank_plan = per_rank(schedule)
    if per_rank(schedule[::-1]) != rank_plan:
        raise ValueError("rank drift")
    if balance(schedule[::-1]) != proposed:
        raise ValueError("unstable")
    packed = np.memmap(STORE / "sft.bin", mode="r", dtype="<u2")

    def metrics(b):
        return compare(b, schedule, m["controls"], packed)

    return dict(
        source=ref["spec"]["manifest"],
        original=metrics([[b] for b in schedule]),
        split=metrics(proposed),
        rank_balanced=compare(rank_plan, schedule, m["controls"], packed, True),
        all=profile(slice(None)),
        postwarmup=profile(slice(24, None)),
        candidate_only=True,
        updates_executed=0,
        teacher=None,
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
