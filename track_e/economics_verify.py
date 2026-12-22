"""Cross-check exact original Apache economics sources, grants, parser ranges and local proofs."""

import json
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import cache_grants as cg, economics_build as eb, economics_assets as ea
from . import release_wave as w, released_replay as rr, transport as t, screen_subset
from . import evidence_join as ej, original_offer, source_lm
from .digest_offer import check, encode, pin, validate

COHORTS = {
    x[0]: x
    for x in [
        [
            "mathecon",
            15,
            58,
            "ed80aa7f6c7f3c40ba02707836f4241f45af3e8b031d205189af7bc7c0a59b42",
            "ed0c3fa854dd66901aedd6f7de60c68475bd9c7a09e9eec74529c2877c456c02",
            "36379825dfdfe04a43c479dafccf54ac91cb7e7c627c29a29a05b08a607427b8",
            "c43f6dfc22de63ca301f4b3ad9d76535e9b4341d",
        ],
        [
            "mateconvolume",
            17,
            60,
            "1e1cfbbf526167ea816247780a99c3ea695fa562cb61fd01e329cc900e6cf7c5",
            "8128ffa57fa65c3aa7634c7225d7f6e27300e00627570a85bd669e12b34129e1",
            "73752ee14d75ec07695e99b744b6d9a11efe10dd65cb417e5a8e528a33136d94",
            "dbbeedd8b284a6778196784063ee67f92a5ec035",
        ],
        [
            "nestedmathecon",
            18,
            69,
            "04059a78aaaf29e990e05c021ce99a207758102c76718124f41a24abe49895a7",
            "5d96590fc9f16a23097b76b423e8e3736b4d120e09ae29f9a753111697fe0f45",
            "d41ee76b4b047151f6862bb1e8614658c0f13b291f693a6a982aef75d535aecc",
            "5b50b43a12da8b97e889a0be61826ac0395fafa9",
        ],
        [
            "nested2mathecon",
            19,
            74,
            "2b8600a657332b5731d0379971c3b439b04e28f3bcba6791e05ab4a4347eda83",
            "d79c28289bdd84992c5f7056907408727508fcdee43b3df3c8c7902069e5d3d1",
            "41e3ac4834bbcbeaaeee6622f834df8a3510e2ad84505a542214dcfac65507ed",
            "ed9a78ed1de93c8e2d9a7d4e4546ac7e3b5c2e98",
        ],
    ]
}
LIB = "21f32b153f6709f8aed5c275cd3371de7856829ca55243594c430b09402d4d28"


def linked(private, guard, label, settings):
    digests = cg.verify(private, guard, settings)
    _, n, slot, register, packet, grant, producer = settings
    entry = json.loads(
        (
            Path(__file__).resolve().parents[1] / f"reports/track_e/screening{n}.json"
        ).read_bytes()
    )[label]
    folder, pins = w.packet(private, packet, guard)
    name = f"e-evidence-20261222-{label}-01"
    (c,) = ej.archive(folder / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1)
    batch = folder / c["batch"]
    selected = screen_subset.load(
        batch, private / "screening2" / f"additional{slot}.json", entry
    )
    records = {
        x["handle"]: x for x in validate(entry["offer"], t.read(batch, "screen.jsonl.gz"))
    }
    rows = []
    views = []
    root, hashes = w.packet(private, grant, guard)
    name = f"e-original-{label}-20261222-01"
    parser = json.loads(t.read(root, name + ".parser.json"))
    graph = json.loads(t.read(root, name + ".rights.json"))
    sources = original_offer._grants(
        graph,
        json.loads(t.read(root / name, "manifest.json")),
        c,
        digests["manifests"]["proof_supervision"],
        "proof_supervision",
        "Apache-2.0",
    )
    for q in c["strict"]:
        guard()
        handle = q["evidence"]["handle"]
        x, r, f = ej.match(q, records.pop(handle), c)
        check(
            r["origin"] == ea.SOURCE and r["revision"] == ea.REV and r["license"] == ea.LICENSE
        )
        check(pin(encode(r["dependency_notices"])) == ea.DEPS)
        if handle not in selected:
            continue
        check(selected.pop(handle) == ej.digest(q["evidence"]))
        check(
            f == sources[q["source_id"]]["review"]
            and f["upstream_path"] == x["path"]
            and f["attribution"]
        )
        raw = t.read(private / "econ_sources", f["sha256"])
        marker = parser["modules"][x["path"]]
        check(pin(raw[: marker["prefix_end"]]) == marker["prefix_sha256"])
        ej.reconstruct(q, x, r, f, raw, [])
        views.append(original_offer.render(q, raw, x, r))
        rows.append((q, x, r, f, c, entry))
    check(not records and not selected and len(rows) == entry["retained"])
    bindings = {}
    for kind, use in [("original", "proof_supervision"), ("source", "source_lm")]:
        name = f"e-{kind}-{label}-20261222-01"
        payload = views if kind == "original" else [source_lm.project(row) for row in views]
        parts = {k: hashes[f"{name}.{k}.json"] for k in ("rights", "parser", "rows")}
        source_lm.commitments(
            root / (name + ".rows.json"), parts["rows"], payload, len(c["strict"])
        )
        bindings[use] = dict(manifest=digests["manifests"][use], **parts)
    return rows, dict(
        positive=len(rows),
        producer=producer,
        packet=grant,
        grants=bindings,
        subset=entry["subset"],
        uses=[],
        admitted=0,
    )


HARNESS = Path(__file__).with_name("Replay436.lean")
HARNESS_DIGEST = "e8c16a945ead2fc83ce2fd17e6dad52743826359375cf320866935bf578b89fd"


def run(private, guard, lane):
    check(pin(HARNESS.read_bytes()) == HARNESS_DIGEST)
    root, built = eb.build(private, guard, lane)
    check(pin(encode(built)) == LIB and all(r["matches"] for r in built.values()))
    tasks = defaultdict(list)
    pairs = {}
    ids = set()
    for label, spec in COHORTS.items():
        rows, pairs[label] = linked(private, guard, label, spec)
        for q, x, r, f, *_ in rows:
            check(q["example_id"] not in ids and built[x["path"]]["source"] == f["sha256"])
            ids.add(q["example_id"])
            raw = t.read(private / "econ_sources", f["sha256"])
            if ej.reconstruct(q, x, r, f, raw, []) == "lexical_pass":
                tasks[x["path"]].append((q, x))
    check(len(ids) == 281)
    grants = pin(encode(pairs))
    checker = pin(
        encode(
            [
                pin(Path(__file__).read_bytes()),
                pin(Path(eb.__file__).read_bytes()),
                HARNESS_DIGEST,
                lane,
            ]
        )
    )
    receipts = t.directory(private, "checks-" + pin(encode([LIB, grants, checker])))
    print("tasks", len(tasks), sum(map(len, tasks.values())), flush=True)

    def one(path):
        guard()
        source = built[path]["source"]
        raw = t.read(private / "econ_sources", source)
        check(pin(raw) == source)
        wanted = rr.targets(raw, tasks[path])
        if not wanted:
            return dict(status="header", ok=[])
        req = "\n".join(f"{n} {v[1]}" for n, v in sorted(wanted.items()))
        request = req.encode() + b"\0" + raw[: max(wanted)]
        marker = pin(encode([path, pin(request)])) + ".json"
        if (receipts / marker).exists():
            return json.loads(t.read(receipts, marker))
        # The harness imports Lean before processing the project header. The
        # Mathlib-only line length option is unavailable at that earlier stage.
        args = eb.command(private, root / "library")
        args[args.index(str(rr.HARNESS_FILE))] = str(HARNESS)
        args[args.index("-Dlinter.style.longLine=true")] = "-Dweak.linter.style.longLine=true"
        result = rr.call(args + ["--run", "/Replay.lean"], request)
        if result is None:
            return dict(status="timeout", ok=[])
        if result.returncode or result.stderr or not result.stdout.endswith(b"COMPLETE\n"):
            t.put(
                receipts,
                "failed-" + marker,
                encode(
                    dict(
                        stdout=result.stdout.decode(errors="replace"),
                        stderr=result.stderr.decode(errors="replace"),
                    )
                ),
            )
            return dict(status="compiler", ok=[])
        ok = rr.compare(result.stdout, wanted)
        rec = dict(
            status="ok" if len(ok) == len(tasks[path]) else "partial",
            ok=ok,
            source=source,
            request=pin(request),
            output=pin(result.stdout),
            library=LIB,
        )
        guard()
        t.put(receipts, marker, encode(rec))
        return rec

    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(one, sorted(tasks)))
    ok = sorted(x for r in results for x in r["ok"])
    check(len(ok) == len(set(ok)) and set(ok) <= ids)
    receipt = dict(
        verified=len(ok),
        counts=dict(Counter(r["status"] for r in results)),
        library=LIB,
        grants=grants,
        checker=checker,
        receipts=pin(encode(results)),
        examples=ok,
        uses=[],
        admitted=0,
    )
    guard()
    name = pin(encode(receipt))
    t.put(receipts, name + ".json", encode(receipt))
    print(name, {k: v for k, v in receipt.items() if k != "examples"}, flush=True)
