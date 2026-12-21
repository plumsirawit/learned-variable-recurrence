"""Reconstruct screened Lean distribution proofs for audit only, without student grants."""

import os
import sys
from pathlib import Path
from . import evidence_join as ej, digest_offer, screen_subset
from .digest_offer import check, pin, encode
from .original import pinned
from .original_offer import lengths
from .round2 import replay_selected

REGISTER = "2d32a8e1886aa3c9efc37c60fab63e8e27d7f9a2b9c906c2d25586dc559204df"
EVIDENCE = "14e517f585bcc88d19237f57f05616d5111feabda0fa16fb1a6a0114e0bbade2"
SLOTS = {"replaycore": 7, "replaypartial": 8}


def run(base, private, accepted, vocab, dest, label):
    reg = pinned(Path(__file__).resolve().parents[1] / "reports/track_e/screening4.json", REGISTER)
    cohorts = ej.archive(private / "evidence_f", EVIDENCE, "crosswalk6.json.xz", 2)
    by_batch = {c["batch"]: c for c in cohorts}
    check(set(by_batch) == {r["offer"]["batch_id"] for r in reg.values()})
    seen = set()
    for name, slot in SLOTS.items():
        folder = accepted / name
        entry = reg[name]
        selected = screen_subset.load(folder, private / f"screening2/additional{slot}.json", entry)
        records = digest_offer.validate(entry["offer"], (folder / "screen.jsonl.gz").read_bytes())
        for record in records:
            if record["handle"] in selected:
                check(record["structural"] not in seen)
                seen.add(record["structural"])
        if name == label:
            job = (entry, records, selected, by_batch[entry["offer"]["batch_id"]])
    check(len(seen) == 1103 and label in SLOTS)
    candidates, ids = replay_selected(base, private, dest, *job, REGISTER, label)
    result = dict(
        register=REGISTER,
        evidence=EVIDENCE,
        replay=pin((dest / "receipt.json").read_bytes()),
        inventory=lengths(candidates, ids, vocab),
        admitted=0,
        uses=[],
    )
    (dest / "result.json").write_bytes(encode(result))


if __name__ == "__main__":
    os.umask(0o077)
    run(*map(Path, sys.argv[1:6]), sys.argv[6])
