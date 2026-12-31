"""Independent compiled closure and visible byte review for the two source credits."""

from collections import Counter
import json
from pathlib import Path
import re

from . import credit82 as c, review81 as v, release_wave as w, transport as t
from .digest_offer import check, pin, encode

HARNESS = "bf13645141fea84f305c1615388cfb1970b6e5d8ce18f37b4cfdbbfb55d9d982"
SOURCES = {
    "fe81e865fdadfd7b03be93c73c04bdffbffa52570aafe2c264115609e0fd5ee5": 27,
    "8c8425a8871020ed98746499762b0934007576cea4588e80438cb1267aa06aab": 20,
}


def controls(private, guard, base, paths):
    folder, pins = w.packet(private, c.PACKET, guard)
    (name,) = [k for k in pins if k.endswith("/review.json")]
    raw = t.read(folder / Path(name).parent, "review.json")
    check(pin(raw) == c.FILES["review.json"])
    records = json.loads(raw)["records"]
    check(len(records) == len(SOURCES) and {x["source_sha256"] for x in records} == SOURCES.keys())
    for x in records:
        h = paths[x["path"]]
        check(h == x["source_sha256"] and not x["uses"])
        raw = t.read(base, h)
        check(pin(raw) == h)
        lines = raw.decode().splitlines()
        i = SOURCES[h] - 1
        short = x["credited_constant"].split(".")[-1]
        check("http" in lines[i - 2] and raw.decode().count(short) == 1)
        check(re.search(r"\b(?:lemma|theorem|def)\s+" + re.escape(short) + r"(?=\s|$)", lines[i]))
    return [(x["path"], x["credited_constant"]) for x in records]


def traverse(private, guard, lane):
    check(lane in ("a", "b"))
    lib, base, paths, built, _, deps = v.notation_check.inventory(private, guard)
    blocked = controls(private, guard, base, paths)
    batches, _, holds, *_ = v.audit(private, guard, "Foundation")
    tasks = {}
    for label, (batch, _) in batches.items():
        for q, x, *_ in batch:
            uid = q["example_id"]
            if holds[label].get(uid) == "source_review":
                check(uid not in tasks and x["path"] in built)
                tasks[uid] = (x["path"], x["name"])
    check(len(tasks) == len(set(tasks.values())) == 168)
    names = [n for _, n in blocked]
    order = sorted(tasks, reverse=lane == "b")
    modules = sorted((k[:-5].replace("/", ".") for k in built), reverse=lane == "b")
    lines = []
    for key, name in blocked + [tasks[k] for k in order]:
        check(key in built and not re.search(r"[\s\x00]", name))
        lines.append(key[:-5].replace("/", ".") + " " + name)
    request = "\n".join(names + lines).encode()
    harness = Path(__file__).with_name("Closure437.lean")
    check(pin(harness.read_bytes()) == HARNESS)
    b = v.notation_check.b
    args = b.axel_build.command(b.runtime(private, guard), lib)
    args[args.index(str(b.native.rr.HARNESS_FILE))] = str(harness)
    guard()
    result = b.native.rr.call(args + ["-s8192", "--run", "/Replay.lean", *modules], request)
    guard()
    check(result is not None)
    if result.returncode or result.stderr:
        t.put(private, "closure83-failure-" + pin(result.stdout + result.stderr), result.stdout + result.stderr)
        raise ValueError("isolated closure check failed")
    rows = result.stdout.splitlines()
    check(rows.pop() == b"COMPLETE" and len(rows) == 170)
    parsed = [json.loads(row) for row in rows]
    for count, hit, unknown in parsed:
        check(type(count) is int and count > 0 and type(hit) is bool and type(unknown) is bool)
    check(all(row[1] for row in parsed[:2]))
    report = dict(build=v.notation_check.BUILD, harness=HARNESS, lane=lane,
                  targets=pin(encode(tasks)), request=pin(request), output=pin(result.stdout),
                  records=pin(encode(dict(zip(order, parsed[2:])))), controls=parsed[:2], uses=[])
    for h, raw in ((report["records"], encode(dict(zip(order, parsed[2:])))),
                   (report["output"], result.stdout), (pin(encode(report)), encode(report))):
        t.put(private, "closure83-" + h, raw)
    print(lane, pin(encode(report)), report["records"], report["controls"],
          Counter((hit, unknown) for _, hit, unknown in parsed[2:]), flush=True)


LANES = {"a": "f15e99dd5ec636994b75826ead8720e37163d49f5b46106136004f90ffaba578",
         "b": "c63246aa3a40ccde453aa93069dd91b7bf3ba6dea6b91e434ef846538f045401"}
PARENT = "foundationexpansion"
ALIAS = "foundationclosure"


def readback(private, tasks):
    results = []
    for lane, digest in LANES.items():
        def read(h):
            raw = t.read(private, "closure83-" + h)
            check(pin(raw) == h)
            return raw
        report = json.loads(read(digest))
        check(report["build"] == v.notation_check.BUILD and report["lane"] == lane)
        check(report["harness"] == HARNESS and report["targets"] == pin(encode(tasks)))
        lines = read(report["output"]).splitlines()
        check(lines.pop() == b"COMPLETE" and len(lines) == len(tasks) + 2)
        values = [json.loads(line) for line in lines]
        check(values[:2] == report["controls"] == [[1, True, False], [3, True, False]])
        order = sorted(tasks, reverse=lane == "b")
        result = dict(zip(order, values[2:]))
        check(encode(result) == read(report["records"]))
        results.append(result)
    check(results[0] == results[1])
    return results[0]


def export(private, guard, formal, suffix, vocab):
    check(suffix in ("c", "d"))
    guard()
    batches, _, holds, root, notices, rights, evidence, _ = v.audit(private, guard, "Foundation")
    _, base, paths, built, _, deps = v.notation_check.inventory(private, guard)
    blocked = controls(private, guard, base, paths)
    check(root == base)
    rows, receipt = batches[PARENT]
    subset = [row for row in rows if holds[PARENT].get(row[0]["example_id"]) == "source_review"]
    tasks = {q["example_id"]: (x["path"], x["name"]) for q, x, *_ in subset}
    check(len(tasks) == len(subset) == 168)
    results = readback(private, tasks)
    modules = set().union(*(v.axel_replay.closure(k, deps) for k, _ in tasks.values()))
    check(modules <= built.keys())
    flagged = set()
    for path in modules:
        raw = t.read(root, paths[path])
        check(pin(raw) == paths[path])
        if not v.axel_review.covered(raw) and paths[path] != v.INTERNAL_LINK:
            flagged.add(path)
    check(flagged == {k for k, _ in blocked if k in modules})
    check(len(modules) == 60 and len(flagged) == 1)
    old = json.loads((v.paired79.e.REPORTS / "lineage.json").read_bytes())
    seen = set()
    for label in batches:
        parent = old["proof_" + label]
        original = private / f"admit_{label}_{suffix}"
        check(pin(t.read(original, "manifest.json")) == parent["manifest"])
        data = t.read(original, "direct.jsonl")
        check(pin(data) == parent["decision"]["files"]["direct.jsonl"])
        seen.update(json.loads(line)[1] for line in data.splitlines())
    pair = dict(packet=receipt["transport"], subset=receipt["subset"],
                producer=receipt["producer"], grants={})
    allowed, excluded, visible = set(), {}, []
    for q, x, source, file, _, _, state in subset:
        guard()
        check(state == "lexical_pass" and file["license"] == "Apache-2.0")
        check(source["dependency_notices"] == notices and file["sha256"] == paths[x["path"]])
        raw = t.read(root, file["sha256"])
        ex, a, r = v.original_offer.render(q, raw, x, source)
        visible.append((ex, a, r))
        head, body = ex["input_lean"], ex["target_lean"]
        key = q["example_id"]
        count, hit, unknown = results[key]
        check(pin((head + body).encode()) == a["original_sha256"])
        if count <= 0 or hit or unknown or any(
            n.split(".")[-1] in head + body or k == x["path"] for k, n in blocked
        ):
            excluded[key] = "source_review"
        elif not all(formal(z) and v.original_offer.clean_checked_original(z, PARENT)
                     for z in (head, body, head + body)):
            excluded[key] = "formal_hold"
        elif a["original_sha256"] in seen:
            excluded[key] = "duplicate_text"
        else:
            allowed.add(key)
            seen.add(a["original_sha256"])
    check(len(allowed) + len(excluded) == 168)
    for data in (sorted(allowed), excluded, sorted(modules)):
        t.put(private, "decision83-" + pin(encode(data)), encode(data))
    decision = dict(lanes=LANES, harness=HARNESS, inputs=pin(encode(tasks)), sources=SOURCES,
                    modules=pin(encode(sorted(modules))), build=v.notation_check.BUILD,
                    parent=old["release_verification_81"]["projects"]["Foundation"]["claims"],
                    producer_review=c.PACKET, holds=dict(Counter(excluded.values())),
                    retained=168, ready=len(allowed), excluded=pin(encode(excluded)),
                    positive=pin(encode(sorted(allowed))), teacher=None, training=False, release=False)
    claim = t.put(private, "claims83-" + pin(encode(decision)), encode(decision))
    manifests = {}
    for source, role in [(False, "proof_supervision"), (True, "source_lm")]:
        role_key = role.split("_")[0] + "_"
        prev = old[role_key + PARENT]["decision"]
        check(receipt["manifests"][role] == prev["offer"] and prev["packet"] == pair["packet"])
        check(prev["subset"] == pair["subset"] and prev["producer"] == pair["producer"])
        check(prev["inventory"]["source_review"]["records"] == 168)
        pair["grants"][role] = dict(manifest=prev["offer"], **{k: prev[k] for k in ("rights", "rows", "parser")})
        replay = prev["replay"] + list(LANES.values()) + [claim]
        manifests[role_key + ALIAS] = v.released_export.write(
            private, vocab, ALIAS, suffix, pair, visible, allowed, source,
            holds=excluded, license_id="Apache-2.0", replays=list(enumerate(replay)))
    return dict(review=decision, claims=claim, roles=manifests)
