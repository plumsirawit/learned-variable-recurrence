"""Verify projected ancestry, masks, answer bytes and three-rank batch costs without weights."""

from collections import Counter
from itertools import chain
import json
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from . import projection
from .policy_v4 import PACK, SOURCES, binding
from .corpus import batches, sha
from .policy_v4 import verify_pack
from .f2_pack import packed_batch
from .night import OUT, active
from .release import authorize, stamp
from .release_audit import write
from .response_balance import compare, per_rank


def data(folder, kind, expected, graph, m, manifest, view_pins):
    read = lambda name: json.loads((folder / name).read_bytes())
    receipt = read("manifest.json")
    if (
        sha(folder / "manifest.json") != manifest
        or sha(folder / "lineage.json") != receipt["rights"]
        or receipt["training_authorization"]
        or receipt["release_approved"]
        or receipt["objective"] != kind
        or receipt["manifest_parent"] != sha(PACK / "manifest.json")
        or receipt["controls"] != m["controls"]
        or receipt["tokenizer"] != m["tokenizer"]
        or receipt["records"] != sha(folder / "direct.jsonl")
    ):
        raise ValueError("manifest")
    lineage = read("lineage.json")
    nodes = lineage["lineage"]
    direct = lineage["direct"]
    if (
        lineage["tokenizer"] != graph["tokenizer"]
        or nodes[direct]["parents"] != [graph["direct"]]
        or nodes[direct]["sha256"] != receipt["records"]
        or nodes[direct]["evidence"] != view_pins
        or lineage["training_authorization"]
        or lineage["release_approved"]
    ):
        raise ValueError("lineage")
    packed = folder / "packed"
    if set(receipt["files"]) != {"sft.bin", "sft.idx", "schedule.json", "dense.bin", "dense.idx"}:
        raise ValueError("schema")
    for filename, h in receipt["files"].items():
        if sha(packed / filename) != h:
            raise ValueError("payload drift")
        if filename.startswith("dense"):
            if (packed / filename).stat().st_size:
                raise ValueError("unexpected dense")
            continue
        key = lineage["packs"][filename]
        authorize(nodes, key, "supervision")
        if nodes[key]["sha256"] != h or nodes[key]["parents"] != [direct, graph["tokenizer"]]:
            raise ValueError("unbound payload")
    with (folder / "direct.jsonl").open() as f:
        if list(map(json.loads, f)) != list(map(list, expected)):
            raise ValueError("projection drift")
    tok = Tokenizer.from_file(str(PACK / "tokenizer.json"))
    buf = np.memmap(packed / "sft.bin", mode="r", dtype="<u2")
    rows = []
    cost = Counter()
    pos = 0
    index = []
    for batch in batches(expected, 256):
        for k, u, ids, n, y in packed_batch(tok, m["controls"], batch):
            size = len(ids) - 1
            if buf[pos : pos + size + 1].tolist() != ids:
                raise ValueError("tokens")
            cost.update(
                rows=1, prompt=n, answer=y, eos=1, response=1, predictions=size, labels=y + 1
            )
            i = len(rows) + 1
            index.append(f"{i} {k} {u} {pos} {size} {y+1}")
            rows.append([i, pos, size, y + 1])
            pos += size + 1
    if (
        pos != len(buf)
        or cost["rows"] != receipt["supervised_rows"]
        or index != (packed / "sft.idx").read_text().splitlines()
    ):
        raise ValueError("index drift")
    schedule = read("packed/schedule.json")
    if sorted(chain.from_iterable(schedule)) != rows or cost["labels"] != sum(
        d.get("loss", 0) for d in receipt["channels"].values()
    ):
        raise ValueError("coverage")

    def evaluate(steps, by_rank=False):
        return compare(steps, schedule, m["controls"], buf, by_rank, expected_labels=cost["labels"])

    original = evaluate([[b] for b in schedule])
    if original["padded_positions"] != receipt["padded"]:
        raise ValueError("padding")
    experiment = per_rank(schedule)
    ranks = evaluate(experiment, True)
    if ranks["maximum_per_rank"] != 1 or ranks["order"] != stamp(experiment):
        raise ValueError("schedule")
    return dict(
        manifest=manifest, rights=receipt["rights"], cost=cost, original=original, balanced=ranks
    )


def check():
    active()
    graph, m = verify_pack(SOURCES, PACK)
    root = OUT / "views_a"
    b = OUT / "views_b"
    receipt = sha(root / "receipt.json")
    if receipt != sha(b / "receipt.json"):
        raise ValueError("replication")
    meta = json.loads((root / "receipt.json").read_bytes())
    pins, decisions, chains = projection.population()
    pins.update(selection=sha(root / "decisions.json"), code=sha(Path(projection.__file__)))
    views, counts = projection.select(decisions, chains)
    if (
        meta["receipts"] != pins
        or meta["accounting"] != counts
        or meta["trained"]
        or meta["release_approved"]
        or json.loads((root / "decisions.json").read_bytes()) != decisions
    ):
        raise ValueError("review")
    for path in root.rglob("*"):
        if path.is_file() and sha(path) != sha(b / path.relative_to(root)):
            raise ValueError("stores differ")
    results = {
        k: data(root / k, k, v, graph, m, meta["manifests"][k], pins) for k, v in views.items()
    }
    obj = dict(
        **binding(),
        parent=receipt,
        code=sha(Path(__file__)),
        verified=results,
        uses=[],
        trained=False,
    )
    write(OUT / "view_check.json", obj)
    print(json.dumps(obj, indent=2))


if __name__ == "__main__":
    check()
