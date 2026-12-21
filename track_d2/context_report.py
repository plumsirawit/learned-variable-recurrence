"""Reconcile the detached-proof and answer-blind goal audits. Publish counts only."""

from collections import Counter
import json
from pathlib import Path

from . import context_check, detached_initial, initial, qualified
from .corpus import sha
from .import_pairs import confirmed
from .night import active, OUT
from .policy_v4 import SOURCES, binding
from .release import stamp
from .release_audit import write


def read(label, spec, order, key):
    directory = OUT / label
    path = directory / "receipt.json"
    receipt = json.loads(path.read_bytes())
    rows = directory / "rows.jsonl"
    spec = dict(spec, **binding(), order=stamp(order), uses=[], release_approved=False)
    if (
        any(receipt[k] != v for k, v in spec.items())
        or receipt["requested"] != len(order)
        or receipt["rows"] != sha(rows)
    ):
        raise ValueError("binding")
    with rows.open() as f:
        data = list(map(json.loads, f))
    if (
        [r["parent"] for r in data] != order
        or Counter(r["status"] for r in data) != receipt["counts"]
        or key(data) != receipt["by_local" if "typed" in spec else "multi"]
    ):
        raise ValueError("cohort")
    return sha(path), data


def local(rows):
    return Counter(("local_" if r["local_reference"] else "other_") + r["status"] for r in rows)


def multi(rows):
    return Counter(r["status"] for r in rows if r["steps"] > 1)


def main():
    active()
    chain, items = initial.roster()
    typed, targets = confirmed()
    with (SOURCES / "direct.jsonl").open() as f:
        order = sorted(
            (u for k, u, x, y in map(json.loads, f) if k == "whole"),
            key=lambda u: stamp(["context", u]),
        )
    ids = sorted(items, key=lambda u: stamp(["initial", u]))
    if not (len(set(order)) == len(order) == 7755 and set(ids) <= set(order) and len(ids) == 3289):
        raise ValueError("coverage")
    pins = {}
    proofs = []
    spec = dict(
        typed=typed,
        tests=7,
        parser=context_check.BUILD,
        lean_source=context_check.SRC,
        checker=sha(Path(qualified.__file__)),
        probe=qualified.BUILD,
        code=sha(Path(context_check.__file__)),
    )
    for name, sub in [("context2_pilot", order[:128]), ("context2_rest", order[128:])]:
        pins[name], rows = read(name, spec, sub, local)
        proofs.extend(rows)
    for r in proofs:
        u = r["parent"]
        if r["local_reference"] != any(o is None for _, o in targets[u]["prior"]):
            raise ValueError("prior")
        if r["status"] == "matched" or r["status"].startswith("changed_"):
            if r["cold"]["status"] != "clean" or r["evidence"] == stamp([]):
                raise ValueError("confirmation")
    goals = []
    spec = dict(
        chain=chain,
        tests=6,
        probe=initial.BUILD,
        lean_source=initial.SRC,
        code=sha(Path(initial.__file__)),
        population=len(ids),
    )
    for name, sub in [("initial_pilot", ids[:64]), ("initial_rest", ids[64:])]:
        pins[name], rows = read(name, spec, sub, multi)
        goals.extend(rows)
    isolated = []
    spec = detached_initial.spec(chain)
    spec.update(population=len(ids))
    for name, sub in [("detached_pilot", ids[:64]), ("detached_rest", ids[64:])]:
        pins[name], rows = read(name, spec, sub, multi)
        isolated.extend(rows)
    proof_status = {r["parent"]: r["status"] for r in proofs}
    triples = Counter()
    for full, short in zip(goals, isolated, strict=True):
        u = full["parent"]
        if u != short["parent"]:
            raise ValueError("pairing")
        triples["/".join((full["status"], short["status"], proof_status[u]))] += 1
    for r in goals + isolated:
        u = r["parent"]
        if (
            (r["steps"], r["expected"]) != items[u][-2:]
            or (r["status"] == "matched") != (r["observed"] == r["expected"])
            or (r["status"] in {"matched", "different"}) != (r["observed"] is not None)
        ):
            raise ValueError("observation")
    report = dict(
        **binding(),
        receipts=pins,
        code=sha(Path(__file__)),
        uses=[],
        release_approved=False,
        detached=dict(
            total=len(proofs),
            public_section=sum(r["public_scope"] for r in proofs),
            counts=Counter(r["status"] for r in proofs),
            by_local=local(proofs),
            on_chains=Counter(r["status"] for r in proofs if r["parent"] in items),
            cli_calls=sum(r["cold"] is not None for r in proofs),
        ),
        headers=dict(
            total=len(isolated),
            counts=Counter(r["status"] for r in isolated),
            multi=multi(isolated),
            prefix_header_proof=triples,
        ),
        initial=dict(
            total=len(goals),
            counts=Counter(r["status"] for r in goals),
            multi=multi(goals),
            distinct_expected=len(set(r["expected"] for r in goals)),
            distinct_matched=len(set(r["expected"] for r in goals if r["status"] == "matched")),
        )
    )
    active()
    write(OUT / "context_summary.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
