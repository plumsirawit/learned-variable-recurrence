"""Count unique matched diagnostic strings via the pinned ordinary action archive.
No row export, model use, family assignment or admissions.
"""

from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import gzip, json, sys, tarfile

from . import range_union as u, sampler, trace_delivery as d
from .range_union import OUT, check, digest, immutable, require, reserve, s


def measure(parent, expected):
    check()
    raw = parent.read_bytes()
    require(sha256(raw).hexdigest() == expected)
    doc = json.loads(raw)
    wanted = set()
    require(u.union(doc["parents"], collect=wanted) == doc)
    require(len(wanted) == doc["distinct_literal_pairs"])
    data, sums = d.archive()
    files = {
        k: h for h, k in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    found = {}
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        require(len(files) == len(tar.getmembers()) == 8743)
        for i, member in enumerate(tar):
            if i % 32 == 0:
                check()
            packed = tar.extractfile(member).read()
            require(sha256(packed).hexdigest() == files.pop(member.name))
            item = json.loads(gzip.decompress(packed))
            require(
                "traces/" + item["file"].replace("/", "__") + ".json.gz" == member.name
            )
            if item["errors"]:
                continue
            for row in item["tactics"]:
                g, t = row["goals"], row["tactic"]
                if len(t) > 192 or not g or not t:
                    continue
                h = digest([g, t])
                if h in wanted:
                    require(found.setdefault(h, (g, t)) == (g, t))
    require(not files and found.keys() == wanted)
    counts = Counter()
    pairs = set()
    for g, t in found.values():
        if not s.f.goal(g) or "\n\n" in g:
            counts["goal_hold"] += 1
        elif s.f.clean(t) != t or not s.f.formal(t.strip()):
            counts["tactic_hold"] += 1
        else:
            pairs.add((g, t.strip()))
    pairs = sorted(pairs)
    require(pairs)
    counts.update(
        literal=len(found),
        distinct=len(pairs),
        goals=len({g for g, t in pairs}),
        tactics=len({t for g, t in pairs}),
        multiple_goals=sum(g.count("⊢") > 1 for g, t in pairs),
        truncated=sum(len(g) > 1200 for g, t in pairs),
        chars=sum(len(g + t) for g, t in pairs),
        utf8=sum(len((g + t).encode()) for g, t in pairs),
        labels=sum(len(t) + 1 for g, t in pairs),
    )
    counts["strip_repeats"] = (
        len(found) - counts["goal_hold"] - counts["tactic_hold"] - len(pairs)
    )
    require(counts["strip_repeats"] >= 0)
    return dict(
        parent=expected,
        implementation=s.f.sha(Path(__file__)),
        archive=d.ARCHIVE,
        sampler=s.f.sha(Path(sampler.__file__)),
        counts=counts,
        hypothetical=sampler.measure(pairs),
        training=False,
        release=False,
        uses=[],
        grants=0,
    )


if __name__ == "__main__":
    label, source, pin = sys.argv[1:]
    require(label.isdigit() and source.isdigit())
    path = OUT / f"range_surface{label}.json"
    require(not path.exists())
    with reserve("pc_rangesurface", 95, 1):
        check(95)
        doc = measure(OUT / f"range_union{source}.json", pin)
        check()
        immutable(path, (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode())
