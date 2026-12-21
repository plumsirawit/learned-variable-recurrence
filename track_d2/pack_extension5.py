"""Separate v5 supplement on existing authorized assignments. Never mutate the primary snapshot."""

from collections import Counter
import json
from pathlib import Path
import sys
from tokenizers import Tokenizer

from . import extension5
from .amended import load
from .corpus import sha
from .f2_bpe import records
from .f2_data import formal, compact
from .f2_pack import pack_to
from .frontier import digest
from .green_verify import reconcile
from .night import OUT, active
from .release import authorize, stamp, encode, portable_pack
from .release_audit import DIRECT, REV, LICENSE, write
from .release_v4 import project
from .verify_v5 import MANIFEST

PROFILE = "add6cbc143b3ba8503dd6cef8073a5fe40c7d554945df48ae82bd78d6ef78796"


def evaluate():
    folder = OUT / "more5b"
    result = load(folder / "receipt.json")
    if sha(folder / "receipt.json") != PROFILE or result["code"] != sha(Path(extension5.__file__)):
        raise ValueError("review")
    for name, key in [
        ("notices", "sources"),
        ("parents", "register"),
        ("targets", "project_targets"),
        ("checks", "proofs"),
    ]:
        if sha(folder / (name + ".json")) != result[key]:
            raise ValueError("binding")
    parents = load(folder / "parents.json")
    targets = load(folder / "targets.json")
    notes = load(folder / "notices.json")
    checks = {row["parent"]: row for row in load(folder / "checks.json")}
    texts = {}
    for _, doc, note, members in extension5.extra():
        if note != notes[doc["path"]] or any(parents[u] != p for u, p in members.items()):
            raise ValueError("terms")
        texts[doc["path"]] = doc["raw"]
    if set(checks) != {u for u, t in parents.items() if t["role"] == "sft"}:
        raise ValueError("missing proof evidence")
    base = OUT / "v5b"
    m = load(base / "manifest.json")
    if (
        sha(base / "manifest.json") != MANIFEST
        or sha(base / "lineage.json") != m["rights"]
        or sha(base / "tokenizer.json") != m["tokenizer"]
        or sha(base / "direct.jsonl") != m["records"]
    ):
        raise ValueError("base")
    a = load(base / "lineage.json")
    if (
        sha(base / "direct-parents.json")
        != a["lineage"][a["lineage"][a["direct"]]["parents"][0]]["sha256"]
    ):
        raise ValueError("parent")
    prev = load(base / "direct-parents.json")
    types = project()
    types.update(load(OUT / "extra5a/targets.json"))
    seen_types = {types[u] for u in prev if u in types}
    if len(seen_types) != 46816 or prev.keys() & parents.keys():
        raise ValueError("base types")
    families = {p["family"] for p in prev.values()}
    with (base / "direct.jsonl").open() as f:
        seen = {(k, compact(x), compact(y)) for k, u, x, y in map(json.loads, f)}
    excluded = {}
    for u, t in sorted(parents.items()):
        if t["role"] == "sft":
            if checks[u]["status"] != "ok" or [r["reason"] for r in checks[u]["checks"]] != [
                "ok",
                "ok",
            ]:
                excluded[u] = checks[u]["status"]
                continue
        if t["family"] in families:
            excluded[u] = "family"
            continue
        if u in targets:
            token = targets[u]["target"]
            if token in seen_types:
                excluded[u] = "type"
                continue
            seen_types.add(token)
        families.add(t["family"])
    keep = {u: t for u, t in parents.items() if u not in excluded}
    rows = []
    for k, u, x, y in records():
        if u not in keep or k not in DIRECT:
            continue
        key = k, compact(x), compact(y)
        if (
            digest(x + y) != u
            or not formal(x)
            or (y and not formal(y))
            or key in seen
            or bool(y) != (keep[u]["role"] == "sft")
            or (k != "definition") != (u in targets)
            or x + y not in texts[keep[u]["path"]]
        ):
            raise ValueError("formal")
        seen.add(key)
        rows.append((k, u, x, y))
    if Counter(u for k, u, x, y in rows if k != "segment") != Counter(keep.keys()):
        raise ValueError("membership")
    return keep, notes, rows, excluded, a, m


def build(label):
    active()
    if label not in {"extra_pack_a", "extra_pack_b"}:
        raise ValueError("scope")
    folder = OUT / label
    folder.mkdir(mode=0o700)
    parents, notes, rows, excluded, a, m = evaluate()
    tok = a["tokenizer"]
    graph = {k: a["lineage"][k] for k in authorize(a["lineage"], tok, "tokenizer")}

    def add(kind, h, ancestors, uses, **kw):
        node = dict(
            kind=kind,
            sha256=h,
            parents=ancestors,
            uses=uses,
            status="GREEN",
            teacher=None,
            release_approved=False,
            **kw
        )
        key = stamp(node)
        graph[key] = node
        return key

    uses = ["pretraining", "supervision"]
    src = add(
        "source",
        write(folder / "parents.json", parents),
        [],
        uses,
        license="Apache-2.0",
        reviewed=True,
        objection=False,
        revision=REV,
        notice=LICENSE,
        attribution=write(folder / "notices.json", notes),
        review=PROFILE,
        grants=write(folder / "grants.json", load(OUT / "v5b/grants.json")),
        modifications="Exact formal training spans without comments. Retain explicit proof suffix overlaps.",
    )
    with (folder / "direct.jsonl").open("xb") as f:
        for row in rows:
            f.write(encode(row) + b"\n")
    direct = add(
        "direct",
        sha(folder / "direct.jsonl"),
        [src],
        uses,
        proof_gate=PROFILE,
        excluded=write(folder / "excluded.json", excluded),
    )
    for use in uses:
        authorize(graph, direct, use)
        authorize(graph, tok, use)
    (folder / "tokenizer.json").write_bytes((OUT / "v5b/tokenizer.json").read_bytes())
    t = Tokenizer.from_file(str(folder / "tokenizer.json"))
    batch = pack_to(
        folder / "packed",
        t,
        m["controls"],
        rows,
        sha(folder / "direct.jsonl"),
        m["tokenizer"],
        m["vocab"],
    )
    packs = {}
    for name, h in batch["files"].items():
        dense = name.startswith("dense")
        use = "pretraining" if dense else "supervision"
        packs[name] = add(
            "pack",
            h,
            [tok, direct],
            [use],
            proof_gate=PROFILE,
            objective="formal_lm" if dense else "portable_whole_segment",
            role=name,
        )
        authorize(graph, packs[name], use)
    portable_pack(graph, packs["sft.bin"])
    batch.update(
        parent=MANIFEST,
        rights=write(
            folder / "lineage.json",
            dict(
                direct=direct,
                packs=packs,
                lineage=graph,
                tokenizer=tok,
                training_authorization=False,
                release_approved=False,
            ),
        ),
        training_authorization=False,
        release_approved=False,
    )
    key = write(folder / "manifest.json", batch)
    review = reconcile(folder, folder, batch)
    result = dict(
        manifest=key,
        code=sha(Path(__file__)),
        profile=PROFILE,
        parent=MANIFEST,
        rights=batch["rights"],
        tokenizer=m["tokenizer"],
        excluded=Counter(excluded.values()),
        files=len(notes),
        parents=len(parents),
        dense=batch["dense_content"],
        channels=batch["channels"],
        verified=review["verified"],
        training_authorization=False,
        release_approved=False,
    )
    write(folder / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    build(sys.argv[1])
