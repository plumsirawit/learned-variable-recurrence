"""Verify the staged supplement independently without admitting it to an experiment."""

from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
from tokenizers import Tokenizer

from .corpus import sha
from .e_stage import verify_pack
from .f2_data import F, REPORT, formal, evidence
from .f2_overlap import coverage
from .f2_pack import length
from .f2_scan import read
from .frontier import digest, inputs, MANIFEST
from .guard import ROOT
from .night import active, OUT, BASE
from .prefix_audit import check_row
from .rehearse import supervise
from .release import authorize
from .release_audit import write
from .supplement import review


def verify(folder):
    active()
    old = ROOT / "green-2"
    g, m = verify_pack(BASE, old)
    expected = json.loads((REPORT.parent / "night/supplement.json").read_bytes())
    if sha(folder / "manifest.json") != expected.pop("manifest"):
        raise ValueError("supplement changed")
    if json.loads((folder / "manifest.json").read_bytes()) != expected:
        raise ValueError("metadata")
    if (
        sha(folder / "lineage.json") != expected["rights"]
        or sha(folder / "direct.jsonl") != expected["records"]
        or expected["tokenizer"] != m["tokenizer"]
        or expected["decision_code"] != sha(Path(__file__).with_name("supplement.py"))
    ):
        raise ValueError("rights drift")
    doc = json.loads((folder / "lineage.json").read_bytes())
    graph = doc["lineage"]
    if (
        any(graph.get(k) != v for k, v in g["lineage"].items())
        or doc["tokenizer"] != g["tokenizer"]
    ):
        raise ValueError("prior fit drift")
    root = graph[doc["direct"]]
    source = graph[root["parents"][0]]
    notices, sources, held = review()
    if (
        source["sha256"] != sha(folder / "parents.json")
        or source["attribution"] != sha(folder / "notices.json")
        or json.loads((folder / "notices.json").read_bytes()) != notices
        or held != expected["held"]
        or root["sha256"] != expected["records"]
    ):
        raise ValueError("review drift")
    for file, h in expected["files"].items():
        use = "pretraining" if file.startswith("dense") else "supervision"
        k = doc["packs"][file]
        ancestry = authorize(graph, k, use)
        if (
            {doc["direct"], g["tokenizer"]} - ancestry
            or graph[k]["sha256"] != h
            or sha(folder / "packed" / file) != h
        ):
            raise ValueError("pack drift")
    parents = json.loads((folder / "parents.json").read_bytes())
    previous = json.loads((BASE / "direct-parents.json").read_bytes())
    historical = {
        u: dict(role=k, path=p, oid=o, family=f)
        for u, k, p, o, f in map(json.loads, (F / "formal/parents.jsonl").read_text().splitlines())
        if p in notices
    }
    if historical != parents or previous.keys() & parents.keys():
        raise ValueError("membership drift")
    return sources, parents


def account():
    dest = OUT / "add1"
    sources, parents = verify(dest)
    verify(OUT / "add2")
    tok = Tokenizer.from_file(str(ROOT / "green-2/tokenizer.json"))
    c = evidence("green")["controls"]
    data = [json.loads(s) for s in (dest / "direct.jsonl").read_text().splitlines()]
    examples = {}
    for i, (k, u, x, y) in enumerate(data, 1):
        if (
            not formal(x)
            or (y and not formal(y))
            or digest(x + y) != u
            or x + y not in sources[parents[u]["path"]]
        ):
            raise ValueError("source mismatch")
        a, b = tok.encode(x).ids, tok.encode(y).ids
        if tok.decode(a) != x or tok.decode(b) != y:
            raise ValueError("round trip")
        ids = [c[k], *a, c["response"], *b, c["eos"]] if y else [*a, c["eos"]]
        examples[i] = (u, k, ids, len(b))
    seen = set()
    stats = Counter()
    tasks = {}
    for folder in [ROOT / "green-2/packed", dest / "packed"]:
        kinds = ["dense"] if folder.parent != dest else ["dense", "sft"]
        for role in kinds:
            arr = np.fromfile(folder / (role + ".bin"), dtype="<u2")
            end = 0
            for line in (folder / (role + ".idx")).read_text().splitlines():
                i, k, u, p, n, *loss = line.split()
                i, p, n = map(int, (i, p, n))
                if p != end:
                    raise ValueError("offset")
                end = p + n + int(role == "sft")
                row = arr[p:end]
                if role == "dense":
                    repeats = coverage(row[:-1].tobytes(), seen)
                    if folder.parent == dest:
                        stats["recurring_dense"] += repeats
                        stats["dense_content"] += n - 1
                if folder.parent == dest:
                    target = examples.pop(i)
                    if (u, k, row.tolist(), int(loss[0]) - 1 if loss else 0) != target:
                        raise ValueError("encoding mismatch")
                    if role == "sft":
                        tasks[i] = (p, n, int(loss[0]))
            if end != len(arr):
                raise ValueError("tail")
    for block in json.loads((dest / "packed/schedule.json").read_bytes()):
        raw = [arr[p : p + n + 1].tolist() for i, p, n, l in block]
        x, y = supervise(raw, length(block), c)
        for masks, (i, p, n, l), seq in zip(y.tolist(), block, raw, strict=True):
            if tasks.pop(i) != (p, n, l) or [v for v in masks if v != -100] != seq[-l:]:
                raise ValueError("label contents")
            stats["loss"] += l
    if tasks or examples:
        raise ValueError("missing row")
    sample = json.loads((F / "positive-v1.json").read_bytes())
    extra = sum(item["declaration_sha256"] in parents for item in sample["parents"])
    return dict(
        verified=len(data),
        parents=len(parents),
        diagnostic_sample_matches=extra,
        manifest=sha(dest / "manifest.json"),
        **stats,
    )


def replay():
    from concurrent.futures import ThreadPoolExecutor

    active()
    sources, parents = verify(OUT / "add1")
    pins = inputs(MANIFEST)
    jobs = []
    for i, (p, oid, _) in enumerate(pins):
        if p not in sources:
            continue
        doc = read(F / "input" / f"{i:04}.json", pins)
        if doc["group"] != "sft":
            continue
        lines = doc["raw"].splitlines(True)
        for r in doc["decls"]:
            if r["id"] in parents and parents[r["id"]]["path"] == p:
                jobs.append((lines, r))
    if len(jobs) != 657 or len({r["id"] for _, r in jobs}) != 657:
        raise ValueError("cohort")
    counts = Counter()
    out = OUT / "add_cold.jsonl"
    with ThreadPoolExecutor(6) as pool, out.open("x") as f:
        for r in pool.map(check_row, jobs):
            counts[r["outcome"]] += 1
            counts["calls"] += len(r["checks"])
            print(json.dumps(r), file=f, flush=True)
    result = dict(
        counts=counts,
        rows=sha(out),
        manifest=sha(OUT / "add1/manifest.json"),
        checker=sha(Path(__file__).with_name("prefix_audit.py")),
        uses=[],
    )
    write(OUT / "add_cold.json", result)
    return result


if __name__ == "__main__":
    print(json.dumps({"account": account, "replay": replay}[sys.argv[1]](), indent=2))
