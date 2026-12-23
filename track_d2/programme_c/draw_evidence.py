"""Rebind the first four ordinary draws to existing receipts. No replay or grants."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import tarfile

from . import module_draw as m, module_range, module_readback
from .span_census import WORK, check, d, digest, encode, f, private, require


def lane_evidence(lane, prior):
    path = m.b.OUT / f"module_draw{lane}_1.json"
    require(f.sha(path) == prior["receipts"][lane])
    doc = json.loads(path.read_bytes())
    require(doc["engine"] == prior["engine"] and doc["lane"] == lane)
    require(not any(doc[k] for k in ("uses", "grants", "training", "release")))
    chosen, requests, excluded = m.inputs(lane)  # Isolated syntax parser only.
    require(digest(chosen) == doc["selected"] and excluded == doc["excluded"])
    folder = private(WORK / f'module-draw-{doc["engine"]}-{lane}')
    modules, outcomes, steps = Counter(), Counter(), Counter()
    evidence, commitments, unique = [], [], set()
    for key, req in zip(chosen, requests, strict=True):
        check()
        k = digest([doc["engine"], key, req])
        row = dict(key=key, request=k)
        if isinstance(req, str):
            require(req in {"no_binding", "no_simple_block", "trace_error"})
            commitments.append(k)
            modules[req] += 1
            row["skip"] = req
        else:
            h = private(folder / k).read_text()
            require(re.fullmatch("[a-f0-9]{64}", h))
            result = json.loads(private(folder / h).read_bytes())
            require(digest(result) == h and result["input"] == k)
            commitments.append(h)
            modules["submitted"] += 1
            source = req[0].encode()
            row.update(prefix_bytes=len(source) - 1, blocks=[])
            for verdict, group in zip(result["results"], req[1][1], strict=True):
                require(verdict in {"match", "expression_differs"})
                outcomes[verdict] += 1
                steps[verdict] += len(group)
                actions = []
                for goal, (a, z) in group:
                    require(0 <= a < z < len(source))
                    pair = digest([goal, source[a:z].decode()])
                    actions.append([a, z, digest(goal), pair])
                    if verdict == "match":
                        unique.add(pair)
                row["blocks"].append([verdict, actions])
        evidence.append(row)
    require(len(evidence) == doc["complete"] == 50)
    require(modules == doc["modules"] and outcomes == doc["counts"])
    require(steps == doc["steps"] and digest(commitments) == doc["commitment"])
    pairs = private(folder / ("pairs-" + doc["commitment"])).read_bytes()
    require(pairs == encode(sorted(unique)) and digest(sorted(unique)) == doc["pairs"])
    return evidence, unique


def readback():
    check()
    ref = m.b.OUT / "module_readback1.json"
    require(f.sha(ref) == module_range.PRIOR)
    require(f.sha(Path(m.__file__)) == module_readback.PIN)
    prior = json.loads(ref.read_bytes())
    require(not any(prior[k] for k in ("uses", "grants", "training", "release")))
    draws, keys, pairs = [], set(), set()
    for lane in range(4):
        rows, unique = lane_evidence(lane, prior)
        draws.append(rows)
        keys.update(r["key"] for r in rows)
        pairs.update(unique)
    require(len(keys) == prior["complete"] == 200)
    require(len(pairs) == prior["unique_pairs"] == 1172)
    data, sums = d.archive()
    tree = d.inventory()
    files = {n: h for h, n in (s.split("  ", 1) for s in sums.decode().splitlines())}
    entries = {}
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for path, (_, blob, _) in tree.items():
            name = "traces/" + path.replace("/", "__") + ".json.gz"
            if (blob, files[name]) not in keys:
                continue
            check()
            member = tar.getmember(name)
            require(member.type == tarfile.REGTYPE and not member.sparse)
            raw = tar.extractfile(member).read()
            require(sha256(raw).hexdigest() == files[name])
            d.trace_intake._trace(raw, path)
            entries[name] = raw
    require(len(entries) == 200)
    entries["subset.sha256"] = "".join(
        f"{files[n]}  {n}\n" for n in sorted(entries)
    ).encode()
    entries["reference.json"] = encode(dict(
        schema="ordinary-draw-readback/v1", mathlib=f.BASE,
        archive=d.ARCHIVE, register=d.REGISTER, readback=module_range.PRIOR,
        draws=draws, training=False, release=False, uses=[], grants=0,
    ))
    check()
    return entries, dict(
        purpose="diagnostic-comparison-only", modules=200, submitted=103,
        matches=746, differences=22, distinct_matched_pairs=len(pairs), grants=0,
    )
