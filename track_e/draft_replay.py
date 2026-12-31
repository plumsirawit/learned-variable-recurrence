"""Local original-context preflight for screened candidates awaiting a proof offer."""

import json
import os
from pathlib import Path
import sys

from . import evidence_join as ej
from .original import check_jobs
from .digest_offer import pin, check


def run(base, private, accepted, manifest, out, vocab):
    from .original_offer import lengths

    candidates = []
    labels = {}
    drafts = {}
    ej.run(private, accepted, base, manifest, drafts)
    jobs = []
    by_label = {}
    for (label, path), rows in sorted(drafts.items()):
        rows.sort(key=lambda q: q["row"]["syntax"]["proof"][1])
        raw = ej.read_source(path)
        for q in rows:
            x = q["row"]["local_receipt"]
            a, b = x["offsets"]
            check(pin(raw[:a]) == x["prefix"] and pin(raw[a:b]) == x["declaration"])
            eid = q["example_id"]
            mid = q["row"]["syntax"]["assignment"][1]
            candidates.append(
                (
                    dict(
                        example_id=eid,
                        input_lean=raw[a:mid].decode(),
                        target_lean=raw[mid:b].decode(),
                    ),
                    None,
                    None,
                )
            )
            labels[eid] = label
            by_label.setdefault(label, set()).add(q["example_id"])
        jobs.append((raw, rows, None, None, None))
    reg = Path(__file__).resolve().parents[1] / "reports/track_e/screening2.json"
    check_jobs(
        base, private, out, jobs, dict(register=pin(reg.read_bytes()), uses=[], profile="draft")
    )
    ok = set(json.loads((out / "ids.json").read_bytes()))
    counts = {k: dict(selected=len(v), verified=len(v & ok)) for k, v in by_label.items()}
    (out / "inventory.json").write_bytes(ej.encode(lengths(candidates, labels, vocab)))
    print(json.dumps(counts))
    (out / "counts.json").write_bytes(ej.encode(counts))


if __name__ == "__main__":
    os.umask(0o077)
    run(*map(Path, sys.argv[1:]))
