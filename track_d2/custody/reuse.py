"""H9 ordinary library reuse. Fixed external projections, no source or key access."""
from collections import Counter
from pathlib import Path
import json
import sys

if __package__:
    from .compare import dispositions, channel
    from .features import h, encode, finish, file_hash
else:
    sys.path.insert(0, "/app")
    from compare import dispositions, channel
    from features import h, encode, finish, file_hash

POLICY = "external-mathlib-reference/1"
PRIOR = "531dce6ecd6dd286a9b274dd481dd0fb5eb42d48fb1a0922e1ada74e1dc6edbd"
POSITIONS = "3994689120f6ba0e24d17db4af1fd95135cdeaa821174532d14c866e4cac56ed"


def check(ok):
    if not ok:
        raise ValueError("screening invariant")


def classify(row, tags, flags, hits):
    # Only the type index contains Mathlib declaration names. Slot zero is
    # the candidate declaration. No masking of type/surface similarity bits.
    own, *deps = row["names"]
    check(own and len(deps) == len(tags) and set(tags) <= set("SPB"))
    check(hits <= set(row["names"]) and bool(flags["type"] & 8) == bool(hits))
    check(not flags["surface"] & 8)
    target = flags.copy()
    if own not in hits:
        target["type"] &= ~8
    locations = {t for n, t in zip(deps, tags, strict=True) if n in hits}
    priority = locations == {"P"} and not (flags["surface"] | flags["type"]) & 7
    return target, priority


def prior_types():
    # Reconstruct the original selection's exclusion set in custody, including
    # every base type, even if it never received a grant.
    from h9 import load, checked
    root = Path("/prior")
    check(file_hash(root / "receipt.json") == PRIOR)
    prior = load(root, "receipt.json")
    seen = set()
    for i, tag in enumerate(["base", "init", "range"] + [f"additional{n}" for n in range(111)]):
        with checked(root, prior, tag + ".json") as f:
            chosen = json.load(f)
        d = root / str(i)
        check(file_hash(d / "comparison") == chosen["comparison"])
        c = load(d, "input")
        check(load(d, "comparison")["input"] == h(c))
        selected = {tuple(r) for r in chosen["rows"]}
        check(len(selected) == len(chosen["rows"]))
        with checked(d, c, "members") as f:
            for row in map(json.loads, f):
                ident = tuple(row[k] for k in ("handle", "binding", "family", "role"))
                if not i or ident in selected:
                    seen.add(row["type"][0])
                    selected.discard(ident)
        check(not selected)
    return seen


def main():
    from h9 import load, checked
    check(not any(Path(p).exists() for p in ("/key", "/offer", "/home", "/input", "/math.git")))
    check(file_hash("/positions") == POSITIONS)
    with open("/positions", "rb") as f:
        origins = {(u,b): tags for u,b,tags in map(json.loads, f)}
    check(len(origins) == 10789)
    bench, contest = Path("/prepare"), Path("/contest")
    index, extra = load(bench, "receipt.json"), load(contest, "receipt.json")
    check(index["schema"] == "answer-free-index/2" and extra["schema"] == "contest-prefix/2")
    check(index["key_id"] == extra["key_id"] and not index["counts"]["absent_modules"])
    rows, old, expected, first, batches = [], [], [], [], []
    for j in range(8):
        d = Path(f"/batch{j}")
        r, c = load(d, "receipt.json"), load(d, "input.json")
        check((r["index"], r["extra"], r["input"]) == (h(index), h(extra), h(c)))
        check(c["key_id"] == index["key_id"] and r["candidate"] == c["manifest"])
        check(r["binding"] == c["binding"])
        with checked(d, c, "members") as f:
            part = list(map(json.loads, f))
        ids = [[row[k] for k in ("handle","binding","family","role")] for row in part]
        check(h(ids) == c["binding"] and len(part) == c["members"])
        flags, hits = [Counter() for _ in part], [set() for _ in part]
        with checked(d, r, "referrals") as f:
            for kind, i, *ref, bits in map(json.loads, f):
                check(0 <= i < len(part) and 0 < bits < 16 and kind in ("surface", "type"))
                flags[i][kind] |= bits
                if bits & 8:
                    check(kind == "type" and len(ref) == 1)
                    hits[i].add(ref[0])
        actions = dispositions(part, flags)
        check(Counter(actions) == r["counts"])
        with checked(d, r, "dispositions") as f:
            check(list(map(json.loads, f)) == [k+[a] for k,a in zip(ids, actions, strict=True)])
        batches.append((range(len(rows), len(rows)+len(part)), r, file_hash(d/"receipt.json")))
        for row, fl, names, a in zip(part, flags, hits, actions, strict=True):
            check(row["role"] == "proof_supervision")
            target, priority = classify(row, origins.pop((row["handle"],row["binding"])), fl, names)
            expected.append(target)
            first.append(a == "hold" and priority)
            # Recompute from scratch with just the declaration name. The complete
            # type and surface fingerprints, including constants, remain intact.
            rows.append(dict(row, names=row["names"][:1]))
            old.append(a)
    check(not origins and sum(first) == 4561)
    check(Counter(old) == {"target_overlap":2, "hold":9738, "screen_negative":1049})
    flags = [Counter() for _ in rows]
    scans = ((bench,index,"surface","surface"), (bench,index,"types","type"),
             (contest,extra,"prefixes","surface"))
    with open("referrals", "xb") as out:
        for folder, parent, name, kind in scans:
            with checked(folder, parent, name) as fp:
                channel(rows, kind, fp, flags, out)
    check(flags == expected)
    # Propagate exclusions across the entire union before lifting a single hold.
    new = dispositions(rows, flags)
    for before, after in zip(old, new, strict=True):
        check(before == after or (before, after) == ("hold","screen_negative"))
    order = sorted(range(len(rows)), key=lambda i: not first[i])
    with open("dispositions", "xb") as f:
        for i in order:
            f.write(encode([rows[i][k] for k in ("handle","binding","family","role")]
                           + [old[i], new[i]]) + b"\n")
    samples = set()
    for indices, _, _ in batches:
        families = {rows[i]["family"] for i in indices if new[i] == "screen_negative"}
        samples.update(sorted(families, key=lambda x: h(["D2-recurring-2", x]))[:300])
    audit = [i for i,v in enumerate(rows) if v["family"] in samples]
    for folder, parent, name, kind in scans:
        with checked(folder, parent, name) as fp:
            channel(rows, kind, fp, flags, None, audit)
    seen = prior_types()
    files = ["dispositions", "referrals"]
    kept, output = Counter(), set()
    for i in order:
        if old[i] == "hold" and new[i] == "screen_negative" and rows[i]["type"][0] not in seen:
            seen.add(rows[i]["type"][0])
            output.add(i)
            kept["priority" if first[i] else "other"] += 1
    parents = []
    for j, (indices, r, parent) in enumerate(batches):
        parents.append(parent)
        name = f"positive{j}.json"
        selected = [[rows[i][k] for k in ("handle","binding","family","role")]
                    for i in indices if i in output]
        data = dict(schema="candidate-subset/2", manifest=r["candidate"], binding=r["binding"],
                    comparison=file_hash("dispositions"), rows=selected, uses=[])
        with open(name, "xb") as f:
            f.write(encode(data)+b"\n")
        files.append(name)
    finish(dict(schema="external-reassessment/1", policy=POLICY, parents=parents,
                prior=PRIOR, positions=POSITIONS, index=h(index), extra=h(extra),
                priority=Counter(a for a,p in zip(new, first) if p), counts=Counter(new),
                retained=kept, audit_families=len(samples), audit_members=len(audit),
                audit_digest=h(sorted(samples)), manual_pairs=0, scoring=False,
                model_uses=[], training_authorization=False, admitted=0), files)


if __name__ == "__main__":
    main()
