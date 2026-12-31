"""Join three frozen ExactOverlaps cohorts against the producer register, without new grants."""

from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tokenizers import Tokenizer
from track_e import axel_review as review, transport as t
from track_e.digest_offer import encode, pin
from . import scale_store as s
from .formalmath_fallback import SNAPSHOT
from .cpu_budget import REPORTS, reserve
from .native87 import guard, PRIVATE, sha
from .shards import require, HEADER

REGISTER = "f8d8e333b9f34e07535627322dab20d3f86c89960333713034f8e0f87b46fab8"
REV = "be210f2eed65f68a75c31b5d0552a77eb9ba13f5"
SOURCE = "1585e00d322f1ed7742d7a585b2e1c9f6f0dcb9f"


def reconcile():
    guard()
    raw = subprocess.check_output(
        [
            "git",
            "--no-replace-objects",
            "--git-dir=" + str(PRIVATE / "producer.git"),
            "show",
            REV + ":docs/track_e/FORMALMATH_SOURCE_REGISTER.json",
        ],
        timeout=10,
    )
    require(pin(raw) == REGISTER)
    doc = json.loads(raw)
    require(
        doc["snapshot"] == SNAPSHOT
        and not doc["release_approved"]
        and not doc["training_authorization"]
        and not doc["uses"]
    )
    m, offers = s.verified()
    tok = Tokenizer.from_file(str(s.BASE / "tokenizer.json"))
    claims, decisions, _ = review.review(PRIVATE, guard, s.formal)
    parents = [s.screened_verify.CURRENT, *(v["pin"] for v in s.OFFERS.values())]
    seen = set()
    totals = Counter()
    entries = {}
    specs = [
        review.g.e.EXPANSION,
        *[x for x in review.g.BATCHES if x[1] == review.PROJECT],
    ]
    require(len(specs) == 3)
    for spec in specs:
        label = spec[0]
        rows, receipt = review.g.selected(PRIVATE, guard, spec)
        entry = rows[0][5]
        pair = {}
        for name in [label, "source_" + label]:
            guard()
            role = "whole" if name == label else "source"
            record = doc["cohorts"][name]
            (source,) = record["sources"]
            offer = offers[name]
            require(record["role"] == ("proof" if name == label else "source_lm"))
            require(
                record["offer_manifest_sha256"] == entry["manifest"]
                and record["producer_commit"]
                == offer["producer"]
                == receipt["producer"]
            )
            require(
                source["revision"] == SOURCE
                and source["observed_file_licenses"] == [offer["license"]] == ["MIT"]
            )
            require(
                source["teacher_status"] == "none_reported"
                and source["teacher_commitment"] is None
            )
            require(source["original_proof_replay"] and offer["replay"][-1] == claims)
            require(
                all(
                    q["row"]["parent"] == source["source_review_sha256"]
                    and r["license"] == source["root_grant_sha256"]
                    for q, x, r, *_ in rows
                )
            )
            require(
                offer["offer"] == receipt["manifests"][offer["uses"][0]]
                and offer["retained"] == len(rows)
            )
            i = parents.index(s.OFFERS[name]["pin"])
            left, right = s.paths(name)
            require(
                all(
                    t.read(left, k) == t.read(right, k)
                    for k in [
                        "manifest.json",
                        "direct.jsonl",
                        "ancestry.jsonl",
                        "audit.json",
                    ]
                )
            )
            require(pin(t.read(left, "audit.json")) == offer["audit"])
            data = bytearray()
            ids = set()
            labels = 0
            for _, batch in s.stream(left / "direct.jsonl", i, tok, m["controls"], 0):
                for kind, key, body, start in batch:
                    require(kind == role and key not in ids)
                    ids.add(key)
                    data.extend(HEADER.pack(len(body) // 2, start))
                    data.extend(body)
                    labels += len(body) // 2 - start if start else 0
            require(len(ids) == offer["admitted"] == decisions[label]["ready"])
            for store in [s.FRESH, s.STAGED]:
                root = s.private(s.ROOT / store)
                payload = t.read(root, SNAPSHOT)
                require(pin(payload) == SNAPSHOT)
                pack = json.loads(payload)
                require(
                    pack["parents"] == parents
                    and pack["config"]["tokenizer"] == m["tokenizer"]
                )
                (chunk,) = [item for item in pack["chunks"] if item[0] == i]
                require(
                    chunk == [i, role, pin(data), len(ids)]
                    and t.read(root, chunk[2]) == data
                )
            pair[role] = ids
            if role == "source":
                totals.update(
                    dense_bpe=len(data) // 2 - (HEADER.size // 2 + 1) * len(ids)
                )
            else:
                totals.update(answer_bpe=labels - len(ids), supervised_with_eos=labels)
        require(
            pair["whole"] == pair["source"] and not seen.intersection(pair["whole"])
        )
        seen.update(pair["whole"])
        entries[label] = dict(
            candidate_types=record["candidate_types"],
            selected=len(rows),
            verified=len(pair["whole"]),
        )
        totals.update(entries[label])
    require(
        len(seen) == totals["verified"] == 195 and totals["candidate_types"] == 1140
    )
    guard()
    return dict(
        snapshot=SNAPSHOT,
        register=REGISTER,
        producer_reviewed=REV,
        source=SOURCE,
        claims=claims,
        implementation=sha(Path(__file__)),
        cohorts=entries,
        totals=totals,
        redistribution_cleared=0,
        new_admissions=0,
        exported=False,
        fresh_replay=False,
        release=False,
        training=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = REPORTS / "e_opt" / ("fm_overlap" + label + ".json")
    require(not target.exists())
    with reserve("eo_fmoverlap", 155, 2):
        result = reconcile()
        with target.open("x") as f:
            json.dump(result, f, sort_keys=True, indent=2)
            f.write("\n")
