"""Bind the original definition checks and resolve restricted module imports separately."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from . import definition_closure84 as c, definition_check84 as r, transport as t
from .digest_offer import check, pin, encode

PINS = {"source": "e24e261bfe131c3d88c87a77dab0f70ab4379272c5b9b7f2412f28e943f4749f",
        "owner": "f26137e93b83de1583c4a0dfbb9a9d28de0669c0b993bd3c07f92d542ace4489"}


def read(private, guard, mode, groups):
    raw = t.read(private, "window84A-" + mode + ".json")
    check(pin(raw) == PINS[mode])
    doc = json.loads(raw)
    check(doc["library"] == r.n.BUILD and doc["mode"] == mode)
    check(not doc["admitted"] and not doc["uses"] and not doc["training_authorization"])
    engine = pin(encode([r.d.ENGINE, r.REGISTER, r.n.BUILD, pin(Path(r.__file__).read_bytes()),
                         pin(Path(r.d.__file__).read_bytes()), mode]))
    check(doc["engine"] == engine)
    folder = t.private(private / ("definition84-" + engine))
    raw = t.read(folder, doc["receipt"] + ".json")
    check(pin(raw) == doc["receipt"])
    rows = json.loads(raw)["results"]
    check(rows.keys() == groups.keys())
    for path, item in rows.items():
        guard()
        if item["status"] == "ok":
            data = t.read(folder, item["output"])
            check(pin(data) == item["output"])
            check(r.d.compare(data, mode, groups[path]) == item["ok"])
            check(len(item["ok"]) == len(groups[path]))
        else:
            check(not item["ok"] and item["status"] in ("build", "dependency"))
    return rows


def verify(private, guard):
    groups = r.inputs(private, guard)
    lib, base, idx, built, _, deps = r.n.inventory(private, guard)
    tasks = c.supported(groups, built)
    controls = c.prior.controls(private, guard, base, idx)
    evidence = c.readback(private, tasks)
    check(set(evidence) == set(tasks))
    source = read(private, guard, "source", groups)
    owner = read(private, guard, "owner", groups)
    trees = r.n.b.runtime(private, guard)
    folder = t.directory(private, "owner84-" + pin(encode([PINS, c.LANES, pin(Path(__file__).read_bytes())])))

    def recover(path):
        guard()
        row = owner[path]
        if path not in built:
            check(row["status"] == source[path]["status"] == "build")
            return []
        check(source[path]["status"] == "ok" and source[path]["source"] == idx[path])
        names = groups[path]
        if row["status"] == "dependency":
            request = "\n".join(sorted(names)).encode()
            key = pin(encode([path, pin(request)])) + ".json"
            if not (folder / key).exists():
                b = r.n.b
                check(pin(r.d.HARNESS.read_bytes()) == r.d.ENGINE)
                args = b.axel_build.command(trees, lib)
                args[args.index(str(b.native.rr.HARNESS_FILE))] = str(r.d.HARNESS)
                module = path[:-5].replace("/", ".")
                result = b.native.rr.call(args + ["-s8192", "--run", "/Replay.lean", "owner", module], request)
                guard()
                check(result is not None and result.returncode == 0 and not result.stderr)
                t.put(folder, key, encode(t.put(folder, pin(result.stdout), result.stdout)))
            h = json.loads(t.read(folder, key))
            data = t.read(folder, h)
            check(pin(data) == h and b"Batteries.Tactic.OpenPrivate" not in data)
            (imports,) = [json.loads(x[8:]) for x in data.splitlines() if x.startswith(b"IMPORTS ")]
            native = {k.replace(".", "/") + ".lean" for k in imports if k.startswith("Foundation.")}
            ok = r.d.compare(data, "owner", names)
        else:
            check(row["source"] == idx[path])
            ok, native = row["ok"], set(row["native"])
        check(ok == source[path]["ok"] and native == r.review81.axel_replay.closure(path, deps))
        return ok

    with ThreadPoolExecutor(4) as pool:
        matches = [k for batch in pool.map(recover, sorted(groups)) for k in batch]
    check(len(matches) == len(tasks) and set(matches) == set(tasks))
    allowed = set()
    for key in matches:
        path, name = tasks[key]
        text = groups[path][name]["text"]
        count, hit, unknown = evidence[key]
        if count > 0 and not hit and not unknown and all(
            k != path and n.split(".")[-1] not in text for k, n in controls
        ):
            allowed.add(key)
    check(len(allowed) <= 71)
    guard()
    print("matched", len(matches), "eligible before formal filter", len(allowed), flush=True)
    return groups, allowed
