"""Reproduce the current D2 + E candidate. Positive declarations only. CPU only."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from time import monotonic

import numpy as np
from tokenizers import Tokenizer
from . import shards, screened_verify, frozen
from .shards import require
from .corpus import sha
from .custody_run import ROOT, OUT, private, runtime
from .f2_data import formal
from .f2_pack import packed_batch

REGISTRY = json.loads(Path(__file__).with_name("positive_proofs.json").read_bytes())
OFFERS = REGISTRY["offers"]
STAGED, FRESH = REGISTRY["stores"]
require(STAGED != FRESH and all(re.fullmatch(r"scale_[a-z]+", n) for n in (STAGED, FRESH)))
E_REV = REGISTRY["consumer"]
E = ROOT.parent / "lvr-e-private"
BASE = OUT / "screened_a"
ROLES = ["source", "whole", "segment"]


# Detached source grants have no proof parent, label stream or role conversion.
FOUNDATION_SOURCE = "source_foundationexpansiondefinitions"
FOUNDATION_REVIEW = "0209d33a580496c9fa76d2b28a82da80901c6e2741cad411c0e497105dd7efc0"
ALPHA_SOURCE = "source_alphacentauridefinitions"
ALPHA_REVIEW = "b1b1e2bd17035f6c6cd10aa5435e3af81ed3ac62e391bff4f4232f15ad500b6f"
DEFINITIONS = {
    ALPHA_SOURCE: ("alpha", 2),
    FOUNDATION_SOURCE: ("foundation", 71),
    "source_geometrydefinitionspilot": ("pilot", 18),
    "source_geometrydefinitionsvolume": ("volume", 48),
}
DEFINITION_REVIEW = "91e87adfb7cfbc2d64d3366c856124d2521ec099ed97fb44bece7d6e40d3fbe0"


def definition_receipt(label, manifest, review):
    scope, count = DEFINITIONS[label]
    expected = {FOUNDATION_SOURCE: FOUNDATION_REVIEW, ALPHA_SOURCE: ALPHA_REVIEW}
    require(sha256(shards.encode(review)).hexdigest() == expected.get(label, DEFINITION_REVIEW))
    require(not review["training"] and not review["release"])
    require((review["grant"] if label == ALPHA_SOURCE else review)["source_only"])
    require(review["roles"][label] == OFFERS[label]["pin"])
    require(manifest["kind"] == "definition" and "proof_parent" not in manifest)
    require(manifest["uses"] == ["source_lm"] and manifest["review"] == "GREEN")
    require(manifest["license"] == "Apache-2.0" and manifest["teacher"] is None)
    if label == ALPHA_SOURCE:
        grant = review["grant"]
        lanes = review["verification"]["lanes"]
        require(manifest["batch"] == "e-source-alphacentauridefinitions-20261222-01")
        require(manifest["retained"] == grant["roles"]["source"] == count)
        require(manifest["counts"] == {"admitted": count})
        require(manifest["packet"] == grant["transport"] and manifest["producer"] == grant["producer"])
        require(manifest["offer"] == grant["manifest"] and manifest["rights"] == grant["grant"])
        require(manifest["subset"] == grant["positive_return"])
        require(manifest["dependency_review"] == review["dependency_review"])
        require(manifest["traversal"] == {k: lanes[k] for k in ("a", "b")})
        require(manifest["replay"] == {k: lanes[k] for k in ("source", "owner")})
        require(manifest["grant_register"] == sha256(shards.encode(grant)).hexdigest())
    elif label == FOUNDATION_SOURCE:
        require(manifest["batch"] == "e-source-foundationexpansiondefinitions-20261222-01")
        grant = review["grant"]
        require(manifest["traversal"] == review["closures"])
        require(manifest["retained"] == grant["roles"]["source"] == 117)
        require(manifest["counts"] == {"admitted": count, "verification": 46})
        require(manifest["packet"] == grant["transport"] and manifest["producer"] == grant["producer"])
        require(manifest["offer"] == grant["manifest"] and manifest["rights"] == grant["grant"])
        require(manifest["subset"] == grant["positive_return"])
    else:
        require(manifest["batch"] == f"e-source-geometrydefinitions{scope}-20261222-01")
        require(manifest["retained"] == count and manifest["counts"] == {"admitted": count})
    if label != ALPHA_SOURCE:
        require(manifest["replay"] == review["pins"] and set(review["pins"]) == {"source", "owner"})
        require(manifest["grant_register"] == review["registry"])
    require(manifest["admitted"] == manifest["verified"] == count)
    require(manifest["content"] > 0)
    require(not manifest["training"] and not manifest["release"])


def paths(label):
    if label.startswith("source_"):
        name = label.removeprefix("source_")
        if label in DEFINITIONS:
            require(name not in OFFERS)
        else:
            require(name in OFFERS and not name.startswith("source_"))
        return E / f"dense_{name}_c", E / f"dense_{name}_d"
    if label == "init":
        return (E / "admit_b", E / "admit_c")
    require(
        label
        in (
            "range",
            "longstd",
            "longmore",
            "stdmap",
            "fields",
            "volume",
            "replaycore",
            "replaypartial",
            "domainfinite",
            "domainlinear",
            "domainfunctions",
            "domaincollections",
            "domainorders",
            "widetopology",
            "widecardinality",
            "wideproducts",
            "wideordered",
            "widerings",
            "wideorder0",
            "wideorder1",
            "wideorder2",
            "extscalars",
            "extstructures",
            "extlattice",
            "nestpilot",
            "nestb",
            "mida",
            "midb",
            "parnumbers0",
            "parrings1",
            "parlinear0",
            "parlinear1",
            "horizlane1",
            "frontorder0",
            "extralane5",
            "distlongpilot",
            "distlongb",
            "jamesbhpt",
            "jameserdosposa",
            "jamespivotgray",
            "jamesexpbhpt",
            "jamesexperdosposa",
            "jamesexppivotgray",
            "tautology",
            "tautexp",
            "bhptscalebhpt",
            "tautvolume",
            "jamesvolumebhpt",
            "jamesvolumeerdosposa",
            "jamesvolumepivotgray",
            "tautfinal",
            "nestedtaut",
            "nestedjamesbhpt",
            "nestedjameserdosposa",
            "nestedjamespivotgray",
            "bhptrecovery",
            "nested2taut",
            "nested2jamesbhpt",
            "nested2jameserdosposa",
            "nested2jamespivotgray",
            "mathecon",
            "mateconvolume",
            "nestedmathecon",
            "nested2mathecon",
            "mathfinvolume",
            "differentialnative",
            "differentialscale",
            "classfieldclean",
            "classfieldpartial",
            "privaterecoverclassfieldpartial",
            "classfieldvolume",
            "differentialvolume",
            "privaterecovergeometrynative",
            "privaterecovergeometryscale",
            "privaterecovergeometryvolume",
            "infinitarynative",
            "differentialbreadth",
            "axeloverlapsexpansion",
            "axeloverlapsvolume",
            "axeloverlapswide",
            "axelresearchexpansion",
            "axelresearchvolume",
            "axelresearchwide",
            "axelresearchbreadth",
            "alphacentauripilot",
            "foundationexpansion",
            "foundationpilot",
            "foundationclosure",
        )
    )
    return (E / f"admit_{label}_c", E / f"admit_{label}_d")


def guard():
    frozen.guard()
    for p in (BASE, E, *(p for label in OFFERS for p in paths(label))):
        require(not any((p / k).exists() for k in ("STOP", "REVOKED")))
    lineage = ROOT.parent / "lvr-track-e/reports/track_e/lineage.json"
    graph = json.loads(lineage.read_bytes())
    for entry in OFFERS.values():
        review = graph[entry["key"]]
        require(sha256(shards.encode(review)).hexdigest() == entry["commitment"])
        require(review["status"] == "candidate" and review["manifest"] == entry["pin"])
        require(entry["pin"] not in graph.get("revoked", []))


def verified():
    guard()
    runtime()
    _, m = screened_verify.confirm(BASE)
    admitted = {}
    for label, entry in OFFERS.items():
        for folder in paths(label):
            receipt = private(folder / "manifest.json")
            require(sha(receipt) == entry["pin"])
            e = json.loads(receipt.read_bytes())
            require(
                e["review"] == "GREEN"
                and e["uses"]
                == (["source_lm"] if label.startswith("source_") else ["proof_supervision"])
                and e["teacher"] is None
            )
            require(
                not e["training"]
                and not e["release"]
                and e["vocab_measurement"] == m["tokenizer"]
            )
            for k, pin in e["files"].items():
                require(sha(private(folder / k)) == pin)
        admitted[label] = e
    # Only compare one bounded producer batch at a time. The two objectives
    # cannot silently manufacture new coverage from identical declarations.
    for label, offer in admitted.items():
        if not label.startswith("source_"):
            continue
        if label in DEFINITIONS:
            lineage = ROOT.parent / "lvr-track-e/reports/track_e/lineage.json"
            key = {FOUNDATION_SOURCE: "source_verification_84", ALPHA_SOURCE: "release_verification_86"}
            review = json.loads(lineage.read_bytes())[key.get(label, "source_verification_77")]
            definition_receipt(label, offer, review)
            for folder in paths(label):
                require(sha(private(folder / "audit.json")) == offer["audit"])
            continue
        parent = label.removeprefix("source_")
        require(offer["proof_parent"] == admitted[parent]["offer"])

        def identities(k):
            with (paths(k)[0] / "direct.jsonl").open("rb") as f:
                keys = {u for _, u, _, _ in map(json.loads, f)}
            require(len(keys) == admitted[k]["admitted"])
            return keys

        require(identities(label) == identities(parent))
    return m, admitted


def valid(row, i):
    k, uid, x, y = row
    label = list(OFFERS)[i - 1] if i else ""
    role = "source" if label.startswith("source_") else "whole"
    require(k in ([role] if i else ROLES) and sha256((x + y).encode()).hexdigest() == uid)
    for text in [x, y] if k != "source" else [x]:
        # Only the pinned, replayed original E offer has operator exceptions.
        if label in DEFINITIONS:
            require(x.startswith(("def ", "abbrev ", "noncomputable def ", "noncomputable abbrev ")))
            require(":=" in x and not y)
        elif i:
            label = label.removeprefix("source_")
            text = re.sub(r"<\||\|>", "f", text)
            # A replayed qualified identifier, distinct from the lowercase
            # declaration modifier. Only the lexical check sees this copy.
            if label == "jamespivotgray":
                text = re.sub(r"(?<=\w)\.Partial\b", ".QualifiedPartial", text)
            if label == "range":
                text = re.sub(r"(?<=[\w)*<])\.\.\.(?=[\w(=*<])", "ff", text)
            if label in ("stdmap", "volume", "replaypartial"):
                text = text.replace("]'h'", "]h")
        require(formal(text))
    require(bool(y) == (k != "source"))


def stream(path, i, tok, controls, offset):
    with path.open("rb") as f:
        f.seek(offset)
        while True:
            rows = []
            start = f.tell()
            while len(rows) < 1024 and f.tell() - start < 2**20:
                line = f.readline(262145)
                if not line:
                    break
                require(line.endswith(b"\n") and len(line) <= 262144)
                row = json.loads(line)
                valid(row, i)
                rows.append(row)
            if not rows:
                break
            packed = []
            for k, uid, ids, left, right in packed_batch(tok, controls, rows):
                require(len(ids) <= 4097)
                key = bytes.fromhex(uid)
                if k == "segment":
                    key = sha256(key + left.to_bytes(4, "little")).digest()
                packed.append(
                    (k, key, np.asarray(ids, dtype="<u2").tobytes(), left + 2 if right else 0)
                )
            yield f.tell(), packed


def verify_read(root, pin, m):
    controls = m["config"]["controls"]
    totals = {}
    for role in ROLES:
        counts = Counter()
        for rank in range(3):
            guard()
            for cursor, raw, start in shards.read(root, pin, role, rank, 3):
                ids = np.frombuffer(raw, dtype="<u2")
                require(ids[-1] == controls["eos"])
                if start:
                    require(ids[0] == controls[role] and ids[start - 1] == controls["response"])
                    require(start < len(ids) - 1 and start > 2)
                    counts["answer"] += len(ids) - 1 - start
                counts.update(
                    records=1, positions=len(ids), labels=len(ids) - start if start else 0
                )
        for key in ["records", "positions", "labels"]:
            require(counts[key] == sum(r.get(role, {}).get(key, 0) for r in m["totals"]))
        totals[role] = counts
    return totals


def build(label):
    require(label in (STAGED, FRESH))
    m, e = verified()
    tok = Tokenizer.from_file(str(BASE / "tokenizer.json"))
    files = [BASE / "direct.jsonl", *(paths(k)[0] / "direct.jsonl" for k in OFFERS)]

    def blocks(i, pos):
        yield from stream(files[i], i, tok, m["controls"], pos)
        require(
            sha(files[i]) == [m["records"], *(r["files"]["direct.jsonl"] for r in e.values())][i]
        )

    config = dict(
        roles=ROLES,
        separate_views=True,
        tokenizer=m["tokenizer"],
        controls=m["controls"],
        format="formal-f2-v1",
        loader=sha(Path(shards.__file__)),
        builder=sha(Path(__file__)),
        verifier=sha(Path(screened_verify.__file__)),
        frozen=sha(Path(frozen.__file__)),
        registry=sha(Path(__file__).with_name("positive_proofs.json")),
        training=False,
        release=False,
    )
    parents = [screened_verify.CURRENT, *(r["pin"] for r in OFFERS.values())]
    root = ROOT / label
    previous = parents[:REGISTRY["previous_parents"]]
    require(sha256(shards.encode(previous)).hexdigest() == REGISTRY["previous_prefix"])
    start = monotonic()
    if label == STAGED and not (root / "catalog.sqlite").exists():
        first, _ = shards.append(root, config, previous, blocks, guard)
        print("base", first, flush=True)
    pin, doc = shards.append(root, config, parents, blocks, guard)
    t = monotonic()
    check = verify_read(root, pin, doc)
    print(
        json.dumps(
            dict(
                pin=pin,
                loader=config["loader"],
                builder=config["builder"],
                chunks=len(doc["chunks"]),
                parents=parents,
                totals=doc["totals"],
                check=check,
                elapsed=t - start,
                read=monotonic() - t,
            )
        )
    )


if __name__ == "__main__":
    os.umask(0o077)
    build(sys.argv[1])
