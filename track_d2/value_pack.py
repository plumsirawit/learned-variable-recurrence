"""Build a new candidate with proof responses beginning at Lean's outer value operator."""

from collections import Counter
import json
from pathlib import Path
import sys
from tokenizers import Tokenizer

from . import bound_check
from .amended import R, load
from .corpus import sha
from .f2_data import formal, key, compact
from .f2_pack import pack_to
from .frontier import digest
from .green_verify import reconcile
from .night import active, OUT
from .release import authorize, portable_pack, stamp, encode
from .release_audit import write
from .supply_joint import census, EXTRA
from .verify_v5 import MANIFEST

BOUNDS = "6a69a59fd8c9920ee7a450960cb9fcd4afe7e1fb1cf9f534416fc50d6d293c5b"


def projection():
    active()
    if census() != load(R / "night/joint.json"):
        raise ValueError("inventory")
    folder = OUT / "bounds6"
    b = load(folder / "receipt.json")
    if sha(folder / "receipt.json") != BOUNDS or b["code"] != sha(Path(bound_check.__file__)):
        raise ValueError("assessment")
    for f, k in [("shifts", "shifts"), ("checks", "rechecked"), ("families", "family_collisions")]:
        if sha(folder / (f + ".json")) != b[k]:
            raise ValueError("evidence")
    shifts = load(folder / "shifts.json")
    conflicts = {u for group in load(folder / "families.json") for u in group}
    rows = []
    dropped = {}
    families = {}
    lengths = {}
    seen = set()
    graph = {}
    roots = []
    events = Counter()
    for label in ("v5b", "extra_pack_a"):
        p = OUT / label
        g = load(p / "lineage.json")
        for k, node in g["lineage"].items():
            if k in graph and graph[k] != node:
                raise ValueError("conflict")
            if node["kind"] not in ("pack", "action_view"):
                graph[k] = node
        roots.append(g["direct"])
        if label == "v5b":
            token = g["tokenizer"]
        if g["tokenizer"] != token:
            raise ValueError("tokenizer")
        with (p / "direct.jsonl").open() as f:
            source = list(map(json.loads, f))
        for kind, u, x, y in sorted(source, key=lambda r: r[0] == "segment"):
            if kind == "segment":
                if u in dropped:
                    continue
                if u not in lengths:
                    raise ValueError("orphan")
                if len(x.encode()) <= lengths[u]:
                    events["removed_segment"] += 1
                    continue
            else:
                if kind == "definition":
                    family = compact(x)
                else:
                    d = shifts[u]
                    if d is None or u in conflicts:
                        dropped[u] = "unresolved" if d is None else "family_collision"
                        continue
                    if kind == "whole":
                        x, y = bound_check.split(x, y, d)
                        head = x
                        lengths[u] = len(x.encode())
                        if d:
                            events["moved_whole"] += 1
                    elif kind == "source":
                        a, sep, z = x.partition(":=")
                        head, _ = bound_check.split(a + sep, z, d)
                        if d:
                            events["rekeyed_source"] += 1
                    else:
                        raise ValueError("role")
                    family = key(dict(head=head))
                if u in families:
                    raise ValueError("parent")
                families[u] = family
            match = (kind, compact(x), compact(y))
            if digest(x + y) != u or not formal(x) or y and not formal(y) or match in seen:
                raise ValueError("rendering")
            seen.add(match)
            rows.append([kind, u, x, y])
    if len(set(families.values())) != len(families) or len(families) + len(dropped) != 54680:
        raise ValueError("membership")
    rows.sort(key=lambda r: (r[1], r[0] == "segment"))
    return rows, graph, token, roots, families, dropped, events


def build(label):
    if label not in ("syntax_a", "syntax_b"):
        raise ValueError("scope")
    rows, graph, token, roots, families, dropped, events = projection()
    folder = OUT / label
    folder.mkdir(mode=0o700)
    m = load(OUT / "v5b/manifest.json")
    path = folder / "direct.jsonl"
    with path.open("xb") as f:
        for r in rows:
            f.write(encode(r) + b"\n")

    def add(kind, h, parents, uses, **kw):
        obj = dict(
            kind=kind,
            sha256=h,
            parents=parents,
            uses=uses,
            status="GREEN",
            teacher=None,
            proof_gate=BOUNDS,
            release_approved=False,
            **kw
        )
        u = stamp(obj)
        graph[u] = obj
        return u

    direct = add(
        "direct",
        sha(path),
        roots,
        ["pretraining", "supervision"],
        families=write(folder / "families.json", families),
        excluded=write(folder / "excluded.json", dropped),
        modifications="Reassign losses using the outer value operator. Retain exact Lean declaration bytes and roles.",
    )
    (folder / "tokenizer.json").write_bytes((OUT / "v5b/tokenizer.json").read_bytes())
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    packed = pack_to(
        folder / "packed", tok, m["controls"], rows, sha(path), m["tokenizer"], m["vocab"]
    )
    packs = {}
    negatives = 0
    for name, h in packed["files"].items():
        dense = name.startswith("dense")
        use = "pretraining" if dense else "supervision"
        root = add(
            "pack",
            h,
            [token, direct],
            [use],
            role=name,
            objective="formal_lm" if dense else "portable_whole_segment",
            outer_value=BOUNDS,
        )
        packs[name] = root
        ancestors = authorize(graph, root, use)
        if not dense:
            portable_pack(graph, root)
        for ancestor in ancestors:
            try:
                authorize(graph, root, use, {ancestor})
            except ValueError:
                negatives += 1
            else:
                raise ValueError("revocation")
    graph_key = write(
        folder / "lineage.json",
        dict(
            lineage=graph,
            tokenizer=token,
            direct=direct,
            packs=packs,
            training_authorization=False,
            release_approved=False,
        ),
    )
    packed.update(
        rights=graph_key,
        parents=[MANIFEST, EXTRA],
        proof_gate=BOUNDS,
        training_authorization=False,
        release_approved=False,
    )
    manifest = write(folder / "manifest.json", packed)
    checks = reconcile(folder, folder, packed)
    result = dict(
        manifest=manifest,
        code=sha(Path(__file__)),
        rights=graph_key,
        tokenizer=m["tokenizer"],
        direct=direct,
        records=sha(path),
        parents=packed["parents"],
        parent_count=len(families),
        shifts=events,
        omitted=Counter(dropped.values()),
        ancestry_checks=negatives,
        proof_gate=BOUNDS,
        channels=packed["channels"],
        updates=packed["updates"],
        dense=packed["dense_content"],
        checks=checks,
        track_e_included=False,
        training_authorization=False,
        release_approved=False,
    )
    write(folder / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    build(sys.argv[1])
