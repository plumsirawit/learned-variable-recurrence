"""Bind the exact supervised proof population to complete and cold compiler records."""

from collections import Counter
import json
from pathlib import Path
import sys
from . import cold_scope, qualified, target_pairs
from .cohort3 import binding, SOURCES
from .corpus import sha
from .frontier import digest, inputs, MANIFEST
from .f2_scan import read, F
from .import_pairs import confirmed
from .night import active, OUT
from .release import stamp
from .release_audit import write
from .replay import prefix, ALLOWED
from .typed_census import read_receipt


def verify_sources(records, pairs, fresh):
    # Historical audit only. Join immutable receipts against original repository
    # spans without authorizing or loading a withdrawn tokenized pack.
    register = SOURCES / "direct-parents.json"
    if sha(register) != "5a9cdba0458256d9906999e52dbe6ade246d6788b082b4ac807e20bba92986b0":
        raise ValueError("scope")
    parents = {k: v for k, v in json.loads(register.read_bytes()).items() if v["role"] == "sft"}
    if records.keys() != parents.keys():
        raise ValueError("unexpected keys")
    selected = {v["path"] for v in parents.values()}
    pins = inputs(MANIFEST)
    for j, (path, oid, _) in enumerate(pins):
        if path not in selected:
            continue
        active()
        doc = read(F / "input" / f"{j:04}.json", pins)
        lines = doc["raw"].splitlines(True)
        for r in doc["decls"]:
            uid = r["id"]
            if uid not in parents:
                continue
            spec = parents.pop(uid)
            if spec["path"] != path or spec["oid"] != oid or doc["group"] != "sft":
                raise ValueError("binding")
            binding_check(lines, r, records[uid], pairs.get(uid), fresh[uid])
    if parents:
        raise ValueError("missing source")


def evidence():
    active()
    records = {}
    pairs = {}
    pins = {}
    for group in ("initial", "extra"):
        prev, logs = target_pairs.reviewed_checks(group)
        if records.keys() & prev.keys():
            raise ValueError("overlap")
        records.update(prev)
        good = sorted(u for u, r in prev.items() if r["outcome"] == "pass")[:32]
        cases = good + sorted(u for u, r in prev.items() if r["outcome"] != "pass")
        label = "paired_" + group
        pins[label], spec, rows = read_receipt(
            label,
            "rows.jsonl",
            dict(
                code=sha(Path(target_pairs.__file__)),
                probe=target_pairs.BUILD,
                cohort=group,
                controls=32,
                prefix_logs=logs,
                cases=len(cases),
            ),
        )
        if [r["parent"] for r in rows] != cases:
            raise ValueError("unreconciled")
        pairs.update({r["parent"]: r for r in rows})
    ids = sorted(records, key=lambda u: stamp(["fresh", u]))
    fresh = {}
    for label, keys in (("fresh_pilot", ids[:32]), ("fresh_all", ids[32:])):
        pins[label], spec, rows = read_receipt(
            label,
            "rows.jsonl",
            dict(
                code=sha(Path(cold_scope.__file__)),
                engine=sha(Path(qualified.__file__)),
                probe=qualified.BUILD,
                lean_source=qualified.SRC,
                order=stamp(keys),
                requested=len(keys),
                release_approved=False,
            ),
        )
        if [r["parent"] for r in rows] != keys or Counter(r["status"] for r in rows) != spec[
            "results"
        ]:
            raise ValueError("fresh population")
        fresh.update({r["parent"]: r for r in rows})
    return records, pairs, fresh, pins


def binding_check(lines, row, display, pair, fresh):
    for n in range(2):
        full, name = prefix(lines, row, new=bool(n), preserve=True)
        src = full.removesuffix("#print axioms " + name + "\n")
        if src == full:
            raise ValueError("prefix")
        if n < len(display["checks"]) and display["checks"][n]["source"] != digest(
            full + "#check " + name + "\n"
        ):
            raise ValueError("display")
        if pair and n < len(pair["checks"]) and pair["checks"][n]["source"] != digest(src):
            raise ValueError("flagged case")
        if n and fresh["source"] != digest(src):
            raise ValueError("cold")


def decision(target, display, pair, fresh):
    if not target:
        return "no_portable_original"
    if set(target["axioms"]) - ALLOWED:
        raise ValueError("axioms")
    if fresh["status"] != "ok" or len(fresh["found"]) != 1:
        return "fresh_" + fresh["status"]
    expected = fresh["found"][0]
    suffix = "_dTwo_" + target["parent"][:20]
    if (
        expected["name"] != target["name"] + suffix
        or expected["stop"] != target["stop"] + len(suffix)
        or expected["parent"] != target["parent"]
    ):
        return "fresh_binding"
    for key in ("target", "axioms", "prior"):
        if target[key] != expected[key]:
            return "fresh_changed_" + key
    if display["outcome"] == "pass":
        checks = display["checks"]
        if (
            len(checks) != 2
            or checks[0]["source"] == checks[1]["source"]
            or any(
                r["decision"] != "pass"
                or r["status"] != "clean"
                or r["signature"]["axioms"] != target["axioms"]
                for r in checks
            )
            or checks[0]["signature"] != checks[1]["signature"]
        ):
            raise ValueError("false pass")
    elif not pair:
        raise ValueError("missing recheck")
    if pair:
        if pair["outcome"] != "pass":
            return "recheck_" + pair["outcome"]
        if len(pair["checks"]) != 2 or any(
            r["status"] != "ok" or r["found"] != [ref]
            for r, ref in zip(pair["checks"], [target, expected], strict=True)
        ):
            return "recheck_drift"
    return "ok"


def main(label):
    if label not in {"proof_a", "proof_b"}:
        raise ValueError("destination")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    typed, targets = confirmed()
    records, pairs, fresh, pins = evidence()
    ids = {}
    summary = Counter()
    reasons = Counter()
    verify_sources(records, pairs, fresh)
    for u, display in records.items():
        verdict = decision(targets.get(u), display, pairs.get(u), fresh[u])
        ids[u] = verdict
        summary[display["outcome"] + "_to_" + verdict] += 1
        reasons[verdict] += 1
    if ids.keys() != records.keys() or len(ids) != 15448:
        raise ValueError("scope")
    obj = dict(
        **binding(),
        typed=typed,
        receipts=pins,
        code=sha(Path(__file__)),
        population=len(ids),
        rights="QUARANTINE",
        outcomes=reasons,
        breakdown=summary,
        decisions=write(dest / "decisions.json", ids),
        uses=[],
        release_approved=False,
    )
    write(dest / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
