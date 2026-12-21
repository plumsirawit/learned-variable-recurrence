"""Reconcile only historical training controls with the positive v3 raw-source identities."""

from collections import Counter
import json
from pathlib import Path
from statistics import median

from .cohort3 import SOURCES, binding
from .corpus import sha
from .e_review import reviewed
from .night import active, OUT
from .release import stamp
from .replay import SAFE, ALLOWED


def outcome(record):
    checks = record["checks"]
    if not 1 <= len(checks) <= 2 or checks[-1]["status"] != record["status"]:
        raise ValueError("receipt")
    if record["status"] != "pass":
        return None
    if (
        len(checks) != 2
        or any(x["status"] != "pass" for x in checks)
        or checks[0]["source"] == checks[1]["source"]
        or checks[0]["signature"] != checks[1]["signature"]
        or set(checks[0]["signature"]["axioms"]) - ALLOWED
    ):
        raise ValueError("false close")
    return checks[0]["signature"]["target"]


def report():
    active()
    reviewed(SOURCES, "supervision")
    allowed = {
        k
        for k, p in json.loads((SOURCES / "direct-parents.json").read_bytes()).items()
        if p["role"] == "sft"
    }
    pins = []
    parents = []
    seconds = []
    closures = Counter()
    attempts = Counter()
    stats = Counter()
    for folder, first, end in [("iso_pilot", 0, 16), ("iso_rest", 16, 512)]:
        root = OUT / folder
        proof = json.loads((root / "receipt.json").read_bytes())
        if (
            proof["rows"] != sha(root / "rows.jsonl")
            or proof["start"] != first
            or proof["end"] != end
            or proof["uses"]
            or proof["checker"] != sha(Path(__file__).with_name("isolated.py"))
            or proof["tests"]
            != dict(
                positive=1,
                negative=3,
                grammar_rejections=8,
                isolation=1,
                tool="e318903862396f96de3df57264e0158682b952fd3fb53ac23d876413e7b30f71",
            )
        ):
            raise ValueError("evidence changed")
        pins.append(sha(root / "receipt.json"))
        for line in (root / "rows.jsonl").read_text().splitlines():
            row = json.loads(line)
            uid = row["parent"]
            target = outcome(row["reference"])
            if uid not in allowed or not target:
                raise ValueError("unverified reference")
            parents.append(uid)
            acts = row["attempts"]
            if not acts or tuple(r["action"] for r in acts) != SAFE[: len(acts)]:
                raise ValueError("action order")
            for i, r in enumerate(acts):
                result = outcome(r)
                attempts[r["action"]] += 1
                stats["search_calls"] += len(r["checks"])
                if r["status"] == "timeout":
                    stats["timeout"] += 1
                if result:
                    if target != result or i + 1 != len(acts) or row["wall"] > 90:
                        raise ValueError("credit")
                    closures[r["action"]] += 1
                elif r["status"] != "rejected" and r["status"] != "timeout":
                    raise ValueError("inspect failure")
            seconds.append(row["wall"])
        if len(parents) != end or stamp(parents[first:end]) != proof["order"]:
            raise ValueError("pilot coverage")
    if len(set(parents)) != 512:
        raise ValueError("duplicate")
    return dict(
        v3_source=binding()["source"],
        receipts=pins,
        training_controls=len(parents),
        reference_calls=2 * len(parents),
        total_calls=stats["search_calls"] + 2 * len(parents),
        attempts=attempts,
        successful_roots=sum(closures.values()),
        first_success=closures,
        search_seconds=sum(seconds),
        median_search_seconds=median(seconds),
        longest_search_seconds=max(seconds),
        **stats,
        student_calls=0,
        uses=[],
        independent_evaluation=False
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
