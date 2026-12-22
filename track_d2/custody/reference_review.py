"""Offline tabulation of already logged alerts. No matching, example output or decisions."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, "/app")
from features import finish, file_hash, h
from h9 import check, load, checked


def review():
    check(not any(Path(p).exists() for p in ("/key", "/index", "/prepare", "/contest", "/offer")))
    with open("/positions", "rb") as f:
        origins = {(handle, binding): tags for handle, binding, tags in map(json.loads, f)}
    check(len(origins) == 10789)
    counts, held = Counter(), Counter()
    for batch in range(8):
        root = Path(f"/batch{batch}")
        r, c = load(root, "receipt.json"), load(root, "input.json")
        check(r["input"] == h(c) and r["binding"] == c["binding"])
        with checked(root, c, "members") as f:
            rows = list(map(json.loads, f))
        flags = [set() for _ in rows]
        with checked(root, r, "referrals") as f:
            for raw in f:
                kind, i, *identifier, bits = json.loads(raw)
                if bits & 8:
                    check(kind == "type" and len(identifier) == 1)
                    flags[i].add(identifier[0])
                if bits & 7:
                    flags[i].add("similarity")
        with checked(root, r, "dispositions") as f:
            for row, hits, result in zip(rows, flags, map(json.loads, f), strict=True):
                check(result[:-1] == [row[k] for k in ("handle","binding","family","role")])
                counts[result[-1]] += 1
                tags = origins.pop((row["handle"],row["binding"]))
                names = row["names"]
                check(len(names) == len(tags) + 1 and set(tags) <= set("SPB"))
                if result[-1] != "hold":
                    continue
                matches = {tag for n, tag in zip(names[1:], tags, strict=True) if n in hits}
                if not matches:
                    continue
                origin = "proof_only" if matches == {"P"} else "statement_present"
                held[origin] += 1
                if "similarity" not in hits:
                    held["no_similarity_" + origin] += 1
                    if names[0] not in hits and origin == "proof_only":
                        held["sole_proof_reference_channel"] += 1
    check(not origins and counts == {"hold":9738, "screen_negative":1049, "target_overlap":2})
    check(held["proof_only"] + held["statement_present"] == 9523)
    check(held["no_similarity_proof_only"] + held["no_similarity_statement_present"] == 6868)
    safe = {k: v for k, v in held.items() if v >= 20 and k != "sole_proof_reference_channel"}
    # Suppress small cells and their complements, including near-identical cross tabs.
    for prefix, n in (("", 9523), ("no_similarity_", 6868)):
        if min(held[prefix+"proof_only"], n-held[prefix+"proof_only"]) < 20:
            safe.pop(prefix+"proof_only", None)
            safe.pop(prefix+"statement_present", None)
            safe[prefix+"dominant_ge_99_percent"] = (
                "proof_only" if held[prefix+"proof_only"] > n/2 else "statement_present")
    finish(dict(schema="h9-reference-origin/1", aggregate=safe, counts=counts,
                inputs=file_hash("/positions"), manual_pairs=0, model_uses=[],
                scoring=False, training_authorization=False), [])


if __name__ == "__main__":
    review()
