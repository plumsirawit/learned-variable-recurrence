"""Test original-project proof compatibility separately from portable prefix replay."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

from .amended import load, read_graph
from .build_project import project
from .cohort3 import documents
from .corpus import sha
from .frontier import inputs, MANIFEST, digest, W
from .night import OUT, active
from .project_check import BIN, BUILD, SRC, PROJECT
from .release import stamp
from .release_audit import write
from .release_v4 import CANONICAL, proof_checks
from .replay import ALLOWED, LIBS, LEAN, prefix
from .verify_v5 import MANIFEST as BASE


def probe(path, text, name):
    active()
    stop = len(text.encode()) - 1
    if not text.endswith("\n") or "\0" in text or sha(BIN) != BUILD:
        raise ValueError("probe")
    try:
        result = subprocess.run(
            ["prlimit", "--as=34359738368", "--cpu=110", "--", str(BIN)],
            input=f"{path}\0{stop} {name}\0{text}",
            cwd=OUT,
            text=True,
            capture_output=True,
            timeout=140,
            env=dict(
                LEAN_PATH=LIBS,
                LEAN_NUM_THREADS="1",
                LEAN_SYSROOT=str(LEAN.parent.parent),
                PATH=str(LEAN.parent) + ":/usr/bin:/bin",
            ),
        )
    except subprocess.TimeoutExpired:
        return "timeout", None
    if result.returncode or result.stderr or not result.stdout.endswith("D2_COMPLETE\n"):
        return "error", None
    rows = [
        json.loads(line[10:])
        for line in result.stdout.splitlines()
        if line.startswith("D2_TARGET ")
    ]
    if len(rows) != 1:
        return "missing", None
    r = rows[0]
    if r["stop"] != stop or not ("." + r["name"]).endswith("." + name):
        raise ValueError("binding")
    if set(r["axioms"]) - ALLOWED:
        return "axioms", None
    return "ok", dict(
        name=r["name"],
        stop=stop,
        target=stamp(r["type"]),
        axioms=sorted(r["axioms"]),
        prior=r["prior"],
    )


def controls():
    path = "Mathlib/DTwoSynthetic.lean"
    text = "import Init\nnamespace D\ntheorem checkD : True := by trivial\n"
    first = None
    for name, body, outcome in [
        ("checkD", text, "ok"),
        ("checkD2", text.replace("checkD", "checkD2"), "ok"),
        ("other", text, "missing"),
        ("checkD", text.replace("trivial", "sorry"), "missing"),
        ("checkD", text.replace("True", "False"), "error"),
        (
            "checkD",
            text.replace("namespace D", "namespace D\naxiom fakeD : True").replace(
                "trivial", "exact fakeD"
            ),
            "axioms",
        ),
        ("checkD", text.replace("True", "X = X").replace("trivial", "rfl"), "error"),
    ]:
        status, obs = probe(path, body, name)
        if status != outcome:
            raise ValueError((status, outcome))
        if status == "ok":
            if obs["name"] != "D." + name or first and obs["target"] != first:
                raise ValueError("identity")
            first = obs["target"]
    return 7


def inspect(job):
    path, lines, row, target, why = job
    checked = []
    for new in (False, True):
        text, name = prefix(lines, row, new=new, preserve=True)
        raw = text.removesuffix("#print axioms " + name + "\n")
        suffix = name[len(row["name"]) :]
        if raw == text or not name.startswith(row["name"]) or (new and not suffix):
            raise ValueError("source")
        status, obs = probe(path, raw, name)
        if obs:
            expected = dict(
                name=target["name"] + suffix,
                stop=target["stop"] + len(suffix.encode()),
                **{k: target[k] for k in ("target", "axioms", "prior")},
            )
            for k in expected:
                if expected[k] != obs[k]:
                    status = "changed_" + k
                    break
        checked.append(dict(source=digest(raw), observed=stamp(obs), status=status))
    return dict(
        parent=row["id"],
        portable=why,
        checks=checked,
        status=next(
            (
                label + "_" + r["status"]
                for label, r in zip(("original", "fresh"), checked)
                if r["status"] != "ok"
            ),
            "ok",
        ),
    )


def roster():
    read_graph(3)
    gate, _, proofs = proof_checks()
    p = OUT / "project_all"
    b = OUT / "v5b"
    graph = load(b / "lineage.json")
    if (
        sha(b / "manifest.json") != BASE
        or load(b / "manifest.json")["rights"] != sha(b / "lineage.json")
        or sha(b / "excluded.json") != graph["lineage"][graph["direct"]]["exclusions"]
        or sha(p / "receipt.json") != CANONICAL
        or load(p / "receipt.json")["rows"] != sha(p / "audit.jsonl")
        or digest(project()) != SRC
        or sha(W / "runtime/lakefile.lean") != PROJECT
    ):
        raise ValueError("binding")
    omitted = load(b / "excluded.json")
    chosen = {u for u, r in proofs.items() if r != "ok"}
    if len(chosen) != 612 or any(omitted[u] != proofs[u] for u in chosen):
        raise ValueError("roles")
    with (p / "audit.jsonl").open() as f:
        targets = {
            r["parent"]: r for d in map(json.loads, f) for r in d["found"] if r["parent"] in chosen
        }
    jobs = {}
    pins = inputs(MANIFEST)
    for j, text, rows in documents({"sft"}):
        path = pins[j][0]
        lines = text.splitlines(True)
        for row in rows:
            u = row["id"]
            if u in chosen:
                if (W / "runtime" / path).read_bytes() != text.encode():
                    raise ValueError("origin")
                jobs[u] = (path, lines, row, targets[u], proofs[u])
    if jobs.keys() != chosen:
        raise ValueError("missing")
    order = sorted(jobs, key=lambda u: stamp(["role", u]))
    return dict(
        base=BASE,
        portable_gate=gate,
        project=CANONICAL,
        tool=BUILD,
        settings=PROJECT,
        code=sha(Path(__file__)),
        order=stamp(order),
        uses=[],
        training_authorization=False,
        release_approved=False,
    ), [jobs[u] for u in order]


def main(label):
    active()
    if label not in ("role_control", "role_a", "role_b"):
        raise ValueError("scope")
    pin, jobs = roster()
    pin["controls"] = controls()
    if label == "role_control":
        jobs = jobs[:24]
    else:
        folder = OUT / "role_control"
        pilot = load(folder / "receipt.json")
        if (
            any(pilot[k] != v for k, v in pin.items())
            or pilot["rows"] != sha(folder / "rows.jsonl")
            or pilot["rows"] != "a7a5faf58a4b53eaca049f0aea9d89f70ccbc6383d4acec8e21f4c0133be75b9"
            or pilot["by_reason"]
            != {"no_portable_original_ok": 23, "fresh_changed_target_fresh_changed_target": 1}
        ):
            raise ValueError("check pilot")
    folder = OUT / label
    folder.mkdir(mode=0o700)
    counts = Counter()
    by_reason = Counter()
    path = folder / "rows.jsonl"
    with ThreadPoolExecutor(6) as pool, path.open("x") as f:
        for row in pool.map(inspect, jobs):
            print(json.dumps(row), file=f, flush=True)
            counts[row["status"]] += 1
            by_reason[row["portable"] + "_" + row["status"]] += 1
    pin.update(rows=sha(path), counts=counts, by_reason=by_reason)
    write(folder / "receipt.json", pin)
    print(json.dumps(pin, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
