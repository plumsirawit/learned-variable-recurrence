"""Read only positive F2 parents. Preserve original notices and blocked ancestry privately."""

from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

from .corpus import sha
from .frontier import ROOT, W, MANIFEST, inputs, check, digest
from .f2_scan import F, REPORT, read
from .f2_bpe import records
from .f2_data import evidence
from .release import stamp, encode, authorize
from .replay import runtime

REV = "0c200c9b54fe785fbaeea52be8f47c60245788bc"
LICENSE = "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1"
DIRECT = ("source", "definition", "whole", "segment")
USES = ["tokenizer", "pretraining", "supervision"]
BLOCK = re.compile(r"(?i)\b(?:no[- ]AI|non[- ]?commercial|no[- ]derivatives|CC[- ]BY[- ](?:NC|ND))\b")
REVIEW = re.compile(
    r"(?i)\b(?:ported from|translated from|adapted from|copied from|derived from|based on the code|SPDX|public domain|creative commons|CC[- ]BY|GNU|GPL|LGPL|AGPL|MPL|MIT license|BSD license|isabelle|hol light)\b|stackexchange\.com|stackoverflow\.com|github\.com/(?!leanprover-community/mathlib4/)"
)
HEADER = re.compile(r"\A/-((?:(?!-/).){1,4000})-/", re.S)


def assessment(text):
    m = HEADER.match(text.lstrip())
    note = m[0] if m else ""
    if BLOCK.search(text):
        return "RED", "objection", note
    if not all(k in note for k in ("Copyright", "Apache 2.0", "Authors:", "LICENSE")):
        return "YELLOW", "notice_review", note
    if REVIEW.search(text):
        return "YELLOW", "origin_review", note
    if text.lower().count("copyright") != 1 or text.lower().count("license") != 2:
        return "YELLOW", "extra_notice", note
    return "GREEN", "reviewed_header", note


def write(path, obj):
    with path.open("xb") as out:
        out.write(encode(obj) + b"\n")
    return sha(path)


def audit(dest):
    check()
    if runtime() != 9 or sha(W / "runtime/LICENSE") != LICENSE:
        raise ValueError("runtime or license drift")
    dest.mkdir(mode=0o700)
    parent = F / "formal/parents.jsonl"
    if sha(parent) != evidence("records")["parents"]:
        raise ValueError("parent drift")
    links = {u: (g, p, o, h) for u, g, p, o, h in map(json.loads, parent.open())}
    paths = {p: o for g, p, o, h in links.values()}
    pins = inputs(MANIFEST)
    files = {}
    counts = Counter()
    causes = Counter()
    refs = {}
    licenses = {}
    for base in [W / "runtime", *sorted((W / "runtime/.lake/packages").iterdir())]:
        if not base.is_dir():
            continue
        rev = subprocess.check_output(["git", "-C", str(base), "rev-parse", "HEAD"], text=True).strip()
        data = subprocess.check_output(["git", "-C", str(base), "show", "HEAD:LICENSE"])
        if data != (base / "LICENSE").read_bytes():
            raise ValueError("license substitution")
        licenses[base.name] = dict(revision=rev, sha256=sha(base / "LICENSE"), text=data.decode())
    if licenses["runtime"]["revision"] != REV:
        raise ValueError("wrong mathlib")
    license_digest = write(dest / "grants.json", licenses)
    for j, (p, oid, trace) in enumerate(pins):
        if paths.get(p) != oid:
            continue
        check()
        doc = read(F / "input" / f"{j:04}.json", pins)
        raw = doc["raw"]
        status, why, note = assessment(raw)
        if sha(ROOT / "traces" / (p.replace("/", "__") + ".json.gz")) != trace:
            raise ValueError("trace substitution")
        files[p] = dict(
            oid=oid,
            source_sha256=digest(raw),
            notice=note,
            grant=LICENSE,
            revision=REV,
            trace=trace,
            decision=status,
            reason=why,
            parser=sha(F / "parsed" / f"{j:04}.json"),
            replay=sha(F / "cert" / f"{j:04}.json") if doc["group"] == "sft" else None,
        )
        counts[status] += 1
        causes[why] += 1
        if status == "GREEN":
            refs[p] = raw
    if paths.keys() != files.keys() or len(files) != 2900:
        raise ValueError("incomplete work census")
    evidence_hash = write(dest / "attribution.json", files)
    valid = {}
    held = Counter()
    kept = Counter()
    parent_ids = set()
    clean = dest / "direct.jsonl"
    with clean.open("xb") as out:
        for k, u, x, y in records():
            g, p, o, fam = links[u]
            if p not in refs or k not in DIRECT:
                held[k] += 1
                continue
            if (x + y) not in refs[p] or digest(x + y) != u:
                raise ValueError("not an exact source slice")
            if k == "segment" and u not in parent_ids:
                raise ValueError("missing whole parent")
            parent_ids.add(u)
            kept[k] += 1
            valid[u] = dict(path=p, oid=o, role=g, family=fam, source=u)
            out.write(encode([k, u, x, y]) + b"\n")
    mapping = write(dest / "direct-parents.json", valid)
    green_files = {v["path"] for v in valid.values()}
    positive = write(dest / "direct-notices.json", {p: files[p] for p in sorted(green_files)})
    lineage = {}

    def add(**obj):
        obj.update(release_approved=False)
        ident = stamp(obj)
        lineage[ident] = obj
        return ident

    source = add(
        kind="source",
        sha256=mapping,
        parents=[],
        uses=USES,
        status="GREEN",
        revision=REV,
        license="Apache-2.0",
        notice=LICENSE,
        attribution=positive,
        grants=license_digest,
        modifications="exact source slices, split at := or a verified line boundary, no imported text",
        reviewed=True,
        objection=False,
        teacher=None,
        scope="explicit per-file register only",
    )
    direct = add(
        kind="direct",
        sha256=sha(clean),
        parents=[source],
        uses=USES,
        status="GREEN",
        counts=kept,
        teacher=None,
    )
    authorize(lineage, direct, "tokenizer")
    old = add(
        kind="historical_f2",
        sha256=evidence("records")["sha"],
        parents=[],
        status="YELLOW",
        uses=[],
        source_register=evidence_hash,
        parent_map=sha(parent),
        trace_manifest=sha(MANIFEST),
        raw_revision=REV,
        reason="mixed source decisions and unresolved trace and derived-term attribution",
    )
    fit = add(
        kind="historical_fit",
        sha256=evidence("bpe")["fit_digest"],
        parents=[old],
        status="YELLOW",
        uses=[],
        selection="dense only excluding uid mod 37 zero",
    )
    vocabs = {}
    for folder in ("formal_bpe", "vocabs"):
        for path in sorted((F / folder).glob("*.json")):
            vocabs[str(path.relative_to(F))] = add(
                kind="tokenizer",
                sha256=sha(path),
                status="YELLOW",
                uses=[],
                parents=[fit if folder == "formal_bpe" else old],
                role="full" if folder == "formal_bpe" else "partial historical attempt",
            )
    tok = vocabs["formal_bpe/8192.json"]
    if lineage[tok]["sha256"] != evidence("packed")["tokenizer"]:
        raise ValueError("tokenizer drift")
    pack = {}
    for name, h in evidence("packed")["files"].items():
        if sha(F / "packed" / name) != h:
            raise ValueError("pack drift")
        pack[name] = add(kind="pack", sha256=h, parents=[old, tok], uses=[], status="YELLOW", role=name)
    checkpoints = {}
    (run,) = F.glob("run-*")
    for row in map(json.loads, (REPORT / "gpu.jsonl").read_text().splitlines()):
        if "sha" not in row:
            continue
        image = run / (row["part"] + ".pt")
        if sha(image) != row["sha"] or image.with_suffix(".sha256").read_text().strip() != row["sha"]:
            raise ValueError("image drift")
        roots = [tok, *pack.values()]
        if row["parent"]:
            roots.append(checkpoints[row["parent"]])
        checkpoints[row["sha"]] = add(
            kind="checkpoint",
            sha256=row["sha"],
            parents=roots,
            status="YELLOW",
            uses=[],
            part=row["part"],
            parent_checkpoint=row["parent"],
            teacher=None,
            initialization="resume" if row["parent"] else "random",
        )
    if len(checkpoints) != 4:
        raise ValueError("image count")
    graph = dict(
        version=1,
        policy="green-v1",
        lineage=lineage,
        direct=direct,
        history=old,
        historical_checkpoints=checkpoints,
        tokenizers=vocabs,
    )
    private = write(dest / "lineage.json", graph)
    return dict(
        files=counts,
        causes=causes,
        retained=kept,
        held=held,
        distinct_parents=len(valid),
        contributing_files=len(green_files),
        lineage_sha256=private,
        direct=direct,
        direct_bytes=clean.stat().st_size,
        checkpoints=checkpoints,
        tokenizers=vocabs,
        legacy_f2="YELLOW",
        grants=license_digest,
        notices=positive,
        register=evidence_hash,
        release_approved=False,
    )


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
