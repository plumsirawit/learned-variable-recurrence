"""Independent source and trace checks for diagnostic grouping. No training assignments."""

from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import gzip, json, sys, tarfile, subprocess as sp
from . import range_parents as rp
from .range_union import (
    OUT,
    WORK,
    check,
    digest,
    require,
    private,
    reserve,
    immutable,
    s,
)

PIN = "d14f3ac9d3cfaa0aa78d3318ca568b0d0facc8457655db53881d66889e2ee14d"


def audit():
    check()
    path = OUT / "range_parents1.json"
    require(s.f.sha(path) == PIN)
    report = json.loads(path.read_bytes())
    require(report["implementation"] == s.f.sha(Path(rp.__file__)))
    root = private(WORK / ("diagnostic-parents-" + report["engine"]))
    record = json.loads(private(root / "index").read_bytes())
    require(digest(record) == report["index"] and record["counts"] == report["counts"])
    require(
        all(
            not d[k]
            for d in (report, record)
            for k in ["uses", "grants", "release", "training"]
        )
    )
    tree = s.d.inventory()
    data, sums = s.d.archive()
    hashes = {
        p: h for h, p in (line.split("  ", 1) for line in sums.decode().splitlines())
    }
    modules = {}
    for path, (oid, blob, _) in tree.items():
        member = "traces/" + path.replace("/", "__") + ".json.gz"
        modules[blob, hashes[member]] = path, oid, member
    require(len(modules) == 8743)
    counts, notices = Counter(), Counter()
    goals, pairs = defaultdict(set), defaultdict(set)
    groups = {}

    def find(k):
        while groups[k] != k:
            groups[k] = groups[groups[k]]
            k = groups[k]
        return k

    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar, sp.Popen(
        ["git", "--no-replace-objects", "-C", str(s.f.SOURCE), "cat-file", "--batch"],
        stdin=sp.PIPE,
        stdout=sp.PIPE,
    ) as git:
        files = {m.name: m for m in tar}
        require(files.keys() == hashes.keys())
        try:
            for part in record["parts"]:
                check()
                rows = json.loads(private(root / part).read_bytes())
                require(digest(rows) == part)
                for key, steps in rows:
                    path, oid, member = modules.pop(tuple(key))
                    packed = tar.extractfile(files[member]).read()
                    require(sha256(packed).hexdigest() == key[1])
                    trace = json.loads(gzip.decompress(packed))
                    require(not trace["errors"] and trace["file"] == path)
                    git.stdin.write((oid + "\n").encode())
                    git.stdin.flush()
                    obj, kind, size = git.stdout.readline().decode().split()
                    require(oid == obj and kind == "blob" and 0 < int(size) < 32 << 20)
                    raw = git.stdout.read(int(size))
                    require(
                        sha256(raw).hexdigest() == key[0]
                        and git.stdout.read(1) == b"\n"
                    )
                    counts["modules_with_matches"] += 1
                    head = raw[:4096].lower()
                    notices[
                        (
                            "explicit_apache"
                            if b"apache" in head and b"2.0" in head
                            else "needs_review"
                        )
                    ] += 1
                    blocks = defaultdict(list)
                    for coords, uid, k, h, start, n, step in steps:
                        i, l, end, name, v, z, lo, hi = coords
                        action = trace["tactics"][i]
                        g, t = action["goals"], action["tactic"]
                        require(raw[lo:hi] == t.encode() and digest([g, t]) == uid)
                        require(
                            raw[v : v + 2] == b":="
                            and raw[name:v].startswith(action["decl"].encode())
                        )
                        require(raw.count(b"\n", 0, name) + 1 == action["decl_line"])
                        require(
                            s.f.goal(g)
                            and "\n\n" not in g
                            and s.f.clean(t) == t
                            and s.f.formal(t.strip())
                            and len(t) <= 192
                        )
                        decl = digest([key, l, end])
                        groups.setdefault(decl, decl)
                        goals[digest(g)].add(decl)
                        pairs[uid].add(decl)
                        blocks[decl].append((step, n, start, lo, hi, z, k, h))
                        counts["steps"] += 1
                        counts[
                            (
                                "single"
                                if n == 1
                                else "closing" if step == n - 1 else "nonfinal"
                            )
                        ] += 1
                    for block in blocks.values():
                        block.sort()
                        a, n, start, _, _, z, k, h = block[0]
                        require(
                            len(block) == n
                            and block[0][3] == start
                            and block[-1][4] == z
                        )
                        require(
                            all(
                                (j, n, start, z, k, h) == (b[0], b[1], b[2], *b[5:])
                                for j, b in enumerate(block)
                            )
                        )
                        require(all(b[4] <= c[3] for b, c in zip(block, block[1:])))
        finally:
            git.stdin.close()
        require(git.wait() == 0)
    counts.update(
        goals=len(goals),
        pairs=len(pairs),
        declarations=len(groups),
        shared_goals=sum(len(v) > 1 for v in goals.values()),
        shared_pairs=sum(len(v) > 1 for v in pairs.values()),
    )
    require(counts == record["counts"])
    for members in goals.values():
        first = min(members)
        for decl in members:
            a, b = find(first), find(decl)
            groups[max(a, b)] = min(a, b)
    components = Counter(find(k) for k in groups)
    return dict(
        parent=PIN,
        implementation=s.f.sha(Path(__file__)),
        counts=counts,
        header_probe=notices,
        exact_goal_components=len(components),
        largest=max(components.values()),
        multi_declaration_components=sum(v > 1 for v in components.values()),
        uses=[],
        grants=0,
        training=False,
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    path = OUT / f"range_source{label}.json"
    require(label.isdigit() and not path.exists())
    with reserve("pc_rangesource", 120, 1):
        check(120)
        doc = audit()
        check()
        immutable(path, (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode())
