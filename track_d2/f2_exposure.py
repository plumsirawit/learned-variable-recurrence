"""CPU-only census in prediction order. Exclude controls and field boundaries."""

from collections import Counter
import json

from .f2_overlap import coverage
from .f2_pack import validate
from .frontier import check
from .rehearse import GLOBAL, STORE


def census():
    check()
    meta = validate()
    stream = (STORE / "dense.bin").read_bytes()
    cuts = [i * GLOBAL for i in (98, 196, 294, 393)]
    separator = meta["controls"]["response"].to_bytes(2, "little")
    seen, roots, direct = set(), set(), set()
    counts = Counter()
    history = []
    # Recount each prefix independently so a later window cannot earn earlier credit.
    for cut in cuts:
        seen.clear()
        roots.clear()
        direct.clear()
        counts.clear()
        with (STORE / "dense.idx").open() as f:
            for j, line in enumerate(f):
                if j % 4096 == 0:
                    check()
                _, kind, uid, start, size = line.split()
                start = int(start)
                if start > cut:
                    break
                end = start + int(size) - 1
                fields = [(start, end)]
                if kind == "state":
                    mid = next(
                        i for i in range(start + 1, end) if stream[2 * i : 2 * i + 2] == separator
                    )
                    fields = [(start + 1, mid), (mid + 1, end)]
                for a, b in fields:
                    raw = stream[2 * max(1, a) : 2 * min(cut + 1, b)]
                    if not raw:
                        continue
                    n = len(raw) // 2
                    counts["content"] += n
                    counts["recurring"] += coverage(raw, seen)
                    if kind != "definition":
                        roots.add(uid)
                    if kind in ("source", "definition"):
                        counts["direct_positions"] += n
                    if kind == "source" and end <= cut and start > 0:
                        direct.add(uid)
        history.append(
            dict(
                predictions=cut,
                **counts,
                theorem_parents=len(roots),
                complete_theorems=len(direct),
                distinct_32=len(seen),
            )
        )
    if len(stream) // 2 != meta["dense_positions"] or len(stream) // 2 - 1 - cuts[-1] >= GLOBAL:
        raise ValueError("pack length changed")
    return dict(
        manifest=meta["files"]["dense.bin"],
        prefixes=history,
        scenarios={
            str(n): dict(
                predictions_per_parameter=cuts[-1] / n,
                passes_for_one_position_per_parameter=n / cuts[-1],
                additional_positions_at_one=max(0, n - cuts[-1]),
            )
            for n in (46_000_000, 126_642_432, 1_000_000_000)
        },
    )


if __name__ == "__main__":
    print(json.dumps(census(), indent=2))
