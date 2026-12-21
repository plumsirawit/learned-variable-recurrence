"""Stage direct-only portable proof views with distinct objective and receipt bindings."""

from collections import Counter
import json
from pathlib import Path
import sys

from tokenizers import Tokenizer

from . import proof_gate, transitions
from .cohort3 import SOURCES, PACK, binding
from .corpus import sha
from .e_stage import verify_pack
from .f2_data import compact, formal
from .f2_pack import pack_to
from .frontier import digest
from .import_pairs import confirmed
from .night import active, OUT
from .release import stamp, authorize, encode
from .release_audit import write
from .typed_census import read_receipt


def actions(x, y, chain):
    # Only slices of the original record can be returned. Goals never supply text.
    if not y.lstrip().startswith("by") or not chain["steps"] or digest(x + y) != chain["parent"]:
        raise ValueError("parent")
    text = (x + y).encode()
    pos = len(x.encode()) + len(y.encode()) - len(y.lstrip().encode()) + 2
    prev = None
    rows = []
    for step in chain["steps"]:
        i, j = step["start"], step["end"]
        if not (pos <= i < j <= len(text)) or text[pos:i].strip():
            raise ValueError("gap")
        pre, act = text[:i].decode(), text[i:j].decode()
        if not (act == step["action"] and formal(pre) and formal(act)):
            raise ValueError("span")
        state = (step["incoming"], step["before"])
        if not all(state) or (prev is not None and prev != state):
            raise ValueError("broken path")
        prev = (step["outgoing"], step["after"])
        if bool(prev[0]) != bool(prev[1]) or state == prev:
            raise ValueError("bad edge")
        rows.append(("action", chain["parent"], pre, act))
        pos = j
    if pos != len(text) or any(prev):
        raise ValueError("unclosed")
    return rows


def traces():
    pin = dict(
        probe=transitions.BUILD,
        lean_source=transitions.SRC,
        checker=sha(Path(transitions.__file__)),
        role="sft",
        start=0,
        end=845,
        documents=845,
        data_review="QUARANTINE",
        teacher=None,
        release_approved=False,
    )
    link, meta, rows = read_receipt("chain3a", "chains.jsonl", pin)
    if (
        sha(OUT / "chain3b/receipt.json") != link
        or sha(OUT / "chain3b/chains.jsonl") != meta["rows"]
    ):
        raise ValueError("chain replication")
    chains = {c["parent"]: c for row in rows for c in row["chains"]}
    if (
        len(chains) != 6960
        or sum(len(c["steps"]) for c in chains.values()) != 15028
        or stamp([r["index"] for r in rows]) != meta["order"]
    ):
        raise ValueError("chain scope")
    return link, chains


def population():
    typed, targets = confirmed()
    base = OUT / "proof_a"
    link = sha(base / "receipt.json")
    p = json.loads((base / "receipt.json").read_bytes())
    if (
        link != sha(OUT / "proof_b/receipt.json")
        or p["typed"] != typed
        or p["code"] != sha(Path(proof_gate.__file__))
        or p["decisions"] != sha(base / "decisions.json")
        or p["uses"]
        or p["release_approved"]
        or any(p[k] != v for k, v in binding().items())
    ):
        raise ValueError("proof drift")
    decisions = json.loads((base / "decisions.json").read_bytes())
    trace, chains = traces()
    parents = json.loads((SOURCES / "direct-parents.json").read_bytes())
    if (
        set(decisions) != {u for u, p in parents.items() if p["role"] == "sft"}
        or not chains.keys() <= decisions.keys()
    ):
        raise ValueError("membership")
    # This intentionally conservative subset removes known exact type repeats.
    types = {t["target"] for u, t in targets.items() if parents[u]["role"] == "dense"}
    dense = set(types)
    for u in sorted(decisions):
        if decisions[u] != "ok":
            continue
        target = targets[u]
        ty = target["target"]
        if ty in types:
            decisions[u] = "also_dense" if ty in dense else "also_sft"
        if u in chains and chains[u]["axioms"] != target["axioms"]:
            raise ValueError("trace axioms")
        types.add(ty)
    return dict(typed=typed, proof=link, trace=trace), decisions, chains


def select(decisions, chains):
    views = {"proof": [], "action": []}
    seen = set()
    action_keys = set()
    costs = Counter()
    with (SOURCES / "direct.jsonl").open() as f:
        for k, u, x, y in map(json.loads, f):
            if k in {"source", "definition"}:
                continue
            if k not in {"whole", "segment"} or digest(x + y) != u:
                raise ValueError("parent")
            if decisions[u] != "ok":
                costs["excluded_" + k] += 1
                continue
            if not all(map(formal, (x, y, x + y))):
                raise ValueError("surface")
            views["proof"].append((k, u, x, y))
            if k != "whole":
                continue
            if u in seen:
                raise ValueError("duplicate")
            seen.add(u)
            if u not in chains:
                continue
            steps = actions(x, y, chains[u])
            if len(steps) == 1:
                costs["singleton"] += 1
                continue
            keys = {(compact(p), compact(a)) for _, _, p, a in steps}
            if len(keys) != len(steps) or keys & action_keys:
                costs["duplicate_chain"] += 1
                continue
            action_keys.update(keys)
            costs["multi"] += 1
            views["action"].extend(steps)
    if seen != {u for u, d in decisions.items() if d == "ok"}:
        raise ValueError("coverage")
    return views, costs


def stage(root, kind, examples, g, meta, pins):
    active()
    root.mkdir(mode=0o700)
    graph = g["lineage"].copy()

    def add(tag, h, links, **attrs):
        node = dict(
            kind=tag,
            sha256=h,
            parents=links,
            uses=["supervision"],
            status="GREEN",
            teacher=None,
            release_approved=False,
            **attrs
        )
        key = stamp(node)
        graph[key] = node
        authorize(graph, key, "supervision")
        return key

    raw = root / "direct.jsonl"
    with raw.open("xb") as f:
        for r in examples:
            f.write(encode(r) + b"\n")
    direct = add(
        "slice",
        sha(raw),
        [g["direct"]],
        objective=kind,
        evidence=pins,
        modifications="Exact approved UTF-8 spans, filtered and split at proof or action boundary",
    )
    tok = Tokenizer.from_file(str(PACK / "tokenizer.json"))
    result = pack_to(
        root / "packed", tok, meta["controls"], examples, sha(raw), meta["tokenizer"], 8192
    )
    if result["supervised_rows"] != len(examples) or result["dense_positions"]:
        raise ValueError("silent truncation")
    packs = {
        name: add("pack", h, [direct, g["tokenizer"]], role=name)
        for name, h in result["files"].items()
        if not name.startswith("dense")
    }
    keys = set().union(*(authorize(graph, v, "supervision") for v in packs.values()))
    rights = write(
        root / "lineage.json",
        dict(
            version=1,
            tokenizer=g["tokenizer"],
            direct=direct,
            packs=packs,
            lineage={k: graph[k] for k in keys},
            release_approved=False,
            training_authorization=False,
        ),
    )
    result.update(
        rights=rights,
        parents=len({u for k, u, x, y in examples}),
        status="staged",
        training_authorization=False,
        release_approved=False,
        objective=kind,
        manifest_parent=sha(PACK / "manifest.json"),
    )
    write(root / "manifest.json", result)
    return result


def run(label):
    active()
    if label not in {"views_a", "views_b"}:
        raise ValueError("destination")
    root = OUT / label
    root.mkdir(mode=0o700)
    g, meta = verify_pack(SOURCES, PACK)
    pins, decisions, chains = population()
    views, costs = select(decisions, chains)
    pins.update(selection=write(root / "decisions.json", decisions), code=sha(Path(__file__)))
    results = {k: stage(root / k, k, rows, g, meta, pins) for k, rows in views.items()}
    obj = dict(
        **binding(),
        receipts=pins,
        selection=Counter(decisions.values()),
        accounting=costs,
        manifests={k: sha(root / k / "manifest.json") for k in results},
        results=results,
        trained=False,
        release_approved=False
    )
    write(root / "receipt.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
