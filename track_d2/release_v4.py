"""Independent declaration-level recovery from pinned Mathlib archives. Never copy v3 text."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from . import proof_gate, witness_review, witness
from .corpus import sha
from .f2_data import strategy, formal, compact, F, evidence
from .frontier import digest, W
from .import_pairs import confirmed
from .night import OUT, active
from .origin_screen import signals
from .release import authorize, encode, stamp
from .release_audit import assessment, write, LICENSE, REV, USES
from .witness import ARCHIVE, blobs, span, local
from .witness_review import strict_history, offsets, OTHER

AUDIT = "f8dd9e18ddff9a36816e557278bebc1038d19790a6d7bd515851433704a16644"
CANONICAL = "2cc1d94aed8c04979a0f4267283e479fe63039d6cc348e63b4e36f3689616d4d"


def load(root, name):
    return json.loads((root / name).read_bytes())


def candidates():
    active()
    revs, pos, floor = strict_history()
    folder = OUT / "historical_a"
    audit = load(folder, "receipt.json")
    if (
        audit["code"] != sha(Path(witness_review.__file__))
        or audit["lookup"] != sha(Path(witness.__file__))
        or audit["history"] != witness_review.HISTORY
        or audit["uses"]
    ):
        raise ValueError("unbound evidence")
    for dest in (folder, OUT / "historical_b"):
        if sha(dest / "receipt.json") != AUDIT or sha(dest / "audit.json") != audit["evidence"]:
            raise ValueError("replication")
    by_rev = defaultdict(set)
    files = load(folder, "audit.json")
    roles = {}
    index = F / "formal/parents.jsonl"
    if sha(index) != evidence("records")["parents"]:
        raise ValueError("membership drift")
    for uid, role, p, oid, family in map(json.loads, index.read_text().splitlines()):
        if p in files and uid in files[p]["spans"]:
            if uid in roles or role not in {"sft", "dense"}:
                raise ValueError("assignment")
            roles[uid] = (role, p, family, oid)
    for p, d in files.items():
        rev = d["revision"]
        if (
            rev not in {REV, *revs.values()}
            or pos[rev] <= floor.get(p, -1)
            or (rev == REV) != (p not in floor)
        ):
            raise ValueError("history hold")
        by_rev[rev].add(p)
    if len(roles) != 27631:
        raise ValueError("scope")
    return by_rev, files, roles


def project():
    folder = OUT / "project_all"
    pin = load(folder, "receipt.json")
    if sha(folder / "receipt.json") != CANONICAL or sha(folder / "audit.jsonl") != pin["rows"]:
        raise ValueError("compiler")
    with (folder / "audit.jsonl").open() as f:
        return {r["parent"]: r["target"] for d in map(json.loads, f) for r in d["found"]}


def proof_checks():
    typed, stable = confirmed()
    root = OUT / "proof_a"
    h = sha(root / "receipt.json")
    rec = load(root, "receipt.json")
    if (
        h != sha(OUT / "proof_b/receipt.json")
        or rec["code"] != sha(Path(proof_gate.__file__))
        or rec["typed"] != typed
        or rec["uses"]
        or rec["decisions"] != sha(root / "decisions.json")
    ):
        raise ValueError("cold evidence")
    return h, stable, load(root, "decisions.json")


def filter_keys(roles, types, stable, proofs):
    seen = set()
    kept = set()
    reject = {}
    for u in sorted(roles, key=lambda u: (roles[u][0], u)):
        role = roles[u][0]
        if role == "sft" and (proofs[u] != "ok" or u not in stable):
            reject[u] = proofs[u]
            continue
        if u in types:
            if types[u] in seen:
                reject[u] = role + "_repeated_type"
                continue
            seen.add(types[u])
        kept.add(u)
    return kept, reject


def materialize(rev, paths, files, roles, kept, types):
    root = W / "runtime/.git" if rev == REV else ARCHIVE
    available = set(paths)
    for p, oid, s in blobs(root, rev, paths):
        available.remove(p)
        record = files[p]
        if (
            oid != record["oid"]
            or digest(s) != record["source_sha256"]
            or record["license"] != LICENSE
            or assessment(s) != ("GREEN", "reviewed_header", record["notice"])
            or signals(s)
            or OTHER.search(s)
        ):
            raise ValueError("rights")
        starts = offsets(s)
        raw = s.encode()
        for u, (kind, i, j, split) in record["spans"].items():
            if u not in kept:
                continue
            role, path, family, current_oid = roles[u]
            if (
                path != p
                or kind not in {"sft": {"whole"}, "dense": {"source", "definition"}}[role]
                or (kind != "definition") != (u in types)
                or (rev == REV and current_oid != oid)
                or not 0 <= i < i + split <= j <= len(raw)
            ):
                raise ValueError("evidence")
            # Materialize exclusively from the independent source revision.
            x, y = raw[i : i + split].decode(), raw[i + split : j].decode()
            text = x + y
            if (
                digest(text) != u
                or not formal(x)
                or (bool(y) != (role == "sft"))
                or (y and not formal(y))
                or span(s, text) != [i, j]
                or s.index(text) not in starts
            ):
                raise ValueError("content")
            parent = dict(
                revision=rev,
                path=p,
                oid=oid,
                family=family,
                role=role,
                source=u,
                span=[i, j],
                boundary=i + split,
                compatibility=REV,
                current_oid=current_oid,
            )
            yield u, parent, (kind, u, x, y)
    if available:
        raise ValueError("missing file")


def main(label):
    if label not in {"v4a", "v4b"}:
        raise ValueError("destination")
    active()
    dest = OUT / label
    dest.mkdir(mode=0o700)
    by_rev, files, roles = candidates()
    types = project()
    h, stable, proofs = proof_checks()
    keep, reject = filter_keys(roles, types, stable, proofs)
    review = write(dest / "excluded.json", reject)
    parents = {}
    notes = {}
    graph = {}
    sources = {}
    rows = []
    counts = Counter()
    coverage = {}
    seen = set()
    families = set()

    def emit(k, u, x, y):
        key = k, compact(x), compact(y)
        if key in seen:
            raise ValueError("duplicate")
        if digest(x + y) != u or not formal(x) or (y and not formal(y)):
            raise ValueError("projection")
        seen.add(key)
        counts[k] += 1
        rows.append((k, u, x, y))

    grants = {}
    for rev, paths in sorted(by_rev.items()):
        active()
        subset = {}
        credits = {}
        for u, parent, row in materialize(rev, paths, files, roles, keep, types):
            k, _, x, y = row
            if u in parents or parent["family"] in families:
                raise ValueError("repeat")
            families.add(parent["family"])
            parents[u] = subset[u] = parent
            p = parent["path"]
            credits[p] = {k: v for k, v in files[p].items() if k != "spans"}
            emit(*row)
            if k == "whole":
                lines = y.splitlines(True)
                if len(lines) >= 4 and strategy(y) != "term":
                    i = len(lines) // 2
                    emit("segment", u, x + "".join(lines[:i]), "".join(lines[i:]))
        if not subset:
            continue
        notes.update(credits)
        license_text = local(
            W / "runtime/.git" if rev == REV else ARCHIVE, "show", rev + ":LICENSE"
        ).decode()
        if digest(license_text) != LICENSE:
            raise ValueError("grant")
        grants[rev] = dict(
            revision=rev,
            license="Apache-2.0",
            text=license_text,
            sha256=LICENSE,
            source="https://github.com/leanprover-community/mathlib4",
        )
        node = dict(
            kind="source",
            sha256=stamp(subset),
            parents=[],
            uses=USES,
            status="GREEN",
            revision=rev,
            notice=LICENSE,
            license="Apache-2.0",
            attribution=stamp(credits),
            reviewed=True,
            objection=False,
            modifications="Exact declaration spans. Comments and other file context omitted. Proof and suffix labels split on approved byte boundaries.",
            history=witness_review.HISTORY,
            audit=AUDIT,
            role="authorized training identities only",
            teacher=None,
            release_approved=False,
        )
        key = stamp(node)
        graph[key] = node
        sources[rev] = key
        coverage[rev] = dict(files=len(credits), keys=len(subset))
    if parents.keys() != keep or len(keep) + len(reject) != 27631:
        raise ValueError("coverage")
    raw = dest / "direct.jsonl"
    with raw.open("xb") as f:
        for row in sorted(rows, key=lambda r: (r[1], r[0] == "segment")):
            f.write(encode(row) + b"\n")
    root = dict(
        kind="direct",
        sha256=sha(raw),
        parents=sorted(sources.values()),
        uses=USES,
        status="GREEN",
        counts=counts,
        teacher=None,
        release_approved=False,
        code=sha(Path(__file__)),
        project=CANONICAL,
        proof=h,
        excluded=review,
        register=write(dest / "direct-parents.json", parents),
        notices=write(dest / "direct-notices.json", notes),
        grants=write(dest / "grants.json", grants),
        fit_scope="dense only",
        supervision_scope="sft only",
    )
    key = stamp(root)
    graph[key] = root
    for use in USES:
        authorize(graph, key, use)
    graph_hash = write(
        dest / "lineage.json",
        dict(
            version=4,
            policy="green-v1-history",
            direct=key,
            sources=sources,
            lineage=graph,
            release_approved=False,
        ),
    )
    obj = dict(
        version=4,
        counts=counts,
        parents=len(keep),
        coverage=coverage,
        files=len(notes),
        raw=sha(raw),
        direct=key,
        lineage=graph_hash,
        excluded=Counter(reject.values()),
        audit=AUDIT,
        project=CANONICAL,
        proof=h,
        code=sha(Path(__file__)),
        assessment="internal",
        training_authorization=False,
        release_approved=False,
    )
    write(dest / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
