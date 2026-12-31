"""Count distinct observed goals per exact action span without assigning model roles."""

from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import sys
import tarfile

from . import span_readback as r
from .span_census import check, digest, immutable, REPORTS, require, reserve


def audit():
    tree = r.d.inventory()
    paths = sorted(tree, key=lambda p: sha256(("pc-span-v1/" + p).encode()).digest())
    old = r.indexes("span_census", "span-index", r.cmd.PRIOR)
    new = r.indexes("command_spans", "command-index", r.LAST)
    data, sums = r.d.archive()
    hashes = {k: h for h, k in (s.split("  ", 1) for s in sums.decode().splitlines())}
    stats = Counter()
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for (start, key, a), (j, _, b) in zip(old, new, strict=True):
            batch = paths[start : start + 128]
            require(
                start == j == a["begin"]
                and b["parent"] == key
                and a["paths"] == digest(batch)
            )
            for path, (blob, trace, first), second in zip(
                batch, a["members"], b["bindings"], strict=True
            ):
                name = "traces/" + path.replace("/", "__") + ".json.gz"
                require(tree[path][1] == blob and hashes[name] == trace)
                spans = defaultdict(list)
                for i, group, off, end, lo, hi, _, exact in first:
                    if group == "preliminary" and exact:
                        spans[off, end].append((i, lo, hi))
                for i, off, end, lo, hi, kind, _ in second:
                    require(kind in (2, 3))
                    spans[off, end].append((i, lo, hi))
                stats.update(
                    modules=1,
                    spans=len(spans),
                    occurrences=sum(map(len, spans.values())),
                )
                repeated = [(k, v) for k, v in spans.items() if len(v) > 1]
                if not repeated:
                    continue
                raw = tar.extractfile(name).read()
                require(sha256(raw).hexdigest() == trace)
                doc = json.loads(gzip.decompress(raw))
                require(doc["file"] == path and not doc["errors"])
                stats["modules_with_repeats"] += 1
                for (off, end), members in repeated:
                    require(len(set(i for i, _, _ in members)) == len(members))
                    require(len({(lo, hi) for _, lo, hi in members}) == 1)
                    rows = [doc["tactics"][i] for i, _, _ in members]
                    require(
                        len({row["tactic"] for row in rows}) == 1
                        and len(rows[0]["tactic"].encode()) == end - off
                    )
                    n = len({row["goals"] for row in rows})
                    stats.update(
                        repeated_spans=1,
                        repeated_occurrences=len(rows),
                        distinct_local_goals=n,
                        single_goal_spans=int(n == 1),
                        multi_goal_spans=int(n > 1),
                        duplicate_occurrences=len(rows) - n,
                        extra_goal_contexts=n - 1,
                    )
                    stats["max_multiplicity"] = max(
                        stats["max_multiplicity"], len(rows)
                    )
    check()
    require(
        (stats["modules"], stats["occurrences"], stats["spans"])
        == (8743, 329274, 316803)
    )
    require(stats["extra_goal_contexts"] + stats["duplicate_occurrences"] == 12471)
    return dict(
        original=r.cmd.PRIOR,
        commands=r.LAST,
        counts=stats,
        implementation=r.f.sha(Path(__file__)),
        grants=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    file = REPORTS / "programme_c" / ("span_repeats" + label + ".json")
    require(not file.exists())
    with reserve("pc_spanrepeats", 95, 1):
        check(95)
        immutable(file, (json.dumps(audit(), indent=2, sort_keys=True) + "\n").encode())
