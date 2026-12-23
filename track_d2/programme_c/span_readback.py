"""Independent readback and cost projection of syntax candidates. No model roles."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import sys
import tarfile

from .span_census import (
    digest,
    WORK,
    check,
    REPORTS,
    immutable,
    private,
    require,
    reserve,
)
from . import command_spans as cmd, trace_delivery as d, full_tree as f, sampler
from .estimate import estimate

LAST = "bef82e8172fa1901e8f43b84aa7f21057222a0a6d23e2f80ea879529064d208a"


def indexes(stem, folder, expected):
    path = REPORTS / ("programme_c/" + stem + "1.json")
    require(f.sha(path) == expected)
    receipt = json.loads(path.read_bytes())
    require(
        receipt["finished"] and receipt["complete"] == 8743 and receipt["grants"] == 0
    )
    base = private(WORK / (folder + "-" + receipt["engine"]))
    hashes = [private(base / str(n)).read_text() for n in range(0, 8743, 128)]
    require(digest(hashes) == receipt["commitment"])
    for i, h in enumerate(hashes):
        check()
        row = json.loads(private(base / h).read_bytes())
        require(
            digest(row) == h and row["engine"] == receipt["engine"] and not row["uses"]
        )
        yield i * 128, h, row


def measure():
    tree = d.inventory()
    paths = sorted(tree, key=lambda p: sha256(("pc-span-v1/" + p).encode()).digest())
    old = indexes("span_census", "span-index", cmd.PRIOR)
    new = indexes("command_spans", "command-index", LAST)
    data, sums = d.archive()
    hashes = {k: h for h, k in (s.split("  ", 1) for s in sums.decode().splitlines())}
    stats = Counter()
    pairs = []
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for (start, h, a), (j, _, b) in zip(old, new, strict=True):
            batch = paths[start : start + 128]
            require(
                start == j == a["begin"]
                and b["parent"] == h
                and a["paths"] == digest(batch)
            )
            for path, (blob, trace, first), second in zip(
                batch, a["members"], b["bindings"], strict=True
            ):
                name = "traces/" + path.replace("/", "__") + ".json.gz"
                require(tree[path][1] == blob and hashes[name] == trace)
                raw = tar.extractfile(name).read()
                require(sha256(raw).hexdigest() == trace)
                doc = json.loads(gzip.decompress(raw))
                require(doc["file"] == path)
                selected = [
                    (i, off, end, lo, hi, 1, e)
                    for i, g, off, end, lo, hi, e, exact in first
                    if g == "preliminary" and exact
                ]
                selected.extend(map(tuple, second))
                require(not doc["errors"] or not selected)
                seen = set()
                spans = set()
                parents = set()
                for i, off, end, lo, hi, kind, errors in sorted(selected):
                    require(
                        i not in seen and lo <= off < end <= hi and kind in (1, 2, 3)
                    )
                    seen.add(i)
                    spans.add((off, end))
                    parents.add((lo, hi))
                    row = doc["tactics"][i]
                    tactic = row["tactic"]
                    require(len(tactic.encode()) == end - off)
                    target = f.clean(tactic)
                    require(
                        target and f.formal(target.strip()) and f.goal(row["goals"])
                    )
                    pairs.append((row["goals"], target.strip()))
                    stats.update(
                        exact=1,
                        clean_file=int(not errors),
                        render_changed=int(tactic != target.strip()),
                    )
                stats.update(
                    modules=1,
                    represented=int(bool(seen)),
                    distinct_spans=len(spans),
                    parent_commands=len(parents),
                )
            print("verified", start + len(batch), flush=True)
    require(stats["modules"] == 8743 and len(pairs) == 329274)
    check()
    distinct = set(pairs)
    stats.update(
        distinct_pairs=len(distinct),
        distinct_goals=len({g for g, t in distinct}),
        distinct_actions=len({t for g, t in distinct}),
        answer_characters=sum(len(t) for g, t in pairs),
        eos=len(pairs),
        payload_bytes=sum(len((g + t).encode()) for g, t in pairs),
        unique_characters=sum(len(g) + len(t) for g, t in distinct),
    )
    profile = sampler.measure(pairs)
    sizes = [v["micro8"] for v in profile["seeds"].values()]
    estimate_doc = estimate(len(pairs), max(sizes) / (4 * len(pairs)))
    fit = {
        v["stage"]: [v["fit_gpu_h"], v["fit_wall_h"]["3"]]
        for v in estimate_doc["scenarios"]
        if v["expansions"] == 8 and v["fits"] in (6, 10, 12)
    }
    check()
    return dict(
        counts=stats,
        order="pc-span-v1 path order, trace ordinal",
        profile=profile,
        fit_cost_gpu_h_and_wall_3=fit,
        previous=cmd.PRIOR,
        commands=LAST,
        implementation=f.sha(Path(__file__)),
        grants=0,
        uses=[],
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    file = REPORTS / "programme_c" / ("span_readback" + label + ".json")
    require(not file.exists())
    with reserve("pc_spanread", 205, 2):
        check(205)
        immutable(
            file, (json.dumps(measure(), sort_keys=True, indent=2) + "\n").encode()
        )
