"""Recheck prior GREEN grants, F2 content, checkpoint ancestry and scope without loading weights."""

from collections import Counter
import json
from pathlib import Path
import sys

from .corpus import sha
from .e_review import review
from .f2_data import formal, REPORT
from .f2_scan import read, F
from .frontier import inputs, MANIFEST, digest, W
from .green_verify import reconcile
from .guard import ROOT
from .night import BASE, OUT, active
from .release import authorize, stamp, verify_checkpoint
from .release_audit import LICENSE, REV, assessment, write
from .release_v4 import project, proof_checks
from .replay import runtime
from .supplement import review as additional

R = REPORT.parent
ORIGINAL = "7669471efde82e86f6413fe16bf2512d0b9a0e97a2fd27bd734192f43d5dc1f2"
REVISED = "7e5c9deed78dad711ae8de38bd6b51e451a177a188cd9d14347a106a85d49d3f"
PAIRS = {2: (BASE, ROOT / "green-2", ORIGINAL), 3: (OUT / "v3a", OUT / "green3a", REVISED)}
POLICY = "green-f2-origin-20261221"


def load(path):
    return json.loads(path.read_bytes())


def read_graph(version):
    active()
    b, g, pin = PAIRS[version]
    reg = load(R / "lineage.json")["datasets"][f"direct_v{version}"]
    if sha(b / "lineage.json") != pin or sha(g / "manifest.json") != reg["manifest"]:
        raise ValueError("historical pin")
    source = load(b / "lineage.json")
    m = load(g / "manifest.json")
    if (
        sha(g / "lineage.json") != m["rights"]
        or m["rights"] != reg["rights"]
        or m["release_approved"]
        or m["tokenizer"] != reg["tokenizer"]
        or sha(g / "tokenizer.json") != m["tokenizer"]
        or m["records"] != sha(b / "direct.jsonl")
        or m["fit_ids"] != sha(g / "fit.json")
    ):
        raise ValueError("artifact")
    obj = load(g / "lineage.json")
    graph = obj["lineage"]
    d = obj["direct"]
    if (
        d != source["direct"]
        or graph[d]["sha256"] != m["records"]
        or graph[obj["tokenizer"]]["sha256"] != m["tokenizer"]
        or graph[obj["fit"]]["parent_ids"] != m["fit_ids"]
    ):
        raise ValueError("direct")
    for key in authorize(graph, d, "tokenizer"):
        if graph[key] != source["lineage"][key]:
            raise ValueError("source")
    s = graph[graph[d]["parents"][0]]
    if (
        s["revision"] != REV
        or s["license"] != "Apache-2.0"
        or s["notice"] != LICENSE
        or s["attribution"] != sha(b / "direct-notices.json")
        or s["sha256"] != sha(b / "direct-parents.json")
        or s["grants"] != sha(b / "grants.json")
    ):
        raise ValueError("rights")
    grant = load(b / "grants.json")["runtime"]
    if grant["revision"] != REV or grant["sha256"] != LICENSE or digest(grant["text"]) != LICENSE:
        raise ValueError("grant")
    for name, h in m["files"].items():
        k = obj["packs"][name]
        keys = authorize(graph, k, "pretraining" if name.startswith("dense") else "supervision")
        if (
            {obj["tokenizer"], obj["fit"], d} - keys
            or sha(g / "packed" / name) != h
            or graph[k]["sha256"] != h
        ):
            raise ValueError("payload")
    return obj, m


def verify_files():
    runtime()
    if sha(W / "runtime/LICENSE") != LICENSE:
        raise ValueError("license")
    recovered, _, _ = additional()
    pins = inputs(MANIFEST)
    a, b = [load(p / "direct-notices.json") for p, g, h in PAIRS.values()]
    texts = {}
    for j, (path, oid, _) in enumerate(pins):
        if path not in a and path not in b:
            continue
        active()
        doc = read(F / "input" / f"{j:04}.json", pins)
        raw = doc["raw"]
        status, reason, note = assessment(raw)
        if status != "GREEN" and (status != "YELLOW" or path not in recovered):
            raise ValueError("terms")
        for meta in [r[path] for r in (a, b) if path in r]:
            if (
                meta["decision"] != "GREEN"
                or meta["notice"] != note
                or meta["grant"] != LICENSE
                or meta["oid"] != oid
                or meta["revision"] != REV
                or meta["source_sha256"] != digest(raw)
                or meta["parser"] != sha(F / "parsed" / f"{j:04}.json")
                or (doc["group"] == "sft" and meta["replay"] != sha(F / "cert" / f"{j:04}.json"))
            ):
                raise ValueError("rights evidence drift")
        texts[path] = raw
    if set(texts) != a.keys() | b.keys():
        raise ValueError("files")
    return texts


def checkpoints(g):
    record = load(R / "lineage.json")["weights"]["demo29"]
    if record["result_sha256"] != sha(R / "demo/result.json") or record["release_approved"]:
        raise ValueError("run")
    hashes = {}
    for item in record["images"]:
        active()
        p = ROOT / "demo29" / item["image"]
        r = load(p.with_suffix(".rights.json"))
        if (
            sha(p.with_suffix(".rights.json")) != item["lineage"]
            or r["graph"] != record["rights"]
            or r["root"] != item["root"]
            or r["images"][r["root"]]["sha256"] != item["sha256"]
            or sha(p.with_suffix(".pt")) != item["sha256"]
            or p.with_suffix(".sha256").read_text().strip() != item["sha256"]
        ):
            raise ValueError("image")
        verify_checkpoint(r["images"], r["root"], g["lineage"])
        hashes[item["image"]] = item["sha256"]
    if len(hashes) != 7:
        raise ValueError("coverage")
    return stamp(hashes)


def audit(label):
    active()
    if label not in {"amend1", "amend2", "amend3", "amend4"}:
        raise ValueError("label")
    typed = project()
    gate, stable, proofs = proof_checks()
    texts = verify_files()
    local = review(PAIRS[3][0])
    results = {}
    for v, (b, g, pin) in PAIRS.items():
        active()
        graph, m = read_graph(v)
        parents = load(b / "direct-parents.json")
        logic = load(b / "logic.json")
        if dict(local, local_parent=graph["direct"]) != logic or any(
            proofs[u] != "ok" or u not in stable for u in logic["items"]
        ):
            raise ValueError("logic")
        checks = Counter()
        fit = []
        seen = set()
        with (b / "direct.jsonl").open() as f:
            for k, u, x, y in map(json.loads, f):
                par = parents[u]
                if (
                    digest(x + y) != u
                    or x + y not in texts[par["path"]]
                    or not formal(x)
                    or y
                    and not formal(y)
                    or bool(y) != (par["role"] == "sft")
                    or k
                    not in {"dense": ("source", "definition"), "sft": ("whole", "segment")}[
                        par["role"]
                    ]
                ):
                    raise ValueError("formal")
                if k != "segment":
                    if u in seen:
                        raise ValueError("duplicate")
                    seen.add(u)
                if k == "whole":
                    checks[proofs[u]] += 1
                    if u not in typed:
                        raise ValueError("project")
                if par["role"] == "dense" and int(u, 16) % 37:
                    fit.append(u)
        if fit != load(g / "fit.json") or seen != parents.keys():
            raise ValueError("membership")
        result = reconcile(b, g, m)
        results[str(v)] = dict(
            source=graph["direct"],
            lineage=pin,
            manifest=sha(g / "manifest.json"),
            direct=m["records"],
            vocabulary=m["tokenizer"],
            rights=m["rights"],
            fit=len(fit),
            dense=m["dense_content"],
            verified=result["verified"],
            rows=result["rows"],
            portable=checks,
            logic=sha(b / "logic.json"),
            training_authorization=False,
        )
        if v == 2:
            results["checkpoint_set"] = checkpoints(graph)
    receipt = dict(
        policy=POLICY,
        code=sha(Path(__file__)),
        files=len(texts),
        foundation=LICENSE,
        proof_gate=gate,
        logic_checks=18,
        results=results,
        release_approved=False,
        training_authorization=False,
    )
    write(OUT / (label + ".json"), receipt)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    audit(sys.argv[1])
