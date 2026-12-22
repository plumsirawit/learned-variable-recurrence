"""Match replayed theorem types against local, exact compiled owners and import inventories."""

from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from . import project_link as link, project_replay as pr, project_receipts as receipts
from . import project_audit as audit, transport as t, economics_assets as ea
from .digest_offer import pin, check, encode

HARNESS = Path(__file__).with_name("Owner436.lean")
OWNER = "eb73ad982c98965a1a0e0fa0601ea9287523287edf5c7d15d5eba8edd56beb48"
REGISTER = "0a131312e9919583d8730082181f8327e6ff8d32d5d2a1c41d84f30f4a0d2550"
PAIRED = "48d0e6c810d8e3dbc1e8d53fabd6ba7b7025e12aa7fcaad98e32beb915581258"
SUPPLEMENT = {"BrownianMotion", "LeanArchitect", "checkdecls", "subverso"}


def replays(private, guard, project):
    base = Path(__file__).resolve().parents[1] / "reports/track_e"
    data = (base / "projects436.json").read_bytes()
    dual = (base / "paired436.json").read_bytes()
    check(pin(data) == REGISTER and pin(dual) == PAIRED and pin(HARNESS.read_bytes()) == OWNER)
    data, dual = json.loads(data), json.loads(dual)
    check(
        dual["register"] == REGISTER
        and pin(Path(receipts.__file__).read_bytes()) == dual["reviewer"]
    )
    for name, h in data["software"].items():
        check(pin(Path(__file__).with_name(name).read_bytes()) == h)
    a, b = dual["first"][project], dual["second"][project]
    receipts.same(a, b)
    ids = receipts.verify(private, guard, data, a)
    check(ids == receipts.verify(private, guard, data, b))
    return data, a, ids


def grants(private, guard, project, data):
    for i in pr.GROUPS[project]:
        spec = [*link.pi.SCOPES, link.RECOVERED][i]
        label = spec[0]
        rows, pair = link.linked(private, guard, spec)
        check(pin(encode(pair)) == data["source_commitments"][label])
        yield label, rows, pair


def notices(private, project, r):
    check(r["teacher"] is None and not r["uses"] and r["project"] == project)
    deps = r["dependency_notices"]
    if project == "MathFinLib":
        check(
            pin(encode(deps))
            == "6fb9334653271186d43220948bc9c4c7c85ab183a62c2cff1a457733d72f3aa7"
        )
        deps = {k: v for k, v in deps.items() if k not in SUPPLEMENT}
    check(pin(encode(deps)) == ea.DEPS)
    for v in deps.values():
        check(v["license"] in ("Apache-2.0", "MIT") and not v["uses"])
        check(pin(t.read(private / "econ_sources", v["notice"])) == v["notice"])
    if project == "Nyll":
        check(
            r["root_notice_sha256"]
            == pin(r["root_notice"].encode())
            == "639d0387cdd87947a0e49193c5806bd111b47b8e5c1bdfea6619e08f861c1c97"
        )
        check(
            r["dependency_review"]
            == "5f2efe11a9c22a07a2db119c9c89adc53cfac85f013c17e8a528dd4c05e826b3"
        )
        check(
            r["native_import_closure"]
            == "4ee008e3f4b500200f0d109812e4e7c9f2855c4ec30eebddc1001cbf123dcf3a"
        )


def parse(raw, wanted, module, built):
    lines = raw.splitlines()
    check(lines and lines[-1] == b"COMPLETE")
    headers = [json.loads(line[8:]) for line in lines if line.startswith(b"IMPORTS ")]
    (imports,) = headers
    check(module in imports and len(set(imports)) == len(imports))
    project = module.split(".")[0]
    native = set()
    for name in imports:
        root = name.split(".")[0]
        check(root not in SUPPLEMENT)
        if root == project:
            path = name.replace(".", "/") + ".lean"
            check(path in built)
            native.add(path)
    found = {}
    for line in lines:
        if not line.startswith(b"OWNER "):
            continue
        name, owner, ty, ax = json.loads(line[6:])
        check(name in wanted and name not in found and owner == module)
        expected, axioms, uid = wanted[name]
        check(
            set(ax) <= link.ej.AXIOMS and sorted(ax) == axioms and pin(encode(ty)) == expected
        )
        found[name] = uid
    return dict(
        ok=sorted(found.values()),
        native=sorted(native),
        imports=pin(encode(sorted(imports))),
        output=pin(raw),
    )


def run(private, guard, project):
    data, previous, eligible = replays(private, guard, project)
    root, built, inventory = audit.audit(private, guard, project, "a")
    check(inventory == data["project_builds"][project])
    tasks = defaultdict(dict)
    paired = {}
    reviewed = set()
    for label, rows, pair in grants(private, guard, project, data):
        paired[label] = pair
        for r in rows[0][4]["source_reviews"].values():
            notices(private, project, r)
            reviewed.update(r["files"])
        for q, x, r, f, c, entry, state in rows:
            uid = q["example_id"]
            if uid not in eligible:
                continue
            eligible.remove(uid)
            path = x["path"]
            check(state == "lexical_pass" and built[path]["source"] == f["sha256"])
            check(x["name"] not in tasks[path] and not any(ch.isspace() for ch in x["name"]))
            tasks[path][x["name"]] = [pin(encode(q["type"])), sorted(x["axioms"]), uid]
    check(not eligible and pin(encode(paired)) == previous["grants"])
    check(len(tasks) == previous["files"]["ok"])
    key = pin(encode([project, OWNER, PAIRED, pin(Path(__file__).read_bytes())]))
    folder = t.directory(private, "owners-" + key)

    def one(path):
        guard()
        wanted = tasks[path]
        marker = pin(encode([path, wanted])) + ".json"
        module = path[:-5].replace("/", ".")
        if (folder / marker).exists():
            item = json.loads(t.read(folder, marker))
            raw = t.read(folder, item["output"])
            check(parse(raw, wanted, module, built) == item)
            return item
        args = pr.command(private, root / "library", project, path)
        args[args.index(str(pr.HARNESS))] = str(HARNESS)
        check(args[-1] == module and pin(HARNESS.read_bytes()) == OWNER)
        result = pr.rr.call(args, "\n".join(sorted(wanted)).encode())
        guard()
        if result is None:
            return dict(ok=[], native=[], failure="timeout")
        if result.returncode or result.stderr or not result.stdout.endswith(b"COMPLETE\n"):
            diag = encode(
                dict(
                    stderr=result.stderr.decode(errors="replace"),
                    stdout=result.stdout.decode(errors="replace"),
                    code=result.returncode,
                )
            )
            t.put(folder, "failed-" + pin(diag) + ".json", diag)
            return dict(ok=[], native=[], failure="compiler")
        t.put(folder, pin(result.stdout), result.stdout)
        item = parse(result.stdout, wanted, module, built)
        t.put(folder, marker, encode(item))
        return item

    paths = sorted(tasks)
    first = one(paths[0])
    print(project, "first", len(first["ok"]), first.get("failure"), flush=True)
    check(first["ok"])
    with ThreadPoolExecutor(6) as pool:
        results = dict(zip(paths, [first, *pool.map(one, paths[1:])], strict=True))
    guard()
    raw = encode(results)
    digest = t.put(folder, "owners-" + pin(raw) + ".json", raw)
    missing = {path for v in results.values() for path in v["native"] if path not in reviewed}
    unreviewed = sum(
        len(v["ok"]) for v in results.values() if missing.intersection(v["native"])
    )
    counts = Counter(x.get("failure", "completed") for x in results.values())
    report = dict(
        project=project,
        key=key,
        receipt=digest,
        matched=sum(len(v["ok"]) for v in results.values()),
        files=dict(counts),
        unreviewed_modules=len(missing),
        affected=unreviewed,
        admitted=0,
        uses=[],
    )
    t.put(folder, "report-" + digest + ".json", encode(report))
    print(report, flush=True)
    return report
