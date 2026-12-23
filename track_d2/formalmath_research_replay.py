"""Private MathResearch role package, reload and deterministic Lean 4.29 sample."""

from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
import time
from tokenizers import Tokenizer

from . import formalmath_overlap as join
from .formalmath_overlap import (
    guard,
    PRIVATE,
    require,
    pin,
    encode,
    sha,
    t,
    review,
    reserve,
    REPORTS,
)
from .formalmath_subset import SALT
from .custody_return import immutable

from track_e import paired79, paired81, paired84, replay84, math_research
from . import formalmath_research_evidence as evidence
from . import formalmath_research_join as mr

JOIN = "aedfa73bf8a1a2cb439e1d21a731bb9da5ee0c96fb6c2c04808f3f24196c8d31"
REV = "9a368c2e113188b54c3838c9bd1d046d67a0ca92"
BUILDS = [math_research.BUILD, replay84.BUILD]
OUT = REPORTS / "e_opt"
replay = review.replay


def ordering(path):
    relative = "formal/" + path
    raw = json.dumps(
        [SALT, REV, relative], ensure_ascii=False, separators=(",", ":")
    ).encode()
    return pin(raw), relative


def prepare():
    guard()
    join.s.guard()
    prior = (OUT / "fm_research_evidence1.json").read_bytes()
    require(
        pin(prior) == JOIN
        and json.loads(prior)["implementation"] == sha(Path(evidence.__file__))
    )
    src, _, members = evidence.inputs()
    credit = mr.combined.credits()["MathResearch"]
    require(credit["revision"] == REV == src["revision"])
    first, early, _, _ = replay.library(
        PRIVATE, guard, math_research.PROJECT, math_research.BUILD
    )
    second, late, sources, _ = replay84.library(PRIVATE, guard)
    built = early.keys() | late.keys()
    libraries = {path: (second if path in late else first) for path in built}
    require(len(built) == 2999)
    print("libraries", len(built), flush=True)
    files = {}
    tasks = defaultdict(list)
    records = {}
    roles = {}
    for label in mr.LABELS:
        if label == paired84.RESEARCH[0]:
            rows, receipt = paired84.selected(PRIVATE, guard)
        elif label == paired81.RESEARCH[0]:
            rows, receipt = paired81.selected(PRIVATE, guard, paired81.RESEARCH)
        else:
            (spec,) = [v for v in paired79.BATCHES if v[0] == label]
            rows, receipt = paired79.selected(PRIVATE, guard, spec)
        views = {}
        for name in (label, "source_" + label):
            d, other = join.s.paths(name)
            for part in ["manifest.json", "direct.jsonl", "ancestry.jsonl"]:
                files[name + "-" + part] = t.read(d, part)
                require(files[name + "-" + part] == t.read(other, part))
            manifest = files[name + "-manifest.json"]
            roles[name] = pin(manifest)
            require(roles[name] == join.s.OFFERS[name]["pin"])
            grant = json.loads(manifest)
            require(
                grant["license"] == "MIT"
                and grant["offer"] == receipt["manifests"][grant["uses"][0]]
            )
            views[name] = {
                u: (x, y)
                for _, u, x, y in map(
                    json.loads, files[name + "-direct.jsonl"].splitlines()
                )
            }
        proof = views[label]
        require(
            views["source_" + label] == {u: (x + y, "") for u, (x, y) in proof.items()}
        )
        ancestry = {
            eid: (u, rhash)
            for u, eid, _, rhash in map(
                json.loads, files[label + "-ancestry.jsonl"].splitlines()
            )
        }
        for q, x, r, f, _, _, status in rows:
            guard()
            if q["example_id"] not in ancestry:
                continue
            uid, h = ancestry.pop(q["example_id"])
            require(
                status == "lexical_pass"
                and h == q["receipt_sha256"]
                and uid == x["declaration"]
            )
            path = x["path"]
            require(uid not in records and path in built and r["revision"] == REV)
            base, digest = sources[path]
            raw = t.read(base, digest)
            require(pin(raw) == digest == f["sha256"] and r["teacher"] is None)
            a, b = x["offsets"]
            split = q["row"]["syntax"]["assignment"][1]
            require(0 <= a < split < b <= len(raw) and pin(raw[a:b]) == uid)
            require(proof[uid] == (raw[a:split].decode(), raw[split:b].decode()))
            require(f["license"] == "MIT" and f["attribution"] and r["modification"])
            eid, receipt_hash, path_ref, offsets, k = members.pop(uid)
            require(
                [eid, receipt_hash, path_ref, offsets]
                == [q["example_id"], h, "formal/" + path, [a, b]]
            )
            original = src["candidate_records"][k]
            require(
                original["statement_sha256"] == pin(raw[a : split - 2])
                and original["proof_sha256"] == pin(raw[split:b])
                and raw[split - 2 : split] == b":="
            )
            require(
                f["attribution"] == src["source_files"][path_ref]["attribution"]
                and f["notice"] == src["source_files"][path_ref]["notice"]
            )
            records[uid] = dict(
                cohort=label,
                path="formal/" + path,
                source=digest,
                offsets=[a, split, b],
                family=q["evidence"]["family"],
                type_digest=pin(encode(q["type"])),
                receipt=h,
                attribution=f["attribution"],
                modification=r["modification"],
                notice=f["notice"],
            )
            tasks[path].append((q, x))
        require(not ancestry)
        print("bound", len(records), flush=True)
    require(not members and len(records) == 1071 and len(tasks) == 699)
    files["LICENSE"] = t.read(next(iter(sources.values()))[0], review.g.e.c.MIT)
    require(pin(files["LICENSE"]) == review.g.e.c.MIT)
    files["provenance.json"] = encode(records)
    files["tokenizer.json"] = t.read(join.s.BASE, "tokenizer.json")
    manifest = dict(
        schema="formal-math/private-research-1",
        origin="https://github.com/AxelHu/math-research",
        revision=REV,
        license="MIT",
        teacher=None,
        teacher_scope="Direct Track E generation only",
        upstream_ai_assistance=credit,
        join=JOIN,
        split="train",
        grants=roles,
        library=BUILDS,
        uses=[],
        training=False,
        release=False,
        redistribution_cleared=0,
        files={k: pin(v) for k, v in files.items()},
    )
    files["package.json"] = encode(manifest)
    return libraries, sources, tasks, files


def recount(folder, package):
    raw = t.read(folder, "package.json")
    require(pin(raw) == package)
    doc = json.loads(raw)
    require(not doc["uses"] and not doc["release"] and not doc["training"])
    require(set(os.listdir(folder)) == set(doc["files"]) | {"package.json"})
    files = {k: t.read(folder, k) for k in doc["files"]}
    require({k: pin(v) for k, v in files.items()} == doc["files"])
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    meta = json.loads(files["provenance.json"])
    counts = Counter()
    statements = set()
    by_role = defaultdict(dict)
    for name, h in doc["grants"].items():
        manifest = files[name + "-manifest.json"]
        require(pin(manifest) == h)
        grant = json.loads(manifest)
        require(grant["vocab_measurement"] == pin(files["tokenizer.json"]))
        for key, value in grant["files"].items():
            require(pin(files[name + "-" + key]) == value)
        role = "source" if name.startswith("source_") else "whole"
        for typ, u, x, y in map(json.loads, files[name + "-direct.jsonl"].splitlines()):
            require(
                typ == role and u not in by_role[typ] and pin((x + y).encode()) == u
            )
            require(meta[u]["cohort"] == name.removeprefix("source_"))
            require(join.s.formal(x) and (not y or join.s.formal(y)))
            by_role[typ][u] = x + y
            if typ == "source":
                require(not y)
                counts.update(dense_bpe=len(tok.encode(x).ids))
            else:
                require(y)
                statements.add(x)
                counts.update(proofs=1, answer_bpe=len(tok.encode(y).ids))
    require(
        by_role["whole"] == by_role["source"] and by_role["whole"].keys() == meta.keys()
    )
    require(counts == dict(proofs=1071, dense_bpe=109480, answer_bpe=51906))
    counts.update(
        statements=len(statements),
        families=len({v["family"] for v in meta.values()}),
        types=len({v["type_digest"] for v in meta.values()}),
    )
    return counts


def run(label):
    deadline = time.monotonic() + 305
    libraries, sources, tasks, files = prepare()
    package = pin(files["package.json"])
    folder = t.directory(PRIVATE, "fm-research-" + package)
    fresh = PRIVATE / ("fm-research-check-" + label)
    fresh.mkdir(mode=0o700)
    for k, v in files.items():
        guard()
        immutable(folder / k, v)
        immutable(fresh / k, t.read(folder, k))
    counts = recount(fresh, package)
    selected = sorted(tasks, key=ordering)[:16]
    total = sum(len(tasks[k]) for k in selected)
    print("reloaded", counts["proofs"], len(selected), total, flush=True)
    engines = replay.build.trees(PRIVATE, guard)
    require(sha(replay.ext.HARNESS) == replay.ext.HARNESS_DIGEST)
    engine = pin(
        encode(
            [
                package,
                selected,
                BUILDS,
                replay.ext.HARNESS_DIGEST,
                replay.build.e.RUNTIME429,
                replay.build.smoke.COPIES["expansion"],
                *[
                    sha(Path(f))
                    for f in (
                        __file__,
                        replay84.__file__,
                        math_research.__file__,
                        paired79.__file__,
                        paired81.__file__,
                        paired84.__file__,
                        replay.build.__file__,
                        replay.rr.__file__,
                        replay.ext.__file__,
                    )
                ],
            ]
        )
    )
    cache = t.directory(PRIVATE, "fm-research-replay-" + engine)

    def one(path):
        guard()
        base, h = sources[path]
        raw = t.read(base, h)
        require(pin(raw) == h)
        wanted = replay.ext.targets(raw, tasks[path])
        require(len(wanted) == len(tasks[path]))
        header = "\n".join(f"{stop} {v[1]}" for stop, v in sorted(wanted.items()))
        request = header.encode() + b"\0" + raw[: max(wanted)]
        key = pin(encode([engine, path, h, pin(request)])) + ".json"
        if not (cache / key).exists():
            args = replay.build.command(engines, libraries[path])
            args[args.index(str(replay.rr.HARNESS_FILE))] = str(replay.ext.HARNESS)
            module = path[:-5].replace("/", ".")
            result = replay.rr.call(
                args + ["-s8192", "--run", "/Replay.lean", module], request
            )
            guard()
            if result is None:
                return dict(status="timeout", passed=0, submitted=len(wanted))
            if (
                result.returncode
                or result.stderr
                or not result.stdout.endswith(b"COMPLETE\n")
            ):
                diag = encode(
                    [result.returncode, pin(result.stderr), pin(result.stdout)]
                )
                t.put(cache, "failure-" + label + "-" + key, diag)
                return dict(status="compiler", passed=0, submitted=len(wanted))
            output = t.put(cache, pin(result.stdout), result.stdout)
            t.put(cache, key, encode(dict(request=pin(request), output=output)))
        rec = json.loads(t.read(cache, key))
        data = t.read(cache, rec["output"])
        require(
            rec["request"] == pin(request)
            and pin(data) == rec["output"]
            and data.endswith(b"COMPLETE\n")
        )
        expected = sorted(q["example_id"] for q, x in tasks[path])
        ok = replay.rr.compare(data, wanted)
        return dict(
            status="ok" if ok == expected else "partial",
            passed=len(ok),
            submitted=len(expected),
            receipt=rec,
        )

    results = {}
    with ThreadPoolExecutor(3) as pool:
        for i in range(0, len(selected), 3):
            guard()
            if time.monotonic() >= deadline:
                break
            group = selected[i : i + 3]
            results.update(zip(group, pool.map(one, group), strict=True))
            print("verified", len(results), flush=True)
    guard()
    join.s.guard()
    raw = encode(results)
    digest = t.put(cache, "results-" + pin(raw) + ".json", raw)
    passed = sum(v["passed"] for v in results.values())
    submitted = sum(v["submitted"] for v in results.values())
    return dict(
        join=JOIN,
        package=package,
        files=len(files),
        bytes=sum(map(len, files.values())),
        counts=counts,
        engine=engine,
        receipt=digest,
        modules=len(tasks),
        selected=len(selected),
        completed=len(results),
        outcomes=Counter(v["status"] for v in results.values()),
        sample_size=total,
        passed=passed,
        unmatched=submitted - passed,
        pending=total - submitted,
        finished=len(results) == len(selected),
        admitted=0,
        redistribution_cleared=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = OUT / ("fm_research_replay" + label + ".json")
    require(not target.exists())
    with reserve("eo_mrreplay", 395, 4):
        result = run(label)
        guard()
        immutable(
            target, (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
        )
