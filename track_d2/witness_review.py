"""Recursively verify evidence for the pinned declaration witnesses, without historical execution."""

from collections import Counter
import json
from pathlib import Path
import re
import sys

from .corpus import sha
from .frontier import W, digest
from .night import OUT, active
from .release_audit import assessment, LICENSE, write
from .origin_screen import signals
from .witness import history, blobs, inventory, span, ARCHIVE, REV, CREDITS, REGISTER, RELEASES

HISTORY = "da88b00722b06dec6efa0cb8c715565cb62e42d830d31c26629a36d890999a2a"
MORE = {
    "9589f10311544fc76f6fa227f6ab3214ec267840",
    "f41fd0fd6c910cabd20305d120add9e16d44c70b",
    "f68433175a06e4ff891d592dd601564ce0fe7124",
}
OTHER = re.compile(
    r"(?i)\bcursor\s+agent\b|\blanguage models\b|\bassisted[- ]by\b|\bclaudecode\b|\bmachine learning\b"
)


def strict_history():
    revs, pos, floor = history()
    for name in ("credit_all", "credit_repeat"):
        root = OUT / name
        if (
            sha(root / "receipt.json") != HISTORY
            or sha(root / "paths.json")
            != json.loads((root / "receipt.json").read_bytes())["mapping"]
            or sha(root / "hits.json") != CREDITS
        ):
            raise ValueError("history changed")
    changes = json.loads((OUT / "credit_all/paths.json").read_bytes())
    for h in MORE:
        for path in changes[h]:
            floor[path] = max(floor.get(path, -1), pos[h])
    return revs, pos, floor


def offsets(s):
    # Identify top-level line starts outside comments. Stop at an ambiguous
    # quotation rather than misread comment markers in a string as code.
    starts = set()
    depth = 0
    i = 0
    while i < len(s):
        if not depth and (not i or s[i - 1] == "\n"):
            starts.add(i)
        pair = s[i : i + 2]
        if pair == "/-":
            depth += 1
            i += 2
        elif depth:
            if pair == "-/":
                depth -= 1
                i += 2
            else:
                i += 1
        elif pair == "--":
            i = s.find("\n", i)
            if i < 0:
                break
        elif pair == "-/" or s[i] in '"«»':
            break
        else:
            i += 1
    return starts


def selected(paths, rev, queries):
    root = W / "runtime/.git" if rev == REV else ARCHIVE
    found = {}
    count = Counter()
    for p, oid, s in blobs(root, rev, paths):
        count["present"] += 1
        grade, reason, header = assessment(s)
        if grade != "GREEN":
            count[reason] += 1
            continue
        if signals(s) or OTHER.search(s):
            count["attribution"] += 1
            continue
        starts = offsets(s)
        spans = {}
        data = s.encode()
        for u, (kind, text, split) in queries[p].items():
            where = span(s, text)
            if not where or s.index(text) not in starts:
                continue
            a, b = where
            if digest(data[a:b].decode()) != u or not 0 < split <= b - a:
                raise ValueError("source mismatch")
            spans[u] = [kind, a, b, split]
            count[kind] += 1
        if spans:
            found[p] = dict(
                oid=oid,
                source_sha256=digest(s),
                spans=spans,
                revision=rev,
                notice=header,
                license=LICENSE,
            )
    return dict(attempted=len(paths), matched=len(found), results=count), found


def main(label):
    active()
    if label not in ("historical_a", "historical_b"):
        raise ValueError("label")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    revs, pos, floor = strict_history()
    queries = inventory()
    if set(floor) - queries.keys():
        raise ValueError("unexpected path")
    results = {}
    allowed = {}
    counts = Counter()
    for name, rev in [("pinned", REV), *reversed(list(revs.items()))]:
        paths = {
            p
            for p in queries
            if p not in allowed and pos[rev] > floor.get(p, -1) and (p in floor) == (rev != REV)
        }
        if not paths:
            continue
        status, proven = selected(paths, rev, queries)
        results[name] = status
        allowed.update(proven)
        for r in proven.values():
            counts.update(v[0] for v in r["spans"].values())
        print(name, status, flush=True)
    obj = dict(
        code=sha(Path(__file__)),
        lookup=sha(Path(__file__).with_name("witness.py")),
        history=HISTORY,
        additional=sorted(MORE),
        revisions=RELEASES,
        scope=REGISTER,
        files=len(allowed),
        flagged=len(floor),
        by_revision=results,
        counts=counts,
        parents=sum(counts.values()),
        evidence=write(dest / "audit.json", allowed),
        status="AUDIT_ONLY",
        uses=[],
    )
    write(dest / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
