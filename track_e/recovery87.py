"""Verify geometry and pruned class-field inventories. Recover inert sources only."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection, HTTPException
import json
from pathlib import Path
from time import monotonic
from . import breadth as b, geometry_definitions as geo, transport as t
from .digest_offer import check, encode, pin

REGISTER = "b8f6d15241fe1522932ae46d23fb9a97ea9e12498567c1b17b06c9aa9aaad812"
ROOT = Path(__file__).resolve().parents[1] / "reports/track_e"
LABELS = ("differentialfinalbreadth0", "differentialfinalbreadth1", "differentialfinalbreadth2",
          "classfieldrecovery")
SIZES = (27400903, 27402973, 27403015, 30089656)
PRUNED = "classfield-reconciled-recovery/library/"
CACHE = "classfield-volume-recover/compiler/"


def register():
    raw = (ROOT / "deliveries87.json").read_bytes()
    check(pin(raw) == REGISTER)
    doc = json.loads(raw)
    check(pin((ROOT / "screening33.json").read_bytes()) == doc["screening33"])
    return doc["deliveries"]


def delivery(index, environment):
    key = LABELS[index]
    name = (f"e-evidence-20261222-{key}-environment-01" if environment
            else f"e-screen-{key}-20261222-01")
    ((packet, h),) = [(p, row["manifests"][name]) for p, row in register().items()
                     if name in row["manifests"]]
    return dict(packet=packet, manifests={name: dict(digest=h)})


def inventory(private, guard, index):
    kind = "pruned-native-436-inventory" if index == 3 else "released-external-cache-inventory"
    doc = b.read_inventory(private, guard, delivery(index, True), kind, SIZES[index])
    (r,) = doc["records"]
    project = "Nyll" if index == 3 else b.PROJECT
    check(project == r["project"])
    check((r["origin"], r["source_revision"]) == b.src.PROJECTS[project][:2])
    check(not any(r[k]["uses"] for k in ("compiler", "build_plan", "environment")) and not r["uses"])
    check(pin(encode(r["build_plan"]) + b"\n") == r["build_plan_sha256"])
    check(r["compiler"]["release"] == b.prior.mc.assets.ARCHIVE)
    check(pin(encode(r["library_files"])) == r["environment"]["library"])
    check(len(r["library_files"]) == r["environment"]["file_count"])
    return r


def pruned_scope(r, old):
    lib = r["library_files"]
    cache = {k[len(CACHE):]: h for k, h in lib.items() if k.startswith(CACHE)}
    check(len(cache) == 118755 and cache.items() <= old["library_files"].items())
    native = {k[len(PRUNED):]: h for k, h in lib.items() if k.startswith(PRUNED)}
    check(len(native) == 1948 * 6 and len(native) + len(cache) == len(lib))
    compiled = {k[:-6] + ".lean" for k in native if k.endswith(".olean")}
    check(len(compiled) == 1948 and all(b.src.allowed("Nyll", path) for path in compiled))
    records = r["required_source_records"]
    closure = r["native_import_closure"]
    check(closure.keys() == r["source_scope"].keys() and len(closure) == 292)
    seen = set()
    for k, row in closure.items():
        check(row["status"] == "clear" and not row["holds"] and not row["uses"])
        check(row["module"] == k[:-5].replace("/", "."))
        seen.update(row["imported"])
    check(len(records) == len(seen) == 870 and records.keys() <= compiled)
    for path, row in records.items():
        check(row["module"] == path[:-5].replace("/", ".") and not row["uses"])
    check(seen == {r["module"] for r in records.values()})
    ns = r["source_notices"]
    check(all(ns[k] == old["source_notices"][k] for k in
              ("dependency_review", "dependency_supplement", "source_supplement", "text", "sha256")))
    review = ns["rights_reconciliation"]
    check(not review["uses"] and not review["training_authorization"])
    check(review["source_revision"] == r["source_revision"])
    return {k: v["source_sha256"] for k, v in records.items()}


def scope(private, guard, project):
    check(project in ("Nyll", b.PROJECT))
    if project == "Nyll":
        base, previous = b.prior.index(private, guard, project)
        old = b.src.scope(private, guard, project)[0][0]
        r = inventory(private, guard, 3)
        expected = pruned_scope(r, old)
        check(r["source_scope"].items() <= expected.items())
        paths = set(expected)
    else:
        old, base, previous = geo.index(private, guard)
        r = inventory(private, guard, 0)
        lib = r["library_files"]
        check(old["library_files"].items() <= lib.items())
        paths = {k[len(b.src.prior.PREFIX):-6] + ".lean" for k in lib
                 if k.startswith(b.src.prior.PREFIX) and k.endswith(".olean")}
        check(len(paths) == 3520)
        expected = dict(r["source_scope"])
        for i in (1, 2):
            other = inventory(private, guard, i)
            for key in ("compiler", "configuration", "dependencies", "library_files",
                        "source_license", "source_notices", "environment"):
                check(r[key] == other[key])
            for k, h in other["source_scope"].items():
                check(expected.setdefault(k, h) == h)
    check(r["compiler"] == old["compiler"])
    check(r["configuration"]["lakefile_sha256"] == old["configuration"]["lakefile_sha256"])
    check(r["source_license"] == previous["LICENSE"] == pin(r["license_text"].encode()))
    check(r["source_notices"]["sha256"] == previous["NOTICE"] == pin(r["source_notices"]["text"].encode()))
    check(expected.keys() <= paths and all(b.src.allowed(project, k) for k in paths))
    check(all(previous[k] == expected[k] for k in previous.keys() & expected.keys()))
    expected.update({k: h for k, h in previous.items() if k in paths or k in ("LICENSE", "NOTICE")})
    return r, base, previous, paths, expected


def recover(private, guard, project):
    r, base, old, paths, expected = scope(private, guard, project)
    origin, rev = b.src.PROJECTS[project][:2]
    root = t.directory(private, "recovery87-" + rev)
    order = sorted(set(paths) | {"LICENSE", "NOTICE"})
    deadline = monotonic() + 240

    def worker(i):
        conn = HTTPSConnection("raw.githubusercontent.com", timeout=12)
        output = {}
        try:
            for name in order[i::4]:
                guard()
                check(monotonic() < deadline)
                marker = pin(encode(name)) + ".json"
                if name in old:
                    raw = t.read(base, old[name], 4 << 20)
                elif (root / marker).exists():
                    note = json.loads(t.read(root, marker))
                    check(note["path"] == name and note["revision"] == rev)
                    raw = t.read(root, note["sha256"], 4 << 20)
                    check(pin(raw) == note["sha256"])
                else:
                    for attempt in range(2):
                        try:
                            conn.request(
                                "GET",
                                f"/{origin}/{rev}/{name}",
                                headers={"Accept-Encoding": "identity"},
                            )
                            with conn.getresponse() as reply:
                                check(reply.status == 200)
                                raw = reply.read((4 << 20) + 1)
                            break
                        except (HTTPException, TimeoutError, ConnectionError):
                            conn.close()
                            if attempt:
                                raise
                guard()
                check(0 < len(raw) <= 4 << 20 and b"\0" not in raw)
                raw.decode()
                h = pin(raw)
                check(name not in expected or expected[name] == h)
                t.put(root, h, raw)
                t.put(root, marker, encode(dict(path=name, revision=rev, sha256=h)))
                output[name] = h
        finally:
            conn.close()
        return output

    with ThreadPoolExecutor(4) as pool:
        idx = {k: h for part in pool.map(worker, range(4)) for k, h in part.items()}
    guard()
    check(set(order) == idx.keys())
    return t.put(root, "index.json", encode(idx)), len(paths), len(paths & old.keys()), pin(encode(expected))


def selected(private, guard, i):
    from . import evidence_join as ej, screen_subset

    packet = delivery(i, False)["packet"]
    root, pins = b.release_wave.packet(private, packet, guard)
    key = LABELS[i]
    entry = json.loads((ROOT / "screening33.json").read_bytes())[key]
    offer = entry["offer"]
    check(pins[offer["batch_id"] + "/manifest.json"] == entry["manifest"])
    batch = root / offer["batch_id"]
    positives = screen_subset.load(batch, private / "screening2" / f"additional{103+i}.json", entry)
    name = f"e-evidence-20261222-{key}-01"
    (c,) = ej.archive(root / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1)
    check(c["batch"] == offer["batch_id"] and c["projection"] == offer["projection_sha256"])
    check(c["staging"] == offer["staging_sha256"] and len(c["strict"]) == offer["roles"]["proof_supervision"])
    paths = {}
    for q in c["strict"]:
        guard()
        handle = q["evidence"]["handle"]
        if handle not in positives:
            continue
        check(ej.digest(q["evidence"]) == positives.pop(handle))
        path = q["row"]["local_receipt"]["path"]
        r = c["source_reviews"][q["row"]["parent"]]
        check(r["teacher"] is None and not r["uses"])
        check(offer["source_revisions"] == {r["origin"]: r["revision"]})
        paths[handle] = (path, r["files"][path]["sha256"])
    check(not positives and len(paths) == entry["retained"])
    return paths
