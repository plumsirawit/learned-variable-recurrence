"""New affirmative direct-only source register. No inherited packs, merge lists or weights."""

from collections import Counter
import json
from pathlib import Path
import sys

from .corpus import sha
from .f2_data import evidence, formal, compact, REPORT
from .f2_bpe import records
from .f2_scan import F, read
from .frontier import digest, MANIFEST, inputs
from .night import BASE, OUT, active
from .origin_screen import signals
from .release import authorize, encode, stamp
from .release_audit import REV, LICENSE, DIRECT, USES, assessment, write
from .replay import runtime
from .supplement import review

FLAGGED_HOLDS = {
    823: "assistant_credit",
    2301: "corporate_origin_check",
    392: "previous_origin_hold",
    2976: "external_model_link",
}
NIGHT = REPORT.parent / "night"


def decisions():
    active()
    runtime()
    sig = json.loads((NIGHT / "signals.json").read_bytes())
    if (
        sha(BASE / "attribution.json") != sig["register"]
        or sig["register"] != evidence("rights")["register"]
        or sha(BASE / "grants.json") != evidence("rights")["grants"]
        or sha(F / "formal/parents.jsonl") != evidence("records")["parents"]
        or sha(Path(__file__).with_name("origin_screen.py")) != sig["checker"]
        or sha(Path(__file__).with_name("supplement.py"))
        != json.loads((NIGHT / "supplement.json").read_bytes())["decision_code"]
    ):
        raise ValueError("review change")
    for name in ("signals1", "signals2"):
        if sha(OUT / (name + ".json")) != sig["review"]:
            raise ValueError("attribution register change")
    screens = json.loads((OUT / "signals1.json").read_bytes())
    register = json.loads((BASE / "attribution.json").read_bytes())
    recovered, _, _ = review()
    pins = inputs(MANIFEST)
    for i, (path, oid, _) in enumerate(pins):
        if path not in register:
            continue
        active()
        meta = register[path]
        row = screens[path]
        doc = read(F / "input" / f"{i:04}.json", pins)
        raw = doc["raw"]
        if (
            meta["revision"] != REV
            or meta["grant"] != LICENSE
            or oid != meta["oid"]
            or row["index"] != i
            or row["oid"] != oid
            or meta["source_sha256"] != digest(raw)
            or assessment(raw) != (meta["decision"], meta["reason"], meta["notice"])
            or row["hits"] != list(map(list, signals(raw)))
        ):
            raise ValueError("per-file decision drift")
        if i in FLAGGED_HOLDS or (meta["decision"] != "GREEN" and path not in recovered):
            yield path, None, FLAGGED_HOLDS.get(i, meta["reason"])
            continue
        # Contextual exceptions cover only the fixed inspector result and pinned source.
        if row["hits"] and not all(x[1] in ("ai", "harmonic") for x in row["hits"]):
            raise ValueError("unresolved tool marker")
        if sha(F / "parsed" / f"{i:04}.json") != meta["parser"] or (
            doc["group"] == "sft" and sha(F / "cert" / f"{i:04}.json") != meta["replay"]
        ):
            raise ValueError("prior identity drift")
        notice = dict(
            meta,
            decision="GREEN",
            previous=meta["decision"],
            review=recovered[path]["followup"] if path in recovered else "original_header",
            origin="mathematical_notation" if row["hits"] else "no_marker_found",
            marker_review=stamp(row),
            scope="exact training spans only",
        )
        yield path, notice, raw


def build(dest):
    active()
    dest.mkdir(mode=0o700)
    sources = {}
    notices = {}
    hold = {}
    for path, notice, value in decisions():
        if notice is None:
            hold[path] = value
        else:
            sources[path] = value
            notices[path] = notice
    grants = write(dest / "grants.json", json.loads((BASE / "grants.json").read_bytes()))
    if grants != evidence("rights")["grants"] or (len(notices), len(hold)) != (2842, 58):
        raise ValueError("census")
    held = Counter()
    parents = {}
    for uid, role, p, oid, family in map(
        json.loads, (F / "formal/parents.jsonl").read_text().splitlines()
    ):
        if p in hold:
            held[role] += 1
            continue
        if oid != notices[p]["oid"] or uid in parents:
            raise ValueError("parent")
        parents[uid] = dict(path=p, role=role, oid=oid, source=uid, family=family)
    if len(parents) != 54679 or len(parents) + sum(held.values()) != 56078:
        raise ValueError("training scope")
    families = set()
    counts = Counter()
    written = set()
    keys = set()
    raw = dest / "direct.jsonl"
    with raw.open("xb") as out:
        for k, u, x, y in records():
            if k not in DIRECT or u not in parents:
                continue
            p = parents[u]
            key = k, compact(x), compact(y)
            if (
                key in keys
                or digest(x + y) != u
                or x + y not in sources[p["path"]]
                or not formal(x)
                or (y and not formal(y))
                or bool(y) != (p["role"] == "sft")
                or k
                not in {"dense": ("source", "definition"), "sft": ("whole", "segment")}[p["role"]]
            ):
                raise ValueError("source inconsistency")
            if k != "segment":
                if p["family"] in families or u in written:
                    raise ValueError("repeated canonical family")
                written.add(u)
                families.add(p["family"])
            elif u not in written:
                raise ValueError("unlinked continuation")
            keys.add(key)
            counts[k] += 1
            out.write(encode([k, u, x, y]) + b"\n")
    if written != parents.keys():
        raise ValueError("missing source")
    node = dict(
        kind="source",
        sha256=write(dest / "direct-parents.json", parents),
        parents=[],
        uses=USES,
        status="GREEN",
        revision=REV,
        license="Apache-2.0",
        notice=LICENSE,
        attribution=write(dest / "direct-notices.json", notices),
        grants=grants,
        modifications="exact slices of positive source, original roles, overlaps labeled",
        checked_signals=sha(OUT / "signals1.json"),
        screen=sha(Path(__file__)),
        reviewed=True,
        objection=False,
        teacher=None,
        release_approved=False,
        scope="dense only for fit and source, supervised only for whole proof and segment",
    )
    direct = dict(
        kind="direct",
        sha256=sha(raw),
        parents=[stamp(node)],
        uses=USES,
        status="GREEN",
        teacher=None,
        counts=counts,
        release_approved=False,
    )
    graph = {stamp(node): node, stamp(direct): direct}
    for use in USES:
        authorize(graph, stamp(direct), use)
    line = write(
        dest / "lineage.json",
        dict(
            version=3,
            policy="green-v1-origin",
            lineage=graph,
            direct=stamp(direct),
            release_approved=False,
        ),
    )
    return dict(
        counts=counts,
        parents=len(parents),
        files=len(notices),
        held_files=len(hold),
        held_reasons=Counter(hold.values()),
        held=held,
        lineage_sha256=line,
        notices=node["attribution"],
        grants=grants,
        direct=stamp(direct),
        records=sha(raw),
        checker=node["screen"],
        review="internal",
        assessment="GREEN",
        training_approved=False,
        release_approved=False,
    )


if __name__ == "__main__":
    if sys.argv[1:] not in (["v3a"], ["v3b"]):
        raise ValueError("new storage only")
    print(json.dumps(build(OUT / sys.argv[1]), indent=2))
