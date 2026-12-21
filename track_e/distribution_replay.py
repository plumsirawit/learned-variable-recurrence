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


LONG_REGISTER = "8312927dd73e5ac264033efcf179129dbcbaf7dda93fa76f2ec75c1ca82ea920"
LONG_EVIDENCE = "b53cffb9136eb96ab8983a26d2ba09947dde7f355561e284ea280af21cc7c494"
LONG_SLOTS = {"distlongpilot": 29, "distlongb": 30}


EXTRA_REGISTER = "d39ccb2c07449d13aedcf6a002976f6e20be27cb2bfc29960cac52625d2d0e37"
EXTRA_EVIDENCE = "cf156b4331af2666e5c13b91b999225f215ea26b7b77a7c105ca50841d65e02b"
EXTRA_SLOTS = {"extralane5": 36}


def run(base, private, accepted, vocab, dest, label):
    reports = Path(__file__).resolve().parents[1] / "reports/track_e"
    if label in EXTRA_SLOTS:
        slots, total, register, evidence = EXTRA_SLOTS, 19, EXTRA_REGISTER, EXTRA_EVIDENCE
        reg = pinned(reports / "screening10.json", register)
        cohorts = ej.archive(private / "evidence_p", evidence, "crosswalk16.json.xz", 1)
    elif label in LONG_SLOTS:
        slots, total, register, evidence = LONG_SLOTS, 53, LONG_REGISTER, LONG_EVIDENCE
        reg = pinned(reports / "screening7.json", register)
        cohorts = ej.archive(private / "evidence_m", evidence, "crosswalk13.json.xz", 2)
    else:
        check(label in SLOTS)
        slots, total, register, evidence = SLOTS, 1103, REGISTER, EVIDENCE
        reg = pinned(reports / "screening4.json", register)
        cohorts = ej.archive(private / "evidence_f", evidence, "crosswalk6.json.xz", 2)
    check(reg.keys() == slots.keys())
    by_batch = {c["batch"]: c for c in cohorts}
    check(set(by_batch) == {r["offer"]["batch_id"] for r in reg.values()})
    seen = set()
    for name, slot in slots.items():
        folder = accepted / ("extralanef" if name == "extralane5" else name)
        entry = reg[name]
        selected = screen_subset.load(
            folder, private / f"screening2/additional{slot}.json", entry
        )
        records = digest_offer.validate(entry["offer"], (folder / "screen.jsonl.gz").read_bytes())
        for record in records:
            if record["handle"] in selected:
                check(record["structural"] not in seen)
                seen.add(record["structural"])
        if name == label:
            job = (entry, records, selected, by_batch[entry["offer"]["batch_id"]])
    check(len(seen) == total)
    candidates, ids = replay_selected(base, private, dest, *job, register, label)
    result = dict(
        register=register,
        evidence=evidence,
        replay=pin((dest / "receipt.json").read_bytes()),
        inventory=lengths(candidates, ids, vocab),
        admitted=0,
        uses=[],
    )
    (dest / "result.json").write_bytes(encode(result))


if __name__ == "__main__":
    os.umask(0o077)
    run(*map(Path, sys.argv[1:6]), sys.argv[6])
