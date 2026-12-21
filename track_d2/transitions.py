"""Regenerate proof-local tactic evidence. Only authorized, immutable training files can be inputs."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys

from .corpus import sha
from .f2_data import goal, formal
from .night import OUT, active
from .cohort3 import documents as approved, binding
from .release import stamp
from .release_audit import write
from .replay import ALLOWED, LEAN, LIBS

PROBE = OUT / "trans3"
BUILD = "106c01193ba7974d670a469586928c0e1acc9d43f48e1238c814452b1100c8f8"
SRC = "4198de24f321272434e9298466d73c3d346233fa479a51fd2833c8899aae9185"
BY = "Lean.Parser.Term.byTactic"
SEQ = {
    "Lean.Parser.Tactic.tacticSeq",
    "Lean.Parser.Tactic.tacticSeq1Indented",
    "Lean.Parser.Tactic.tacticSeqBracketed",
    "by",
    BY,
    "Lean.cdotTk",
}


def probe(raw, stops):
    active()
    if not stops or "\0" in raw or sha(PROBE) != BUILD:
        raise ValueError("tool or source mismatch")
    root = LEAN.parent.parent
    try:
        res = subprocess.run(
            ["prlimit", "--as=34359738368", "--cpu=110", "--", str(PROBE)],
            input=",".join(map(str, sorted(stops))) + "\0" + raw,
            env=dict(
                LEAN_SYSROOT=str(root),
                LEAN_PATH=LIBS,
                LEAN_NUM_THREADS="1",
                PATH=str(LEAN.parent) + ":/usr/bin:/bin",
            ),
            cwd=OUT,
            capture_output=True,
            text=True,
            timeout=140,
        )
    except subprocess.TimeoutExpired:
        return "timeout", []
    if res.returncode:
        return "elaboration_error", []
    lines = res.stdout.split("\n")
    if lines[-2:] != ["D2_FINISH " + str(len(stops)), ""]:
        return "incomplete", []
    events = []
    for line in lines[:-2]:
        if line.startswith("D2_STEP "):
            ev = json.loads(line[8:])
            if ev["stop"] not in stops or not 0 <= ev["start"] < ev["end"] <= ev["stop"]:
                return "unmatched", []
            events.append(ev)
    return "ok", events


def trace(text, offset, row, events):
    # Follow only a complete top-level 'by' proof. Match source, goal IDs,
    # and rendered goals at each boundary. Never turn focused subgoals into closures.
    body = row["body"]
    begin = offset + len(row["head"].encode()) + len(body.encode()) - len(body.lstrip().encode())
    stop = offset + len((row["head"] + body).encode())
    roots = [r for r in events if r["kind"] == BY and r["start"] == begin and r["end"] == stop]
    if len(roots) != 1:
        return "root", None
    root = roots[0]
    if (
        root["out"]
        or root["after"]
        or len(root["in"]) != 1
        or not set(root["axioms"]) <= ALLOWED
        or not (root["name"] == row["name"] or root["name"].endswith("." + row["name"]))
    ):
        return "parent", None
    pos = begin + 2
    before, ids = root["before"], root["in"]
    steps = []
    while pos < stop:
        # Only consume whitespace in the gap. Keep layout in the byte offsets.
        while pos < stop and text[pos] in b" \t\n\r":
            pos += 1
        viable = [
            r
            for r in events
            if r["kind"] not in SEQ
            and r["start"] == pos
            and r["name"] == root["name"]
            and r["end"] <= stop
            and r["in"] == ids
            and r["before"] == before
            and r["end"] > pos
        ]
        if not viable:
            return "gap", None
        end = max(r["end"] for r in viable)
        best = [r for r in viable if r["end"] == end]
        if len({(r["after"], tuple(r["out"])) for r in best}) != 1:
            return "ambiguous", None
        act = text[pos:end].decode()
        nxt = best[0]
        after = nxt["after"]
        if (
            not formal(act)
            or not goal(before.strip())
            or (after and not goal(after.strip()))
            or bool(after) != bool(nxt["out"])
            or not ids
            or before == after
        ):
            return "filter", None
        steps.append(
            dict(
                start=pos - offset,
                end=end - offset,
                before=before.strip(),
                after=after.strip(),
                action=act,
                kind=nxt["kind"],
                incoming=ids,
                outgoing=nxt["out"],
            )
        )
        pos = end
        before, ids = after, nxt["out"]
    if before or ids or not steps:
        return "open", None
    return "chain", dict(
        parent=row["id"], offset=offset, axioms=sorted(root["axioms"]), steps=steps
    )


def extract(doc):
    i, raw, rows = doc
    text = raw.encode()
    offsets = [0]
    for line in raw.splitlines(True):
        offsets.append(offsets[-1] + len(line.encode()))
    lookup = {}
    for r in rows:
        if not re.match(r"\s*by\b", r["body"]):
            continue
        a = offsets[r["line"] - 1]
        s = (r["head"] + r["body"]).encode()
        if text[a : a + len(s)] != s or a + len(s) in lookup:
            raise ValueError("span drift")
        lookup[a + len(s)] = (a, r)
    if not lookup:
        return i, "empty", Counter(), []
    status, events = probe(raw, lookup)
    if status != "ok":
        return i, status, Counter(unavailable=len(lookup)), []
    grouped = {k: [] for k in lookup}
    for ev in events:
        grouped[ev["stop"]].append(ev)
    counts = Counter()
    kept = []
    for stop, (start, row) in lookup.items():
        reason, chain = trace(text, start, row, grouped[stop])
        counts[reason] += 1
        if chain:
            kept.append(chain)
    return i, status, counts, kept


def main(label, role, start, end, workers):
    active()
    src = Path(__file__).with_name("Transitions.lean")
    if (
        sha(src) != SRC
        or sha(PROBE) != BUILD
        or not re.fullmatch("[a-z0-9_]+", label)
        or not 1 <= workers <= 10
        or not 0 <= start < end <= 2771
    ):
        raise ValueError("pin or bounds")
    dest = OUT / label
    dest.mkdir(mode=0o700)
    docs = sorted(approved({role}), key=lambda d: stamp(d[0]))
    if end > len(docs):
        raise ValueError(f"out of bounds for {len(docs)} documents")
    jobs = docs[start:end]
    spec = dict(
        **binding(),
        probe=BUILD,
        lean_source=SRC,
        checker=sha(Path(__file__)),
        role=role,
        start=start,
        end=end,
        documents=len(docs),
        order=stamp([j for j, _, _ in jobs]),
        data_review="QUARANTINE",
        uses=[],
        teacher=None,
        release_approved=False,
    )
    write(dest / "spec.json", spec)
    documents = Counter()
    parents = Counter()
    actions = 0
    path = dest / "chains.jsonl"
    with ThreadPoolExecutor(workers) as pool, path.open("x") as out:
        for n, (index, status, counts, chains) in enumerate(pool.map(extract, jobs), 1):
            active()
            documents[status] += 1
            parents.update(counts)
            actions += sum(len(c["steps"]) for c in chains)
            print(
                json.dumps(
                    dict(index=index, status=status, counts=counts, chains=chains),
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                file=out,
                flush=True,
            )
            if n % 100 == 0:
                print(n, documents, parents, actions, flush=True)
    report = dict(spec, files=documents, parents=parents, steps=actions, rows=sha(path))
    write(dest / "receipt.json", report)
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3], *map(int, sys.argv[3:]))
