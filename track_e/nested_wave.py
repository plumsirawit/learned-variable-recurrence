"""MIT release replay with project-specific compiler settings and pinned role grants."""

from pathlib import Path
import json
from . import release_wave as prev, released_replay as rr, wave_export, released as e
from . import transport as t, released_deps as deps
from .digest_offer import pin, encode, check

GRANT_PACKET = "d41ee76b4b047151f6862bb1e8614658c0f13b291f693a6a982aef75d535aecc"
REGISTER = "04059a78aaaf29e990e05c021ce99a207758102c76718124f41a24abe49895a7"
PRODUCER = "5b50b43a12da8b97e889a0be61826ac0395fafa9"
INVENTORY = "ea6345ad9049cbfbc5da24ad51e656fd6b4eacf714084de0a43e4f9f12c6b906"
BHPT = "168a15905ad87cac4e78b8517a6cdca36a7290b8c46a503260f607dc8a95b517"
TAUT = "3d0066713c639c8d46ca7390b3d08d4575887ea985f65d8a7e4360d17558bf25"
INPUTS = {
    "jamesvolume": "f2471fc31e98f01236a5ccd5dfda359d3a01722426792c211b6fd54319e7504b",
    "tautfinal": "37a5f78103434baca4c26c6fe7ee14c374e1ee03e1b46ef81059e513cbddace6",
    "nestedtaut": "5d96590fc9f16a23097b76b423e8e3736b4d120e09ae29f9a753111697fe0f45",
    "nestedjames": "5d96590fc9f16a23097b76b423e8e3736b4d120e09ae29f9a753111697fe0f45",
}
COHORTS = {
    "jamesvolumebhpt": (18, 61, "jamesvolume", "BHPT", BHPT),
    "jamesvolumeerdosposa": (18, 62, "jamesvolume", "ErdosPosa", e.LIBS["ErdosPosa"]),
    "jamesvolumepivotgray": (18, 63, "jamesvolume", "PivotGray", e.LIBS["PivotGray"]),
    "tautfinal": (18, 64, "tautfinal", "Tautology", TAUT),
    "nestedtaut": (18, 65, "nestedtaut", "Tautology", TAUT),
    "nestedjamesbhpt": (18, 66, "nestedjames", "BHPT", BHPT),
    "nestedjameserdosposa": (18, 67, "nestedjames", "ErdosPosa", e.LIBS["ErdosPosa"]),
    "nestedjamespivotgray": (18, 68, "nestedjames", "PivotGray", e.LIBS["PivotGray"]),
}


def inventory(private, guard):
    root, pins = prev.packet(private, INVENTORY, guard)
    (path,) = pins
    raw = (root / path).read_bytes()
    check(
        pin(raw)
        == pins[path]
        == "3889595b68ac0a9d65005c7daa42bf46d15e73b4e7779f63d7c2f3295596ed5e"
    )
    d = json.loads(raw)
    check(
        d["schema"] == "track-e/bhpt-build-inventory-1"
        and not d["uses"]
        and not d["training_authorization"]
    )
    origin = "jamesyc/proofs"
    idx = json.loads(t.read(private / "released_dependencies", e.SOURCES[origin][0] + ".json"))
    check(pin(encode(idx)) == deps.INDEX[origin])
    versions = {}
    for record in d["records"]:
        conf = record["configuration"]
        check(not record["uses"] and record["source_revision"] == e.SOURCES[origin][0])
        check(record["compiler"]["release"] == e.SOURCES[origin][3])
        check(
            pin(conf["lakefile"].encode())
            == conf["lakefile_sha256"]
            == "088e1ee98fc566df02688da1b4ab03fa9a066de7d7059afcc8298490afdc25d1"
        )
        files = record["compiled_files"]
        for module, info in record["modules"].items():
            name = module.replace(".", "/")
            check(info["source_path"] == "BHPT/" + name + ".lean")
            check(info["source_sha256"] == idx[info["source_path"]])
            check(info["olean_sha256"] == files[name + ".olean"])
        versions[pin(encode(files))] = len(record["modules"])
    check(versions == {e.LIBS["BHPT"]: 15, prev.COHORTS["bhptscalebhpt"][-1]: 105, BHPT: 186})
    return versions


def linked(private, guard, label, settings):
    return prev.linked(
        private,
        guard,
        label,
        settings,
        packet_spec=(INPUTS[settings[2]], GRANT_PACKET, PRODUCER),
        register=REGISTER,
        groups=COHORTS,
    )


def prepare(private, guard):
    inventory(private, guard)
    pairs = {}
    entries = []
    for label, settings in COHORTS.items():
        rows, pairs[label] = linked(private, guard, label, settings)
        entries.extend(row[:4] for row in rows)
    check(len(entries) == 1799 and len({q["example_id"] for q, *_ in entries}) == 1799)
    old = wave_export.verified(private)
    check(old.isdisjoint(q["example_id"] for q, *_ in entries))
    label = "bhptscalebhpt"
    rows, pairs[label] = prev.linked(private, guard, label, prev.COHORTS[label])
    retry = [row[:4] for row in rows if row[0]["example_id"] not in old]
    check(len(retry) == 29)
    entries.extend(retry)
    digest = t.put(private, "nested-grants-" + pin(encode(pairs)) + ".json", encode(pairs))
    modules, tasks = rr.closure(private, guard, inputs=entries)
    check(digest == "472ae0bc66c43062215f8aed6c529c47cff1494c003925d78be535ad00a47e6e")
    check((len(modules), len(tasks), sum(map(len, tasks.values()))) == (783, 298, 1812))
    print(digest, len(modules), len(tasks), sum(map(len, tasks.values())), flush=True)
    return digest, modules, tasks


def run(private, guard, lane):
    check(lane in ("a", "b"))
    digest, modules, tasks = prepare(private, guard)
    checker = pin(
        encode([pin(Path(rr.__file__).read_bytes()), pin(Path(__file__).read_bytes()), lane])
    )
    root = t.directory(private, "nested-" + pin(encode([checker, digest])))
    return rr.check_modules(
        private, guard, modules, tasks, root, digest, checker, configured=True
    )
