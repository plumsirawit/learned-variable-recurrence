"""Frozen extended MIT proof replay. No economics or source-only admission."""

from pathlib import Path
import json
from . import released as e, released_grants as rg, released_replay as rr
from . import transport as t, screen_subset
from .digest_offer import check, encode, pin, validate

REGISTERS = {
    15: "ed80aa7f6c7f3c40ba02707836f4241f45af3e8b031d205189af7bc7c0a59b42",
    16: "74d8e661ad74a675ce093fdf14cc30a0393ef173f22c4c2607c829a7cb81ac84",
}
PACKETS = {
    15: (
        "ed0c3fa854dd66901aedd6f7de60c68475bd9c7a09e9eec74529c2877c456c02",
        "36379825dfdfe04a43c479dafccf54ac91cb7e7c627c29a29a05b08a607427b8",
        "c43f6dfc22de63ca301f4b3ad9d76535e9b4341d",
    ),
    16: (
        "efc846318f0d7802963a76dac0103b8de3db3b785fdc0260f785c7bdbc1fe7eb",
        "73752ee14d75ec07695e99b744b6d9a11efe10dd65cb417e5a8e528a33136d94",
        "dbbeedd8b284a6778196784063ee67f92a5ec035",
    ),
}
COHORTS = {
    "tautexp": (15, 56, "tautexp", "Tautology", e.LIBS["Tautology"]),
    "bhptscalebhpt": (
        15,
        57,
        "bhptscale",
        "BHPT",
        "3c115160b65a065b853f1a0c1e02118c61110ca8bc13305834dfe93ec9bb36f1",
    ),
    "tautvolume": (
        16,
        59,
        "tautvolume",
        "Tautology",
        "0364cd29dd9eb73df2b883fd77ef7131309cd84fa194ca2373808f7cc4980e22",
    ),
}


def packet(private, digest, guard):
    local = private / "direct22"
    folder = t.stage(local, digest, guard)
    raw = t.read(local / "inbox" / digest, "transport.json", 1 << 20)
    check(pin(raw) == digest)
    files = json.loads(raw)["files"]
    pins = {v["path"]: k for k, v in files.items()}
    check(len(pins) == len(files))
    return folder, pins


def linked(private, guard, label, settings, *, packet_spec=None, register=None, groups=COHORTS):
    reg, slot, group, project, lib = settings
    src, grant, producer = PACKETS[reg] if packet_spec is None else packet_spec
    raw = (
        Path(__file__).resolve().parents[1] / "reports/track_e" / f"screening{reg}.json"
    ).read_bytes()
    check(pin(raw) == (REGISTERS[reg] if register is None else register))
    entry = json.loads(raw)[label]
    folder, pins = packet(private, src, guard)
    name = f"e-evidence-20261222-{group}-01"
    cohorts = e.ej.archive(
        folder / name,
        pins[name + "/manifest.json"],
        "crosswalk.json.xz",
        sum(v[2] == group for v in groups.values()),
    )
    (c,) = [item for item in cohorts if item["batch"].split("-")[2] == label]
    m = entry["offer"]
    check(
        c["batch"] == m["batch_id"]
        and c["projection"] == m["projection_sha256"]
        and c["staging"] == m["staging_sha256"]
    )
    source = t.private(folder / c["batch"])
    subset = screen_subset.load(
        source, private / "screening2" / f"additional{slot}.json", entry
    )
    records = {r["handle"]: r for r in validate(m, t.read(source, "screen.jsonl.gz"))}
    rows = []
    for q in c["strict"]:
        handle = q["evidence"]["handle"]
        x, r, f = e.ej.match_released(q, records.pop(handle), c, libraries={project: lib})
        check(m["source_revisions"] == {r["origin"]: r["revision"]})
        if handle in subset:
            check(subset.pop(handle) == e.ej.digest(q["evidence"]))
            rows.append((q, x, r, f, c, entry))
    check(not records and not subset and len(rows) == entry["retained"])
    _, grants = packet(private, grant, guard)
    pair = rg.pair(private, rows, {grant: grants}, scope=(grant, producer, {project: lib}))
    return rows, pair


def prepare(private, guard):
    inputs = []
    pairs = {}
    for label, spec in COHORTS.items():
        guard()
        rows, pair = linked(private, guard, label, spec)
        pairs[label] = pair
        inputs.extend(row[:4] for row in rows)
    check(len(inputs) == 1529 and len({q["example_id"] for q, *_ in inputs}) == 1529)
    digest = t.put(private, "wave-grants-" + pin(encode(pairs)) + ".json", encode(pairs))
    modules, tasks = rr.closure(private, guard, inputs=inputs)
    check(digest == "d5c5507a0be6744f43d55eba19d0553dc50a6ab7cc2c4073285b217d0c2857eb")
    check(len(modules) == 461 and len(tasks) == 214 and sum(map(len, tasks.values())) == 1527)
    print(digest, len(modules), len(tasks), sum(map(len, tasks.values())), flush=True)
    return digest, modules, tasks


def run(private, guard, lane):
    check(lane in ("a", "b"))
    digest, modules, tasks = prepare(private, guard)
    checker = pin(
        encode([pin(Path(rr.__file__).read_bytes()), pin(Path(__file__).read_bytes()), lane])
    )
    # Retain the exact, independently generated compiler inventories from the
    # interrupted builds. The new checker still revalidates every output digest.
    build_id = pin(
        encode(
            [
                "2af6ceac722f3842bd0a7df8c3cb9619610043d027a7aa4a89c28a8513984fbb",
                "e883027763b5f59e7d316fc010dd0bf65e514c57d8df827524a7b2446e309e22",
                lane,
            ]
        )
    )
    root = t.directory(private, "wave-" + pin(encode([build_id, digest])))
    ready = {k for k in modules if (root / (pin(encode(k)) + ".json")).exists()}
    if ready:
        check(len(ready) == 417 and all(k[0] == "BHPT" for k in modules.keys() - ready))
        check(all(set(modules[k][2]).issubset(ready) for k in ready))
        modules = {k: modules[k] for k in ready}
        tasks = {k: rows for k, rows in tasks.items() if k in ready}
        print(len(tasks), sum(map(len, tasks.values())), flush=True)
    return rr.check_modules(private, guard, modules, tasks, root, digest, checker)
