"""Detached AlphaCentauri grant, native type/value replay and cross-library dependencies."""

from collections import defaultdict
import json
import lzma
from pathlib import Path
from . import alpha_review85 as review, alpha_definitions84 as f, closure83 as prior
from . import definition_replay as d, definition_grant as grant, release_wave as w, transport as t
from .digest_offer import check, encode, pin

PACKET = "55b40cbc3c173b37ccfafa54ee77b2d03ca3d0f719329cb994999ae7e9361b99"
MANIFEST = "fc47e8f08942138cb6a551ebb595137e39941fa64b52d2676a223b3e733a63bd"
GRANT = "421a6c81ddc9e9e617197fc4bad50ded91cb8c13bc2b820f7a7d80b9e469dfdc"
RETURN = "5bb07747395fd268ff129a80ae766a54d65260f5fc98cc9525a10628932377f0"
HARNESS = "1fe2809d25d581a4a92ab62f9144b60431e83e8229dfd3d77120c89c491a998d"
run = review.run


def definitions(private, guard):
    bound = f.bind(private, guard)
    folder, _ = w.packet(private, PACKET, guard)
    batch = f.BATCH.replace("e-screen-", "e-source-")
    data = t.read(folder / batch, "grant.json")
    orig, _ = w.packet(private, f.PACKET, guard)
    base = orig / f.BATCH
    evidence = t.read(base, "evidence.json.xz")
    surface = t.read(orig / f.EXTRA, "surface.json")
    main, supplement = f.offer()
    report = grant.detached(
        guard, bound, t.read(folder / batch, "manifest.json"), data, base,
        t.read(base, "rights.json"), evidence, surface,
        packet=PACKET, manifest=MANIFEST, grant=GRANT, returned=RETURN,
        batch=batch, source=f.BATCH, main=main, supplement=supplement,
        license_id="Apache-2.0", count=2,
    )
    check(report["producer"] == "d2ce5f99d4f5bcdeb0f2aeceaba2966189a802ed")
    doc = json.loads(data)
    for key, raw in (("original_rights", t.read(base, "rights.json")),
                     ("original_evidence", evidence), ("surface", surface)):
        check(pin(raw) == doc[key])
    selected = {x["id"]: x for x in json.loads(data)["records"]}
    records = json.loads(lzma.decompress(evidence, memlimit=256 << 20))["records"]
    groups = defaultdict(dict)
    for row, r, view in zip(bound, records, json.loads(surface)["records"], strict=True):
        key = row["handle"]
        check(key == r["id"] == view["id"])
        if key not in selected:
            continue
        item = selected.pop(key)
        first = row["receipt"]
        check(item["original_check"] == pin(encode(first)) and set(first["axioms"]) <= d.AXIOMS)
        name = first["qualified"]
        check(name and not name.startswith("_private") and not any(x.isspace() or x == "\0" for x in name))
        path = r["path"]
        check(name not in groups[path])
        span = r["result"]["span"]
        groups[path][name] = dict(
            id=key, source=item["source_id"], receipt=item["evidence"],
            spans=[span["start"], span["name_start"], span["name_end"],
                   *view["ranges"]["assignment"], span["stop"]],
            structural=item["structural"], axioms=sorted(first["axioms"]), text=row["text"],
        )
    check(not selected and sum(map(len, groups.values())) == 2)
    return groups, report


def inputs(private, guard):
    groups, report = definitions(private, guard)
    lib, origin, idx, built, parent, _ = run.inventory(private, guard)
    check(groups.keys() <= built.keys())
    return groups, report, lib, origin, idx, built, parent


def invoke(private, guard, lib, trees, harness, expected, args, request):
    guard()
    check(pin(harness.read_bytes()) == expected)
    cmd = run.b.axel_build.command(trees, lib)
    cmd[cmd.index(str(run.b.native.rr.HARNESS_FILE))] = str(harness)
    output = run.b.native.rr.call(cmd + ["-s8192", "--run", "/Replay.lean", *args], request)
    guard()
    check(output is not None)
    if output.returncode or output.stderr or not output.stdout.endswith(b"COMPLETE\n"):
        raw = output.stdout + output.stderr
        t.put(private, "alpha86-error-" + pin(raw), raw)
        raise ValueError("isolated AlphaCentauri verification failed")
    t.put(private, "alpha86-" + pin(output.stdout), output.stdout)
    return output.stdout


def definition_request(mode, tasks, raw):
    if mode == "owner":
        return "\n".join(sorted(tasks)).encode()
    check(mode == "source")
    stops = {r["spans"][-1]: name for name, r in tasks.items()}
    check(len(stops) == len(tasks) and 0 < min(stops) <= max(stops) <= len(raw))
    return "\n".join(f"{k} {v}" for k, v in sorted(stops.items())).encode() + b"\0" + raw[:max(stops)]


def topology(private, guard, groups, built, parent, lane):
    check(lane in ("a", "b"))
    foundation, base, paths, deps, *_ = run.build.n.inventory(private, guard)
    check(parent == foundation)
    blocked = prior.controls(private, guard, base, paths)
    rows, _ = run.grants.selected(private, guard)
    tasks = {q["example_id"]: ("proof", x["path"], x["name"]) for q, x, *_, state in rows
             if state == "lexical_pass" and x["path"] in built}
    check(len(tasks) == 16)
    tasks.update({item["id"]: ("definition", path, name) for path, group in groups.items()
                  for name, item in group.items()})
    check(len(tasks) == len(set(tasks.values())) == 18)
    order = sorted(tasks, reverse=lane == "b")
    modules = sorted((k[:-5].replace("/", ".") for k in built.keys() | deps.keys()), reverse=lane == "b")
    lines = [name for _, name in blocked]
    for kind, path, name in [("proof", *item) for item in blocked] + [tasks[k] for k in order]:
        check(path in built or path in deps)
        check(name and not any(c.isspace() or c == "\0" for c in name))
        lines.append(kind + " " + path[:-5].replace("/", ".") + " " + name)
    return order, modules, "\n".join(lines).encode()


def verify(private, guard, lane):
    groups, report, lib, origin, idx, built, parent = inputs(private, guard)
    trees = run.build.runtime(private, guard, parent)
    outputs = []
    if lane in ("source", "owner"):
        for path, group in sorted(groups.items()):
            request = definition_request(lane, group, t.read(origin, idx[path]))
            data = invoke(private, guard, lib, trees, d.HARNESS, d.ENGINE,
                          [lane, path[:-5].replace("/", ".")], request)
            check(d.compare(data, lane, group) == sorted(v["id"] for v in group.values()))
            outputs.append([pin(request), pin(data)])
    else:
        order, modules, request = topology(private, guard, groups, built, parent, lane)
        data = invoke(private, guard, lib, trees, Path(__file__).with_name("AlphaClosure437.lean"),
                      HARNESS, modules, request)
        parsed = [json.loads(line) for line in data.splitlines()[:-1]]
        check(parsed[:2] == [[1, True, False], [3, True, False]] and len(parsed) == 20)
        print(lane, "blocked or unresolved", sum(h or u for _, h, u in parsed[2:]))
        outputs.append([pin(request), pin(data)])
    receipt = dict(lane=lane, outputs=outputs, build=run.BUILD, parent=run.build.n.BUILD,
                   grant=pin(encode(report)), code=pin(Path(__file__).read_bytes()),
                   engine=d.ENGINE if lane in ("source", "owner") else HARNESS,
                   training=False, release=False, uses=[], admitted=0)
    print(lane, t.put(private, "alpha86-" + pin(encode(receipt)), encode(receipt)), flush=True)
