"""Narrow follow-up decisions on pinned, previously positive training parents only."""

from collections import Counter
import json
from pathlib import Path
import sys

from tokenizers import Tokenizer

from .corpus import sha
from .e_stage import verify_pack
from .f2_bpe import records
from .f2_data import evidence, formal, compact
from .f2_pack import pack_to
from .f2_scan import F
from .frontier import digest
from .night import active, BASE
from .notice_triage import files
from .release import stamp, authorize, encode
from .release_audit import REV, LICENSE, HEADER, write, DIRECT
from .guard import ROOT

# Indices refer ONLY to the immutable positive v2 manifest. Any drift aborts
# before a decision. Keep the original YELLOW register and all old blobs intact.
DECISIONS = {
    "comment_describes_header": (805, 1104, 3506),
    "mathematical_derivation_or_group_translation": (
        98,
        491,
        1140,
        1351,
        1415,
        1445,
        1486,
        1677,
        2082,
        2135,
        2962,
        3196,
        3383,
    ),
    "compiler_behavior_reference": (
        135,
        187,
        232,
        258,
        280,
        327,
        499,
        565,
        788,
        927,
        939,
        1116,
        1211,
        1212,
        1280,
        1310,
        1482,
        1584,
        1626,
        1692,
        1784,
        1827,
        1991,
        2154,
        2165,
        2227,
        2246,
        2255,
        2258,
        2313,
        2362,
        2410,
        2457,
        2466,
        2470,
        2553,
        2641,
        2665,
        2702,
        2710,
        2775,
        2794,
        3019,
        3071,
        3144,
        3194,
        3237,
        3263,
        3367,
        3392,
        3430,
        3451,
        3717,
        3731,
    ),
    "tactic_behavior_reference": (1352, 1962, 2338),
}


def review():
    active()
    allowed = {i: why for why, ids in DECISIONS.items() for i in ids}
    if sum(map(len, DECISIONS.values())) != len(allowed):
        raise ValueError("duplicate index")
    notices = {}
    sources = {}
    held = Counter()
    for j, doc, meta, d, s in files():
        if j not in allowed:
            held.update(files=1, dense=d, sft=s)
            continue
        reason = allowed.pop(j)
        path = doc["path"]
        raw = doc["raw"]
        if (
            meta["reason"]
            != ("extra_notice" if reason == "comment_describes_header" else "origin_review")
            or meta["grant"] != LICENSE
            or meta["revision"] != REV
            or not meta["notice"]
            or not all(
                x in meta["notice"] for x in ("Copyright", "Apache 2.0", "Authors:", "LICENSE")
            )
            or not HEADER.match(raw.lstrip())
            or raw.lower().count("license") != 2
            or raw.replace("-- this file has a valid copyright header and module docstring.", "")
            .lower()
            .count("copyright")
            != 1
            or sha(F / "parsed" / f"{j:04}.json") != meta["parser"]
        ):
            raise ValueError("decision invalid")
        if doc["group"] == "sft" and sha(F / "cert" / f"{j:04}.json") != meta["replay"]:
            raise ValueError("proof receipt")
        notices[path] = dict(
            original=meta,
            followup=reason,
            decision="GREEN",
            scope="direct positive source only",
            teacher=None,
            release_approved=False,
        )
        sources[path] = raw
    if allowed or len(notices) + held["files"] != 129:
        raise ValueError("incomplete audit")
    return notices, sources, held


def build(dest):
    active()
    green = ROOT / "green-2"
    g, m = verify_pack(BASE, green)
    notices, sources, held = review()
    dest.mkdir(mode=0o700)
    grants = sha(BASE / "grants.json")
    if grants != evidence("rights")["grants"]:
        raise ValueError("grant")
    # Keep the new decisions in a separate graph. The original direct graph
    # remains a tokenizer ancestor through its own independent fit inventory.
    graph = g["lineage"]
    existing = json.loads((BASE / "direct-parents.json").read_bytes())
    families = {r["family"] for r in existing.values()}
    keys = {
        (k, compact(x), compact(y))
        for k, u, x, y in map(json.loads, (BASE / "direct.jsonl").read_text().splitlines())
    }
    pending = {}
    for u, role, p, oid, family in map(
        json.loads, (F / "formal/parents.jsonl").read_text().splitlines()
    ):
        if p not in notices:
            continue
        if u in existing or family in families or oid != notices[p]["original"]["oid"]:
            raise ValueError("unapproved overlap")
        families.add(family)
        pending[u] = dict(path=p, role=role, oid=oid, family=family)
    if len(pending) + held["dense"] + held["sft"] != 3385:
        raise ValueError("missing history")
    raw = dest / "direct.jsonl"
    eligible = []
    seen = set()
    with raw.open("xb") as out:
        for k, u, x, y in records():
            if u not in pending or k not in DIRECT:
                continue
            row = pending[u]
            key = k, compact(x), compact(y)
            if (
                k
                not in {"dense": ("source", "definition"), "sft": ("whole", "segment")}[row["role"]]
                or key in keys
                or digest(x + y) != u
                or x + y not in sources[row["path"]]
                or not formal(x)
                or (y and not formal(y))
                or (k == "segment" and u not in seen)
            ):
                raise ValueError("target provenance")
            keys.add(key)
            seen.add(u)
            eligible.append((k, u, x, y))
            out.write(encode([k, u, x, y]) + b"\n")
    if seen != pending.keys():
        raise ValueError("missing row")

    def add(tag, h, parents, uses, **extra):
        node = dict(
            kind=tag,
            sha256=h,
            parents=parents,
            uses=uses,
            status="GREEN",
            teacher=None,
            release_approved=False,
            **extra,
        )
        key = stamp(node)
        graph[key] = node
        return key

    uses = ["pretraining", "supervision"]
    source = add(
        "source",
        write(dest / "parents.json", pending),
        [],
        uses,
        revision=REV,
        license="Apache-2.0",
        notice=LICENSE,
        attribution=write(dest / "notices.json", notices),
        grants=grants,
        modifications="direct slices only, retain original role, no imported text",
        reviewed=True,
        objection=False,
        prior=evidence("rights")["register"],
        scope="per-row roles",
    )
    direct = add("direct", sha(raw), [source], uses, roles=stamp(pending))
    for use in uses:
        authorize(graph, direct, use)
    tok = Tokenizer.from_file(str(green / "tokenizer.json"))
    receipt = pack_to(
        dest / "packed", tok, m["controls"], eligible, sha(raw), m["tokenizer"], m["vocab"]
    )
    packs = {}
    for file, h in receipt["files"].items():
        use = "pretraining" if file.startswith("dense") else "supervision"
        packs[file] = add("pack", h, [direct, g["tokenizer"]], [use], role=file)
        authorize(graph, packs[file], use)
    receipt.update(
        approved_files=len(notices),
        new_to_direct_pack=len(pending),
        historical_parents=len(pending),
        new_to_history=0,
        held=held,
        classes={k: len(v) for k, v in DECISIONS.items()},
        previous_manifest=evidence("green_verify")["manifest"],
        decision_code=sha(Path(__file__)),
        data_review="GREEN",
        release_approved=False,
        trained=False,
        refit=False,
        rights=write(
            dest / "lineage.json",
            dict(
                version=1,
                policy="green-v1",
                direct=direct,
                packs=packs,
                tokenizer=g["tokenizer"],
                lineage=graph,
                release_approved=False,
            ),
        ),
    )
    h = write(dest / "manifest.json", receipt)
    print(json.dumps(dict(receipt, manifest=h), indent=2))


if __name__ == "__main__":
    from .night import OUT

    if sys.argv[1:] not in (["add1"], ["add2"]):
        raise ValueError("fresh destinations")
    build(OUT / sys.argv[1])
