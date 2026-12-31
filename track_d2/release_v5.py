"""Assemble the current F2 candidate. Training, new families and release are disabled."""

from collections import Counter
from pathlib import Path
import json
import sys

from tokenizers import Tokenizer

from . import extra_project
from .amended import R, PAIRS, POLICY, load, read_graph
from .corpus import sha
from .f2_bpe import records
from .f2_data import formal, compact
from .f2_pack import pack_to, packed_batch
from .green_verify import reconcile
from .frontier import digest
from .guard import ROOT
from .night import active, OUT
from .projection import traces, actions
from .release import authorize, stamp, encode, portable_pack
from .release_audit import REV, LICENSE, write, DIRECT
from .release_v4 import project, proof_checks, CANONICAL

AMEND = "b67124e33f4e4a3466c58221d599388804305e9e4ec387ca758bf251acec89b3"
EXTRA = "877ebd66ca531513eaf090b3c1b402473a683248964053a31aedd89fb606f399"


def pilot(v, proofs):
    b, g, _ = PAIRS[v]
    key = "e_logic" if v == 2 else "e_logic_v3"
    item = load(R / "lineage.json")["datasets"][key]
    folder = ROOT / "e-stage1" if v == 2 else OUT / "stage3a"
    if (
        sha(folder / "lineage.json") != item["rights"]
        or sha(folder / "alternatives.json") != item["projection"]
        or sha(b / "logic.json") != item["pins"]["review"]
        or sha(g / "tokenizer.json") != item["tokenizer"]
    ):
        raise ValueError("pilot binding")
    doc = load(folder / "lineage.json")
    keys = authorize(doc["lineage"], doc["root"], "supervision")
    logic = load(b / "logic.json")
    if (
        doc["adoption"] != "staged_only"
        or logic["local_parent"] not in keys
        or doc["lineage"][doc["root"]]["sha256"] != item["projection"]
    ):
        raise ValueError("pilot ancestry")
    tok = Tokenizer.from_file(str(g / "tokenizer.json"))
    c = load(g / "manifest.json")["controls"]
    pairs = logic["items"]
    examples = [("whole", u, r["prompt"], r["target"]) for u, r in pairs.items()]
    expected = {u: ids for _, u, ids, n, m in packed_batch(tok, c, examples)}
    if (
        len(expected) != 3
        or dict(load(folder / "alternatives.json")) != expected
        or any(proofs[u] != "ok" or not formal(x) or not formal(y) for k, u, x, y in examples)
    ):
        raise ValueError("pilot labels")
    return pairs


def population():
    active()
    for j in [1, 2]:
        if sha(OUT / f"amend{j}.json") != AMEND:
            raise ValueError("prior review")
    for label in ["extra5a", "extra5b"]:
        path = OUT / label
        if (
            sha(path / "receipt.json") != EXTRA
            or load(path / "receipt.json")["code"] != sha(Path(extra_project.__file__))
            or sha(path / "targets.json") != load(path / "receipt.json")["targets"]
        ):
            raise ValueError("supplement")
    src, pack, _ = PAIRS[3]
    g, m = read_graph(3)
    read_graph(2)
    types = project()
    gate, stable, proofs = proof_checks()
    extra = load(OUT / "extra5a/targets.json")
    if extra.keys() & types.keys():
        raise ValueError("duplicated targets")
    types.update(extra)
    parents = load(src / "direct-parents.json")
    notices = load(src / "direct-notices.json")
    with (src / "direct.jsonl").open() as f:
        rows = list(map(json.loads, f))
    metadata = {}
    for _, p, d, assigned, note in extra_project.documents():
        if p in notices or parents.keys() & assigned.keys():
            raise ValueError("repeat")
        notices[p] = note
        metadata[p] = d["raw"]
        parents.update(assigned)
    for k, u, x, y in records():
        if k in DIRECT and u in parents and parents[u]["path"] in metadata:
            if k not in ("source", "definition") or y or x not in metadata[parents[u]["path"]]:
                raise ValueError("dense source")
            rows.append([k, u, x, y])
    if len(parents) != 54755 or len(notices) != 2845 or len(rows) != 57756:
        raise ValueError("scope")
    # Retain an independently portable proof in preference to an equivalent LM declaration.
    keep = set()
    rejected = {}
    seen = set()
    for u in sorted(parents, key=lambda u: (parents[u]["role"] != "sft", u)):
        role = parents[u]["role"]
        if role == "sft":
            if proofs[u] != "ok":
                rejected[u] = proofs[u]
                continue
            if u not in stable or types[u] != stable[u]["target"]:
                raise ValueError("proof binding")
        if u in types:
            if types[u] in seen:
                rejected[u] = role + "_type_repeat"
                continue
            seen.add(types[u])
        keep.add(u)
    selected = []
    keys = set()
    ids = set()
    families = set()
    for k, u, x, y in sorted(rows, key=lambda r: (r[1], r[0] == "segment")):
        if u not in keep:
            continue
        key = (k, compact(x), compact(y))
        if (
            key in keys
            or digest(x + y) != u
            or not formal(x)
            or y
            and not formal(y)
            or (k != "definition") != (u in types)
            or bool(y) != (parents[u]["role"] == "sft")
        ):
            raise ValueError("F2")
        keys.add(key)
        if k != "segment":
            family = parents[u]["family"]
            if family in families or u in ids:
                raise ValueError("family")
            families.add(family)
            ids.add(u)
        elif u not in ids:
            raise ValueError("suffix")
        selected.append((k, u, x, y))
    if ids != keep:
        raise ValueError("missing")
    e = pilot(3, proofs)
    if e != pilot(2, proofs) or not e.keys() <= keep:
        raise ValueError("E identity")
    return selected, {u: parents[u] for u in keep}, notices, rejected, g, m, gate, stable


def build(label):
    active()
    if label not in {"v5b", "v5c"}:
        raise ValueError("label")
    root = OUT / label
    root.mkdir(mode=0o700)
    rows, parents, notices, rejected, old, meta, gate, stable = population()
    pack = PAIRS[3][1]
    token = old["tokenizer"]
    graph = {k: old["lineage"][k] for k in authorize(old["lineage"], token, "tokenizer")}
    for name in ["tokenizer.json", "fit.json"]:
        (root / name).write_bytes((pack / name).read_bytes())
    uses = ["pretraining", "supervision"]

    def add(kind, h, ancestors, allowed, **kw):
        node = dict(
            kind=kind,
            sha256=h,
            parents=ancestors,
            uses=allowed,
            status="GREEN",
            teacher=None,
            release_approved=False,
            **kw,
        )
        key = stamp(node)
        graph[key] = node
        return key

    source = add(
        "source",
        write(root / "direct-parents.json", parents),
        [],
        uses,
        revision=REV,
        notice=LICENSE,
        license="Apache-2.0",
        reviewed=True,
        objection=False,
        attribution=write(root / "direct-notices.json", notices),
        grants=write(root / "grants.json", load(PAIRS[3][0] / "grants.json")),
        modifications="Exact approved Lean spans and proof suffixes only. Comments omitted.",
        origin="Mixed or unknown upstream assistance permitted. Known credits retained. No direct teacher generation.",
        review=AMEND,
        extra=EXTRA,
        policy=POLICY,
    )
    path = root / "direct.jsonl"
    with path.open("xb") as out:
        for row in rows:
            out.write(encode(row) + b"\n")
    direct = add(
        "direct",
        sha(path),
        [source],
        uses,
        proof_gate=gate,
        project=CANONICAL,
        exclusions=write(root / "excluded.json", rejected),
        counts=Counter(r[0] for r in rows),
    )
    for use in uses:
        authorize(graph, direct, use)
        authorize(graph, token, use)
    tok = Tokenizer.from_file(str(root / "tokenizer.json"))
    m = pack_to(
        root / "packed", tok, meta["controls"], rows, sha(path), meta["tokenizer"], meta["vocab"]
    )
    packs = {}
    for name, h in m["files"].items():
        dense = name.startswith("dense")
        use = "pretraining" if dense else "supervision"
        k = add(
            "pack",
            h,
            [token, direct],
            [use],
            role=name,
            objective="formal_lm" if dense else "portable_whole_segment",
            proof_gate=gate,
        )
        authorize(graph, k, use)
        packs[name] = k
    portable_pack(graph, packs["sft.bin"])
    trace, chains = traces()
    action_keys = set()
    actions_raw = []
    counts = Counter()
    for k, u, x, y in rows:
        if k != "whole" or u not in chains:
            continue
        if chains[u]["axioms"] != stable[u]["axioms"]:
            raise ValueError("trace")
        steps = actions(x, y, chains[u])
        if len(steps) == 1:
            counts["singleton"] += 1
            continue
        keys = {(compact(p), compact(a)) for _, _, p, a in steps}
        if len(keys) != len(steps) or keys & action_keys:
            counts["duplicate_chain"] += 1
            continue
        action_keys.update(keys)
        counts["multi"] += 1
        actions_raw.extend(steps)
    for _, u, ids, n, answer in packed_batch(tok, m["controls"], actions_raw):
        counts.update(actions=1, answer=answer, labels=answer + 1)
    action_key = add(
        "action_view",
        stamp(actions_raw),
        [direct, token],
        ["supervision"],
        objective="prefix_next_action_accounting_only",
        trace=trace,
        counts=counts,
    )
    authorize(graph, action_key, "supervision")
    lineage = dict(
        version=5,
        policy=POLICY,
        tokenizer=token,
        fit=old["fit"],
        direct=direct,
        packs=packs,
        lineage=graph,
        action_accounting=action_key,
        training_authorization=False,
        release_approved=False,
    )
    m.update(
        rights=write(root / "lineage.json", lineage),
        fit_ids=meta["fit_ids"],
        fit_count=meta["fit_count"],
        tokenizer_parent=sha(pack / "manifest.json"),
        training_authorization=False,
        release_approved=False,
    )
    manifest = write(root / "manifest.json", m)
    checks = reconcile(root, root, m)
    result = dict(
        manifest=manifest,
        rights=m["rights"],
        tokenizer=m["tokenizer"],
        fit_ids=m["fit_ids"],
        source=source,
        direct=direct,
        files=len(notices),
        parents=len(parents),
        policy=POLICY,
        code=sha(Path(__file__)),
        audit=AMEND,
        proof_gate=gate,
        excluded=Counter(rejected.values()),
        channels=m["channels"],
        dense=m["dense_content"],
        dense_positions=m["dense_positions"],
        updates=m["updates"],
        actions=counts,
        checks=checks,
        training_authorization=False,
        release_approved=False,
        track_e_included=False,
        teacher_generated_here=False,
    )
    write(root / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    build(sys.argv[1])
