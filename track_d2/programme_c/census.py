"""Aggregate-only census. No labels, fitted vocabulary or grants leave this process."""
from collections import Counter
import gzip
import json
import random

from scripts.mathlib_dataset import split_of
from .. import screened_verify
from ..allowlist import MANIFEST as TRACE_PIN
from ..corpus import sha
from ..cpu_budget import require
from ..f2_data import formal, goal, compact
from ..f2_scan import F, read, clean
from ..frontier import digest, inputs, MANIFEST, ROOT, split, NAME
from ..frozen import BASE
from ..release import stamp
from .limits import check
from .sampler import measure


def stats(rows, seed=101, cap=1200):
    counts = Counter()
    for g, t in rows:
        counts.update(g)
        counts.update(t)
    vocab = {c for c, n in counts.items() if n >= 20}
    lengths = []
    total = Counter()
    for g, t in rows:
        x = g[-cap:]
        lengths.append(len(x) + len(t) + 2)
        total.update(dict(payload_bytes=len((g + t).encode()), raw_chars=len(g + t),
                          truncated_goals=int(len(x) != len(g)), removed=len(g) - len(x),
                          goal_chars=len(x), tactic_chars=len(t), eos=1, sep=1,
                          goal_unk=sum(c not in vocab for c in x),
                          tactic_unk=sum(c not in vocab for c in t)))
    random.Random(seed).shuffle(lengths)
    padded = sum(len(b) * max(b) for i in range(0, len(lengths), 64) if (b := lengths[i:i+64]))
    windowed = [x for i in range(0, len(lengths), 1024) for x in sorted(lengths[i:i+1024])]
    grouped = sum(len(b) * max(b) for i in range(0, len(windowed), 64) if (b := windowed[i:i+64]))
    ordered = [x for i in range(0, len(lengths), 64) for x in sorted(lengths[i:i+64])]
    cost = {str(m): sum(len(b)*max(b) for i in range(0,len(ordered),m)
                        if (b := ordered[i:i+m])) for m in (4,8,16,32,64)}
    return dict(total, fixed_batch_padded=cost, window1024_padded=grouped, pairs=len(rows), goals=len({g for g, _ in rows}), tactics=len({t for _, t in rows}),
                distinct_pairs=len(set(rows)), vocab_including_controls=4+len(vocab),
                nonpadding=sum(lengths), padded=padded, pad_only=padded-sum(lengths), shuffle_seed=seed)


def inventory():
    """Count only approved training traces before any candidate assignment."""
    result = {}
    for i, (path, _, expected) in enumerate(inputs(MANIFEST)):
        if i % 32 == 0:
            check()
        require(split_of(path) == "train")
        group = split(path)
        if group == "hold":
            continue
        loc = ROOT / "traces" / (path.replace("/", "__") + ".json.gz")
        require(sha(loc) == expected)
        data = json.loads(gzip.decompress(loc.read_bytes()))
        require(data["file"] == path)
        c = result.setdefault(group, Counter())
        c["files"] += 1
        if data["errors"]:
            c["errors"] += 1
            continue
        c["steps"] += len(data["tactics"])
        c["length_ok"] += sum(bool(t["goals"].strip() and t["tactic"].strip() and
                                   len(t["tactic"]) <= 192) for t in data["tactics"])
    return result


def run():
    check()
    _, meta = screened_verify.confirm(BASE)
    with (BASE / "direct.jsonl").open("rb") as source:
        parents = {uid: (x, y) for k, uid, x, y in map(json.loads, source) if k == "whole"}
    pins = inputs(MANIFEST)
    counts, seen, families, rows, binding = Counter(), set(), set(), [], []
    for i, (path, oid, trace) in enumerate(pins):
        if i % 32 == 0:
            check()
        require(split_of(path) == "train")
        if split(path) != "sft":
            continue
        doc = read(F / "input" / f"{i:04}.json", pins)
        matching = {}
        for r in doc["decls"]:
            text = clean(r["head"] + r["body"])
            if text is None or (uid := digest(text)) not in parents:
                continue
            x, y = parents[uid]
            require(x + y == text)
            key = (r["line"], r["name"])
            require(key not in matching)
            matching[key] = (uid, x, y)
        if not matching:
            continue
        loc = ROOT / "traces" / (path.replace("/", "__") + ".json.gz")
        require(sha(loc) == trace)
        data = json.loads(gzip.decompress(loc.read_bytes()))
        require(not data["errors"] and data["file"] == path)
        counts["files"] += 1
        for j, step in enumerate(data["tactics"]):
            key = (step["decl_line"], step["decl"])
            if key not in matching:
                continue
            uid, x, y = matching[key]
            g, a = step["goals"], step["tactic"]
            counts["matched"] += 1
            if not g.strip() or not a.strip() or len(a) > 192:
                counts["science_filter"] += 1
                continue
            stripped = clean(a)
            if stripped is None:
                counts["ambiguous_or_unsafe"] += 1
                continue
            t = stripped.strip()
            if stripped != a:
                counts["comment_changed"] += 1
            if not goal(g) or not formal(t) or t not in y:
                counts["formal_or_span_hold"] += 1
                continue
            if stripped != a:
                counts["comment_changed_retained"] += 1
            seen.add(uid)
            families.add(compact(x[NAME.match(x).end(1):]))
            rows.append((g, t))
            binding.append([uid, oid, trace, j, stamp([g, t])])
    check()
    return dict(prefix_inventory=inventory(), counters=counts, trace_manifest=TRACE_PIN, parent_manifest=screened_verify.CURRENT,
                parent_records=meta["records"], binding=stamp(binding), possible_parents=len(parents),
                matched_declarations=len(seen), normalized_header_proxy=len(families),
                four_pass=measure(rows), occurrences=stats(rows), unique=stats(list(dict.fromkeys(rows))),
                reference768=stats(list(dict.fromkeys(rows)), cap=768), admitted=0)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
