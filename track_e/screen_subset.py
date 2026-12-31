"""Cross-check local immutable candidate-only returns prior to proof evidence joins."""

from pathlib import Path
import json
from .digest_offer import check, pin, parse, receive, validate


def join(rows, subset):
    candidates = {r["handle"]: r for r in rows}
    used = set()
    selection = {}
    for u, b, f, role in subset:
        check(role == "proof_supervision" and u in candidates and u not in selection)
        row = candidates[u]
        check((b, f, role) == (row["binding"], row["family"], row["role"]))
        check(row["structural"] not in used)
        used.add(row["structural"])
        selection[u] = b
    return selection


def load(folder, path, entry):
    meta = receive(folder, entry["manifest"])
    raw = path.read_bytes()
    check(pin(raw) == entry["subset"] and raw.endswith(b"\n"))
    result = parse(raw[:-1])
    check(set(result) == set("schema manifest binding comparison rows uses".split()))
    check(result["schema"] == "candidate-subset/2" and result["uses"] == [])
    check(result["comparison"] == entry["comparison"] and result["binding"] == meta["binding"])
    check(result["manifest"] == entry["manifest"] and len(result["rows"]) == entry["retained"])
    rows = validate(entry["offer"], (folder / "screen.jsonl.gz").read_bytes())
    return join(rows, result["rows"])


if __name__ == "__main__":
    import argparse

    a = argparse.ArgumentParser()
    a.add_argument("cohort")
    a.add_argument("source", type=Path)
    a.add_argument("return_path", type=Path)
    args = a.parse_args()
    reports = Path(__file__).resolve().parents[1] / "reports/track_e"
    register = (reports / "screening2.json").read_bytes()
    check(
        pin(register)
        == json.loads((reports / "lineage.json").read_bytes())["screened_offers"]["sha256"]
    )
    print(len(load(args.source, args.return_path, json.loads(register)[args.cohort])))
