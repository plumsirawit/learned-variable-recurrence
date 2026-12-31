"""New candidate screening receipts and offline original-context replay. No student output."""

from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

from . import evidence_join as ej, digest_offer, screen_subset
from .digest_offer import check, pin, encode
from .original import check_jobs, pinned
from .original_offer import lengths

REGISTER = "b5701eb326303a27d59fc2a0b526b722c1aa1b3f4f8ba9dca4ad77eeb82953b4"
EVIDENCE = "975442aecf5df290de39d613674101d60f903e0b565f4e65a1c62706a4f0d17a"
STRATEGIES = {
    "ab173626d59a921f97b2f469fa6aca3ed5ebe0fdc8f1a661f17cc7909292326a": 298,
    "94a95fbe6d72ebfda12f635123baf7f3e7d3f6ffd49884e9efd1cb1d5de78e30": 297,
}


def groups(rows, selected):
    check(len(rows) == len({r["origins"][1] for r in rows}) == 595)
    check(Counter(r["origins"][0] for r in rows) == STRATEGIES)
    chosen = Counter(r["origins"][0] for r in rows if r["handle"] in selected)
    check(all(chosen[k] in (0, n) for k, n in STRATEGIES.items()))
    return chosen


def run(base, private, accepted, vocab, dest):
    reg = pinned(Path(__file__).resolve().parents[1] / "reports/track_e/screening3.json", REGISTER)
    selected = {}
    records = {}
    for n, label in enumerate(["volume", "incidence"], 5):
        folder = accepted / label
        selected[label] = screen_subset.load(
            folder, private / f"screening2/additional{n}.json", reg[label]
        )
        records[label] = digest_offer.validate(
            reg[label]["offer"], (folder / "screen.jsonl.gz").read_bytes()
        )
    strategy = groups(records["incidence"], selected["incidence"])
    (c,) = ej.archive(private / "evidence_e", EVIDENCE, "crosswalk5.json.xz", 1)
    candidates, ids = replay_selected(
        base,
        private,
        dest,
        reg["volume"],
        records["volume"],
        selected["volume"],
        c,
        REGISTER,
        "volume",
    )
    result = dict(
        strategy_groups=strategy,
        volume=lengths(candidates, ids, vocab),
        evidence=EVIDENCE,
        register=REGISTER,
        replay=pin((dest / "receipt.json").read_bytes()),
        admitted=0,
        uses=[],
    )
    (dest / "result.json").write_bytes(encode(result))
    print(json.dumps(result))


def replay_selected(base, private, dest, entry, records, selected, c, register, label):
    offer = entry["offer"]
    check(
        c["batch"] == offer["batch_id"]
        and c["staging"] == offer["staging_sha256"]
        and c["projection"] == offer["projection_sha256"]
    )
    index = {r["handle"]: r for r in records}
    root = base / "lean-4.37.0-rc2-linux"
    jobs = defaultdict(list)
    candidates = []
    ids = {}
    for q in c["strict"]:
        u = q["evidence"]["handle"]
        x, r, f = ej.match(q, index.pop(u), c)
        check(
            r["origin"] == "leanprover/lean4"
            and offer["source_revisions"][r["origin"]] == x["revision"]
        )
        if u not in selected:
            continue
        check(selected.pop(u) == ej.digest(q["evidence"]))
        check(pin(ej.read_source(root / "LICENSE")) == r["license"])
        path = ej.source_path(x["path"], r["origin"], {r["origin"]: root}, set())
        raw = ej.read_source(path)
        ej.reconstruct(q, x, r, f, raw, [])
        jobs[path].append(q)
        start, end = x["offsets"]
        mid = q["row"]["syntax"]["assignment"][1]
        eid = q["example_id"]
        candidates.append(
            (
                dict(
                    example_id=eid,
                    input_lean=raw[start:mid].decode(),
                    target_lean=raw[mid:end].decode(),
                ),
                None,
                None,
            )
        )
        ids[eid] = "draft"
    check(not index and not selected and len(ids) == len(candidates) == entry["retained"])
    work = []
    for path, qs in sorted(jobs.items()):
        qs.sort(key=lambda q: q["row"]["syntax"]["proof"][1])
        work.append((ej.read_source(path), qs, None, None, None))
    check_jobs(
        base, private, dest, work, dict(register=register, uses=[], profile=label + "-draft")
    )
    verified = set(json.loads((dest / "ids.json").read_bytes()))
    check(verified <= ids.keys())
    for eid in verified:
        ids[eid] = "replayed"
    return candidates, ids


if __name__ == "__main__":
    os.umask(0o077)
    run(*map(Path, sys.argv[1:]))
