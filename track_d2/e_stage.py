"""Stage only a pinned E proof view alongside a verified D2 pack. No mutable run selection."""

import json
from pathlib import Path
import sys
from tokenizers import Tokenizer

from .corpus import sha
from .f2_data import formal, REPORT
from .f2_pack import packed_batch
from .e_review import reviewed
from .frontier import check
from .rehearse import supervise
from .release import authorize, stamp
from .release_audit import write

PIN = dict(
    head="89f7baf0303b90195c5bad2d0746172bbfed3dd59ff35d0e3735bccd12603598",
    loader="650d53faedb63e7b2b34042c6c0e31bff9aa66e5ffa67c756c97f027c721be8b",
    producer="58ca48f983365b46a0910f6a07149b2fbf33d162",
    offer="7a3c1524a35f6582409188dff6692a2fd17bf5b3",
    contract="8cf27013e69a922f1c8f3128ed84b4327a01ebd5e1fd05d09741dc36f2dfcef6",
    manifest="d686d10f47741e2db36015b70af31f8c4a029e02a1bb4def8d9e7761e1560b56",
    rights="e1dd129810f63df8a6105d6cd297fb9874b0de9d5a5f20abfed90790cb499952",
    review="37d10eb11b2344bd40a7fff6a712dd449ea0ad9959f20e92af01e1ef6ef8a26c",
)


def verify_pack(base, green):
    check()
    local = reviewed(base, "supervision")
    meta = json.loads((REPORT.parent / "night/green3.json").read_bytes())
    if (
        sha(green / "manifest.json")
        != "4ee45a30553171191db8581dbf3237359f64bb9babd8b50cd33c3ed402992261"
    ):
        raise ValueError("withdrawn or unknown manifest")
    if (
        json.loads((green / "manifest.json").read_bytes()) != meta
        or sha(green / "lineage.json") != meta["rights"]
    ):
        raise ValueError("pack or graph drift")
    g = json.loads((green / "lineage.json").read_bytes())
    graph = g["lineage"]
    if (
        g["direct"] != local["direct"]
        or sha(green / "fit.json") != meta["fit_ids"]
        or meta["vocab"] != 8192
    ):
        raise ValueError("input drift")
    for name, h in meta["files"].items():
        key = g["packs"][name]
        authorize(graph, key, "pretraining" if name.startswith("dense") else "supervision")
        if sha(green / "packed" / name) != h or graph[key]["sha256"] != h:
            raise ValueError("pack drift")
    if (
        sha(green / "tokenizer.json") != meta["tokenizer"]
        or graph[g["tokenizer"]]["sha256"] != meta["tokenizer"]
    ):
        raise ValueError("tokenizer drift")
    return g, meta


def stage(base, green, store, dest):
    g, meta = verify_pack(base, green)
    graph = g["lineage"]
    head = store / (PIN["head"] + ".json")
    if sha(head) != PIN["head"] or sha(base / "logic.json") != PIN["review"]:
        raise ValueError("not the approved decision")
    link = json.loads(head.read_bytes())
    policy = json.loads((base / "logic.json").read_bytes())
    offer = link["offer"]
    rights = link["rights"]
    if (
        link["fixture"]
        or link["status"] != "accepted"
        or link["parent"] is not None
        or link["loader"] != PIN["loader"]
        or offer["producer_commit"] != PIN["producer"]
        or offer["offer_commit"] != PIN["offer"]
        or offer["contract_digest"] != PIN["contract"]
        or offer["sha256"] != PIN["manifest"]
        or offer["rights_sha256"] != PIN["rights"]
        or rights["status"] != "GREEN"
        or rights["uses"] != ["proof_supervision"]
        or rights["d2_parent"] != g["direct"]
        or link["policy"] != stamp(policy)
    ):
        raise ValueError("inadmissible decision")

    def blob(h):
        p = store / (h + ".blob")
        if sha(p) != h:
            raise ValueError("evidence missing")
        return p

    blob(PIN["rights"])
    wire = json.loads(blob(PIN["manifest"]).read_bytes())
    for file in wire["files"]:
        blob(file["sha256"])
    expected = {(r["prompt"], r["target"]): uid for uid, r in policy["items"].items()}
    examples = []
    for r in link["records"]:
        x, y = r["input_lean"], r["target_lean"]
        if (
            r["kind"] != "proof"
            or r["origin"] != "lean_symbolic"
            or not formal(x)
            or not formal(y)
            or (x, y) not in expected
        ):
            raise ValueError("F2 or membership")
        examples.append(("whole", expected.pop((x, y)), x, y))
    if expected or len(examples) != 3:
        raise ValueError("missing alternative")
    node = dict(
        kind="supervision",
        sha256=PIN["head"],
        status="GREEN",
        uses=["supervision"],
        parents=[g["direct"]],
        teacher=None,
        method="symbolic",
        evidence=PIN,
        release_approved=False,
    )
    parent = stamp(node)
    graph[parent] = node
    authorize(graph, parent, "supervision")
    authorize(graph, g["tokenizer"], "supervision")
    tok = Tokenizer.from_file(str(green / "tokenizer.json"))
    data = []
    answer = 0
    for k, uid, ids, n, m in packed_batch(tok, meta["controls"], examples):
        data.append([uid, ids])
        answer += m
    _, labels = supervise(
        [ids for uid, ids in data], max(len(ids) - 1 for uid, ids in data), meta["controls"]
    )
    if int((labels != -100).sum()) != answer + len(data):
        raise ValueError("loss mask")
    dest.mkdir(mode=0o700)
    h = write(dest / "alternatives.json", data)
    output = dict(
        kind="pack",
        sha256=h,
        status="GREEN",
        uses=["supervision"],
        parents=[parent, g["tokenizer"]],
        teacher=None,
        release_approved=False,
    )
    root = stamp(output)
    graph[root] = output
    ancestry = authorize(graph, root, "supervision")
    receipt = dict(root=root, lineage={k: graph[k] for k in ancestry}, adoption="staged_only")
    return dict(
        pins=PIN,
        tokenizer=meta["tokenizer"],
        rights=write(dest / "lineage.json", receipt),
        projection=h,
        rows=len(data),
        new_statements=0,
        answers=answer,
        loss_labels=answer + len(data),
        status="GREEN",
        uses=["supervision"],
        trained=False,
        release_approved=False,
    )


if __name__ == "__main__":
    print(json.dumps(stage(*map(Path, sys.argv[1:])), indent=2))
