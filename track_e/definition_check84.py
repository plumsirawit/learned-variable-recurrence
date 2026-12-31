"""Verify corrected Foundation source grants against original and compiled definitions."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import lzma
from pathlib import Path
import time
from . import definitions84 as grant, definition_replay as d, notation_check as n
from . import review81, transport as t
from .digest_offer import check, pin, encode

PROJECT = "Foundation"
REGISTER = "69a4d1903d30716232b24a1dab5dff153239230ebc126dcee68893f208e7825b"


def inputs(private, guard):
    report = grant.inputs(private, guard)
    check(pin(encode(report)) == REGISTER)
    bound = grant.f.bind(private, guard)
    folder, _ = grant.w.packet(private, grant.PACKET, guard)
    batch = grant.f.BATCH.replace("e-screen-", "e-source-")
    data = t.read(folder / batch, "grant.json")
    check(pin(data) == grant.GRANT)
    orig, _ = grant.w.packet(private, grant.f.PACKET, guard)
    evidence = t.read(orig / grant.f.BATCH, "evidence.json.xz")
    surface = t.read(orig / grant.f.EXTRA, "surface.json")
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
    check(not selected and sum(map(len, groups.values())) == 117)
    return groups


def run(private, guard, mode, seconds=240):
    check(mode in ("source", "owner") and 0 < seconds <= 320)
    deadline = time.monotonic() + seconds
    check(pin(d.HARNESS.read_bytes()) == d.ENGINE)
    lib, base, idx, built, _, deps = n.inventory(private, guard)
    groups = inputs(private, guard)
    trees = n.b.runtime(private, guard)
    native = {}
    for path, item in built.items():
        guard()
        h = idx[path]
        raw = t.read(base, h)
        check(pin(raw) == h == item["source"])
        eligible = review81.axel_review.covered(raw) or h == review81.INTERNAL_LINK
        native[path] = dict(source=h, eligible=eligible)
    engine = pin(encode([d.ENGINE, REGISTER, n.BUILD, pin(Path(__file__).read_bytes()),
                         pin(Path(d.__file__).read_bytes()), mode]))
    folder = t.directory(private, "definition84-" + engine)

    def one(path):
        guard()
        tasks = groups[path]
        if path not in built:
            return dict(status="build", ok=[])
        raw = t.read(base, idx[path])
        check(pin(raw) == idx[path] == built[path]["source"])
        if mode == "source":
            stops = {r["spans"][-1]: name for name, r in tasks.items()}
            check(len(stops) == len(tasks))
            request = (
                "\n".join(f"{k} {v}" for k, v in sorted(stops.items())).encode()
                + b"\0"
                + raw[: max(stops)]
            )
        else:
            request = "\n".join(sorted(tasks)).encode()
        key = pin(encode([path, idx[path], pin(request), pin(encode(tasks))])) + ".json"
        if (folder / key).exists():
            rec = json.loads(t.read(folder, key))
            check(rec["request"] == pin(request) and rec["source"] == idx[path])
            data = t.read(folder, rec["output"])
            check(pin(data) == rec["output"])
        else:
            args = n.b.axel_build.command(trees, lib)
            args[args.index(str(n.b.native.rr.HARNESS_FILE))] = str(d.HARNESS)
            module = path[:-5].replace("/", ".")
            result = n.b.native.rr.call(args + ["-s8192", "--run", "/Replay.lean", mode, module], request)
            guard()
            if result is None:
                return dict(status="timeout", ok=[])
            if result.returncode or result.stderr or not result.stdout.endswith(b"COMPLETE\n"):
                diag = encode(
                    dict(
                        code=result.returncode, out=pin(result.stdout), err=pin(result.stderr)
                    )
                )
                return dict(
                    status="compiler", ok=[], diagnostic=t.put(folder, pin(diag), diag)
                )
            data = result.stdout
            t.put(folder, pin(data), data)
        ok = d.compare(data, mode, tasks)
        deps = []
        if mode == "owner":
            (imports,) = [
                json.loads(line[8:])
                for line in data.splitlines()
                if line.startswith(b"IMPORTS ")
            ]
            deps = sorted(
                x.replace(".", "/") + ".lean" for x in imports if x.startswith(PROJECT + ".")
            )
            check(path in deps and set(deps) <= built.keys())
            check("Batteries.Tactic.OpenPrivate" not in imports)
            if not all(native[dep]["eligible"] for dep in deps):
                return dict(status="dependency", ok=[])
        doc = dict(
            status="ok" if len(ok) == len(tasks) else "partial",
            ok=ok,
            request=pin(request),
            source=idx[path],
            output=pin(data),
            native=deps,
        )
        t.put(folder, key, encode(doc))
        return doc

    paths = sorted(groups)
    print(mode, len(paths), sum(map(len, groups.values())), flush=True)
    results = {}
    with ThreadPoolExecutor(4) as pool:
        for start in range(0, len(paths), 4):
            guard()
            if time.monotonic() >= deadline:
                return None
            batch = paths[start : start + 4]
            results.update(zip(batch, pool.map(one, batch), strict=True))
    guard()
    doc = encode(dict(results=results, native=native))
    digest = t.put(folder, pin(doc) + ".json", doc)
    report = dict(
        mode=mode,
        engine=engine,
        library=n.BUILD,
        receipt=digest,
        modules=len(native),
        files=dict(Counter(d["status"] for d in results.values())),
        matched=sum(len(v["ok"]) for v in results.values()),
        uses=[],
        training_authorization=False,
        release=False,
        admitted=0,
    )
    print(report, t.put(private, "checked84-" + mode + "-" + digest + ".json", encode(report)), flush=True)
    return report
