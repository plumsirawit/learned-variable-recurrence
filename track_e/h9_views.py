"""Quarantined H9 re-rendering. Separate the two 02 grants from all earlier roles."""

from collections import Counter
from pathlib import Path
import json

from . import replay88, h9_owner as w, h9_link as link, project_owner, transport as t
from .digest_offer import check, encode, pin


def prepare(private, guard, formal, closure, attempt):
    project = w.h9_outcomes.PROJECT
    previous, ids, paths = w.paired(private, guard, project)
    check(
        pin(encode(sorted(ids))) == closure["matched_digest"]
        and len(ids) == closure["matched"]
    )
    raw = t.read(private, "summaryH9owner-g.json")
    check(pin(raw) == closure["summary"])
    report = json.loads(raw)
    folder = t.private(private / ("owners-" + report["key"]))
    raw = t.read(folder, "owners-" + report["receipt"] + ".json")
    check(pin(raw) == report["receipt"])
    owners = json.loads(raw)
    check(owners.keys() == paths.keys())
    origin = t.private(private / ("recovery87-" + link.src.PROJECTS[project][1]))
    grants = {}
    all_rows = []
    wanted = {p: {} for p in paths}
    seen = set()
    statuses = Counter()
    for i, spec in enumerate(link.SCOPES):
        guard()
        rows, pair = link.linked(private, guard, spec)
        check(pin(encode(pair)) == w.replay.PAIRS[i])
        label = spec[0]
        grants[label] = pair
        for review in rows[0][4]["source_reviews"].values():
            project_owner.notices(private, project, review)
        for q, x, review, file, _, _, lexical in rows:
            guard()
            uid = q["example_id"]
            check(uid not in seen)
            seen.add(uid)
            if uid not in ids:
                statuses["not_paired"] += 1
                continue
            path = x["path"]
            check(uid in paths[path] and lexical == "lexical_pass")
            check(
                file["license"] == "Apache-2.0"
                and file["attribution"]
                and not review["teacher"]
            )
            raw = t.read(origin, file["sha256"])
            check(pin(raw) == file["sha256"])
            proof = link.original_offer.render(q, raw, x, review)
            source = link.source_lm.project(proof)
            check(proof[0]["example_id"] == uid and x["name"] not in wanted[path])
            wanted[path][x["name"]] = [pin(encode(q["type"])), sorted(x["axioms"]), uid]
            head, body = proof[0]["input_lean"], proof[0]["target_lean"]
            check(
                source[0]["input_lean"] == head + body
                and source[0]["target_lean"] is None
            )
            check(pin((head + body).encode()) == proof[1]["original_sha256"])
            if not all(
                formal(s) and link.original_offer.clean_checked_original(s, label)
                for s in (head, body, head + body)
            ):
                statuses["formal_hold"] += 1
                continue
            all_rows.append((label, proof, source))
            statuses["ready_for_dedup"] += 1
        print("joined", i, flush=True)
    check(
        len(seen) == 3493 and ids <= seen and pin(encode(grants)) == previous["grants"]
    )
    native = set()
    for path, item in owners.items():
        guard()
        raw = t.read(folder, item["output"])
        check(
            project_owner.parse(
                raw, wanted[path], path[:-5].replace("/", "."), item["native"]
            )
            == item
        )
        check(set(item["ok"]) == paths[path])
        native.update(item["native"])
    check(pin(encode(sorted(native))) == closure["closure_digest"])
    evidence = dict(
        pairs=grants,
        summary=closure["summary"],
        ancestry=closure["closure_digest"],
        review=replay88.RIGHTS,
        paired=w.EVIDENCE,
        register=link.hg.REGISTER,
        grants=link.BINDINGS,
        software=pin(Path(__file__).read_bytes()),
        teacher=None,
        license="Apache-2.0",
        training=False,
        uses=[],
        release=False,
    )
    dest = t.directory(private, "h9-views-" + attempt)
    files = {}
    for index, kind, role in [
        (1, "original", "proof_supervision"),
        (2, "source", "source_lm"),
    ]:
        guard()
        parts = []
        for row in sorted(all_rows, key=lambda x: x[1][0]["example_id"]):
            label = row[0]
            example, audit, receipt = row[index]
            check(
                audit["permitted_use"] == role
                and audit["receipt_sha256"] == pin(encode(receipt))
            )
            batch = f"e-{kind}-{label}-20261222-02"
            parts.append(
                encode(
                    [
                        batch,
                        grants[label]["grants"][role]["manifest"],
                        example,
                        audit,
                        receipt,
                    ]
                )
                + b"\n"
            )
        files[role] = t.put(dest, role + ".jsonl", b"".join(parts))
    guard()
    manifest = t.put(
        dest,
        "manifest.json",
        encode(dict(evidence, files=files, counts=dict(statuses))),
    )
    return dict(
        manifest=manifest,
        files=files,
        counts=dict(statuses),
        uses=[],
        admitted=0,
        training=False,
        release=False,
    )
