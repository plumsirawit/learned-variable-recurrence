"""Separate second H9 geometry cohort. No mutation of the original role or pack."""

from collections import Counter
import json, os, sys
from pathlib import Path
from . import h9_compiled as compiled
from .native87 import guard, PRIVATE, sha
from .cpu_budget import reserve
from .shards import require
from .e_opt import OUT, STAGES, measure
from .custody_return import immutable
from .f2_data import formal
from track_e import h9_views as v
from track_e.digest_offer import pin, encode

COMPILED = "8421cc30fedb3b4568188aaebaa905656b7e1407af1d827dbfa9bd3ce3b14946"
READER = "a515bc70dcb139f1a7c33ea8d7fe77344d92b9e79c7f1588977a139ec7e4bc38"
PRIOR = "4a75cf526586b37fef3c6acb7e00db49a915cdae949a5ff636174fcb820cdf4e"
t = v.t
link = v.link
r = v.replay88


def verify():
    guard()
    require(sha(Path(compiled.__file__)) == READER and sha(Path(v.__file__)) == PRIOR)
    raw = (OUT / "h9_compiled2.json").read_bytes()
    require(pin(raw) == COMPILED)
    report = json.loads(raw)
    require(
        report["finished"]
        and not report["uses"]
        and report["paired"] == list(compiled.PINS)
    )
    folder = t.private(PRIVATE / ("h9-compiled-" + report["key"]))
    require(t.read(folder, "finished.json") == encode(report))
    raw = t.read(folder, "owners-" + report["receipt"] + ".json")
    require(pin(raw) == report["receipt"])
    owners = json.loads(raw)
    with measure("paired_and_library"):
        project, root, origin, plans = compiled.p.inputs()
        tasks = compiled.paired(plans, origin)
        built = json.loads(t.read(root, "inventory.json"))
        require(
            pin(encode(built))
            == json.loads((OUT / "h9_build1.json").read_bytes())["verified"]
        )
        require(owners.keys() == tasks.keys() and len(tasks) == 651)
    print("paired", len(tasks), flush=True)
    with measure("owners"):
        ids = set()
        closure = set()
        for path, item in owners.items():
            guard()
            proof = t.read(folder, item["output"])
            require(
                v.project_owner.parse(
                    proof, tasks[path], path[:-5].replace("/", "."), built
                )
                == item
            )
            require(
                item["ok"] == sorted(x[-1] for x in tasks[path].values())
                and ids.isdisjoint(item["ok"])
            )
            ids.update(item["ok"])
            closure.update(item["native"])
        require(len(ids) == report["matched"] == 1790)
        prior, old, paths = v.w.paired(PRIVATE, guard, project)
        require(ids.isdisjoint(old))
    with measure("dependency_rights"):
        header = (r.audit.rec.ROOT / "rights88.json").read_bytes()
        require(pin(header) == r.RIGHTS)
        review = json.loads(header)
        store = t.private(
            PRIVATE
            / (
                "geometry-rights88-"
                + pin(encode([review["review"], review["reviewer"]]))
            )
        )
        raw = t.read(store, "index.json")
        require(pin(raw) == review["index"])
        index = json.loads(raw)
        counts = Counter()
        for path in sorted(closure):
            guard()
            rec = index[path]
            require(
                not rec["uses"]
                and rec["status"] in ("explicit", "supplement", "inherited")
            )
            require(
                rec["source"]
                == built[path]["source"]
                == pin(t.read(origin, rec["source"], 4 << 20))
            )
            target = Path(path).with_suffix(".olean")
            # The old local flag describes the first build only. Verify actual bytes now.
            require(
                rec["compiled"]
                == built[path]["files"][target.name]
                == pin(t.read(root / "library" / target.parent, target.name))
            )
            if rec["header"]:
                require(pin(t.read(store, rec["header"])) == rec["header"])
            counts[rec["status"]] += 1
    print("rights", len(closure), flush=True)
    return project, origin, ids, tasks, prior, counts, pin(encode(sorted(closure)))


def prepare(label):
    project, origin, ids, tasks, prior, counts, ancestry = verify()
    grants = {}
    all_rows = []
    seen = set()
    statuses = Counter()
    with measure("grants"):
        for i, spec in enumerate(link.SCOPES):
            guard()
            rows, pair = link.linked(PRIVATE, guard, spec)
            require(pin(encode(pair)) == v.w.replay.PAIRS[i])
            cohort = spec[0]
            grants[cohort] = pair
            for review in rows[0][4]["source_reviews"].values():
                v.project_owner.notices(PRIVATE, project, review)
            for q, x, review, file, _, _, lexical in rows:
                guard()
                uid = q["example_id"]
                require(uid not in seen)
                seen.add(uid)
                if uid not in ids:
                    continue
                require(
                    lexical == "lexical_pass"
                    and file["license"] == "Apache-2.0"
                    and file["attribution"]
                    and not review["teacher"]
                )
                require(
                    tasks[x["path"]][x["name"]]
                    == [pin(encode(q["type"])), sorted(x["axioms"]), uid]
                )
                raw = t.read(origin, file["sha256"])
                require(pin(raw) == file["sha256"])
                proof = link.original_offer.render(q, raw, x, review)
                source = link.source_lm.project(proof)
                head, body = proof[0]["input_lean"], proof[0]["target_lean"]
                require(
                    proof[0]["example_id"] == uid
                    and source[0]["input_lean"] == head + body
                    and source[0]["target_lean"] is None
                )
                require(pin((head + body).encode()) == proof[1]["original_sha256"])
                if not all(
                    formal(z) and link.original_offer.clean_checked_original(z, cohort)
                    for z in (head, body, head + body)
                ):
                    statuses["formal_hold"] += 1
                    continue
                all_rows.append((cohort, proof, source))
                statuses["ready_for_dedup"] += 1
            print("joined", i, flush=True)
        require(
            len(seen) == 3493
            and ids <= seen
            and pin(encode(grants)) == prior["grants"]
            and sum(statuses.values()) == 1790
        )
    dest = t.directory(PRIVATE, "h9-next-views-" + label)
    files = {}
    for idx, kind, role in [
        (1, "original", "proof_supervision"),
        (2, "source", "source_lm"),
    ]:
        guard()
        parts = []
        for row in sorted(all_rows, key=lambda x: x[1][0]["example_id"]):
            cohort = row[0]
            example, audit, receipt = row[idx]
            require(
                audit["permitted_use"] == role
                and audit["receipt_sha256"] == pin(encode(receipt))
            )
            batch = f"e-{kind}-{cohort}-20261222-02"
            parts.append(
                encode(
                    [
                        batch,
                        grants[cohort]["grants"][role]["manifest"],
                        example,
                        audit,
                        receipt,
                    ]
                )
                + b"\n"
            )
        payload = b"".join(parts)
        files[role] = t.put(dest, role + ".jsonl", payload)
        require(t.read(dest, role + ".jsonl") == payload)
    evidence = dict(
        pairs=grants,
        compiled=COMPILED,
        ancestry=ancestry,
        review=r.RIGHTS,
        paired=compiled.PINS,
        register=link.hg.REGISTER,
        grants=link.BINDINGS,
        software=sha(Path(__file__)),
        teacher=None,
        license="Apache-2.0",
        files=files,
        counts=dict(statuses),
        training=False,
        uses=[],
        release=False,
    )
    manifest = t.put(dest, "manifest.json", encode(evidence))
    require(t.read(dest, "manifest.json") == encode(evidence))
    return dict(
        manifest=manifest,
        files=files,
        counts=statuses,
        dependency_counts=counts,
        implementation=sha(Path(__file__)),
        compiled=COMPILED,
        admitted=0,
        training=False,
        uses=[],
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(
        label.isdigit()
        and len(os.sched_getaffinity(0)) == 1
        and os.environ["CUDA_VISIBLE_DEVICES"] == ""
    )
    dest = OUT / ("h9_next_views" + label + ".json")
    require(not dest.exists() and not (PRIVATE / ("h9-next-views-" + label)).exists())
    with reserve("eo_h9nextviews", 385, 1):
        with measure("total"):
            report = prepare(label)
        guard()
        immutable(
            dest,
            (
                json.dumps(dict(report, stages=STAGES), sort_keys=True, indent=2) + "\n"
            ).encode(),
        )
