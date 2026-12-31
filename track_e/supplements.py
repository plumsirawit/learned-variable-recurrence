"""Closed-scope role preflights and integrity joins. No publication or admission."""

from collections import Counter
import json
import lzma
from pathlib import Path
from . import infogeometry37 as ig, recovery87, cache_grants as cg
from .digest_offer import pin, encode, check
from .evidence_join import digest
from .transport import read

ROOT = Path(__file__).resolve().parents[1] / "reports/track_e"
PRODUCER = "fe3d1450ca88fc9380de64d97f0bd121688f90e3"
GRANTS = [
    "4f712f261c60b29af90233216cbbcf1bd1c31262f35cb0d57103f9e3e42159d4",
    "13e6298b10565dc351b3ae7c4003ee59ebe3ed07b0c922be1334273cb9ddd1f7",
    "e9b167ab4bc89accba9b7a3bd66463701d6fb5604e4be654de92a8e558219b5e",
    "d94b86522f6dd4968fdb2461a3d7c3b19f68195d62ff3703b7e4f550b7351d4b",
]
PACKETS = [
    "9ec9c5580ede5c3b1a8d96b840954c37b01db2eeb6c4f09378a789e1a4e62383",
    "97e696026268abe37af9e4528827b7095b2083123b46789e15e5dd517f8329eb",
    "dc437ad123d7fa5fe89d4b22b613d7d3ca76c6f60dcc6e0584ab11ae75cd0de8",
    "3b93f90991f31bde3b76c1a593667bb77cd5cba0fc3fad3c06e0e1f6e5f21a9c",
]
LEGACY = "65cf3a4486a478265507d3b67e1c8f605ae3bbb471121e32c2690986db8f50de"
JOIN = "e15ae5b928b854eef1600ad35d8bf153207f29b2a0d77f3a7238cc87475aea52"


def supplement(private, guard, packet, name, part):
    folder, pins = cg.w.packet(private, packet, guard)
    folder = folder / ("e-evidence-20261222-" + name + "-01")
    m = json.loads(read(folder, "manifest.json"))
    check(
        m["batch_id"] == folder.name
        and m["schema"] == "track-e/" + name + "-manifest-1"
    )
    check(not m["uses"] and not m["training_authorization"] and len(pins) == 2)
    (f,) = m["files"]
    raw = read(folder, part)
    check(f["path"] == part and f["bytes"] == len(raw) and pin(raw) == f["sha256"])
    if part.endswith(".xz"):
        stream = lzma.LZMADecompressor(memlimit=256 << 20)
        raw = stream.decompress(raw, max_length=1480478)
        check(
            stream.eof
            and not stream.unused_data
            and len(raw) == f["uncompressed_bytes"] == 1480477
        )
        check(pin(raw) == f["uncompressed_sha256"])
    doc = json.loads(raw)
    check(not doc["uses"] and not doc["training_authorization"])
    return doc


def legacy(private, guard, env):
    doc = supplement(
        private, guard, LEGACY, "infogeometry-legacy-source-review", "supplement.json"
    )
    check(
        doc["previous_environment_manifest"]
        == next(iter(ig.DELIVERY["manifests"].values()))["digest"]
    )
    check((doc["origin"], doc["revision"]) == (env["origin"], env["source_revision"]))
    check(
        doc["original_grant"] == env["source_license"]
        and doc["original_root_notice"] == env["source_notices"]["sha256"]
    )
    check(doc["citation"] == env["source_notices"]["citation_sha256"])
    check(doc["expanded_build_plan"] == env["build_plan_sha256"])
    (pilot,) = ig.breadth.read_inventory(
        private, guard, ig.paired90.INFO, "native-infogeometry-434-inventory", 38636807
    )["records"]
    check(pilot["build_plan_sha256"] == doc["legacy_build_plan"])
    original = {digest(r): r for r in pilot["source_records"].values()}
    old = {k: v for k, v in env["source_records"].items() if "rights" in v}
    check(len(old) == len(doc["records"]) == 28)
    explicit = 0
    for r in doc["records"]:
        k = r["module"]
        source = old.pop(k)
        before = env["native_dependency_rights"][k]
        prior = original.pop(r["original_legacy_record"])
        check(prior["sha256"] == source["sha256"] and prior["blob"] == source["blob"])
        check(r["prior_native_rights"] == digest(before))
        check(r["compiled_sha256"] == before["compiled_sha256"] and not r["uses"])
        rec = r["source_inventory_record"]
        f = r["source_file_review"]
        check(
            r["source_specific_disposition"] == "source_candidate"
            and f["review"] == "candidate"
        )
        check(f["license"] == "Apache-2.0" and f["attribution"] and not f["uses"])
        check(
            f["sha256"] == rec["sha256"] == source["sha256"]
            and rec["blob"] == source["blob"]
        )
        check(f["upstream_path"] == source["upstream_path"])
        check(
            not any(
                rec[k]
                for k in (
                    "restriction",
                    "provenance",
                    "unsafe",
                    "protected_signal",
                    "uses",
                )
            )
        )
        explicit += bool(f["notice"])
    return dict(records=28, with_notice=explicit, packet=LEGACY)


def info(private, guard):
    audit = ig.verify(private, guard)
    doc = ig.breadth.read_inventory(
        private, guard, ig.DELIVERY, "native-infogeometry-434-inventory", 99057405
    )
    envs = {r["batch"]: r for r in doc["records"]}
    legacy_check = legacy(private, guard, doc["records"][0])
    raw = (ROOT / "screening37.json").read_bytes()
    check(
        pin(raw) == "6c406d26b279ca0e75ea866b02717176e9c76f1ba8e6a8755a5981d083c8ca2d"
    )
    entries = json.loads(raw)
    result = {}
    total = 0
    for i, grant in enumerate(GRANTS):
        label = "infogeometryexpansion" + str(i)
        entry = entries.pop(label)
        src, pins = cg.w.packet(private, PACKETS[i], guard)
        token = "e-evidence-20261222-" + label + "-01"
        (c,) = cg.w.e.ej.archive(
            src / token, pins[token + "/manifest.json"], "crosswalk.json.xz", 1
        )
        offer = entry["offer"]
        check(
            c["batch"] == offer["batch_id"]
            and c["projection"] == offer["projection_sha256"]
            and c["staging"] == offer["staging_sha256"]
        )
        selected = cg.screen_subset.load(
            src / c["batch"], private / "screening2" / f"additional{111+i}.json", entry
        )
        total += len(selected)
        for q in c["strict"]:
            u = q["evidence"]["handle"]
            if u in selected:
                check(selected.pop(u) == digest(q["evidence"]))
        check(not selected)
        record = envs.pop(c["batch"])
        env = [record["compiler"], record["environment"]]
        for review in c["source_reviews"].values():
            check(
                review["environment"] == env
                and review["teacher"] is None
                and not review["uses"]
            )
            check(offer["source_revisions"] == {review["origin"]: review["revision"]})
            for path, f in review["files"].items():
                check(
                    record["source_scope"][path]
                    == {k: f[k] for k in ("sha256", "upstream_path")}
                )
        root, hashes = cg.w.packet(private, grant, guard)
        roles = {}
        for kind, use, key, render in [
            (
                "original",
                "proof_supervision",
                "proof",
                "original-declaration-byte-spans-v1",
            ),
            ("source", "source_lm", "source", cg.source_lm.RENDER),
        ]:
            name = f"e-{kind}-{label}-20261222-01"
            h = hashes[name + "/manifest.json"]
            m = cg.wire.released_manifest(
                read(root / name, "manifest.json"),
                dict(kind="pilot", batch_id=name, sha256=h, producer_commit=PRODUCER),
                env,
            )
            check(m["supersedes"] is None and m["render_policy_id"] == render)
            check(
                m["split_policy_id"] == "zahedi-screen-2-subset-v1"
                and m["exclusion_digest"] == entry["subset"]
            )
            check(
                m["counts"][key]
                == len(c["strict"])
                == offer["roles"]["proof_supervision"]
            )
            check(
                m["source_revisions"]
                == {q["source_id"]: record["source_revision"] for q in c["strict"]}
            )
            graph, parser = [
                json.loads(read(root, name + "." + k + ".json"))
                for k in ("rights", "parser")
            ]
            check(
                graph["artifact_sha256"] == parser["manifest"] == h
                and not parser["uses"]
            )
            check(
                parser["screening"] == c["batch"]
                and parser["profile"] == "strict-prefix-outer-declValSimple-v1"
            )
            sources = cg.original_offer._grants(graph, m, c, h, use, "Apache-2.0")
            check(set(sources) == set(m["source_revisions"]))
            if kind == "original":
                proof, first = parser, sources
            else:
                check(sources == first and parser == dict(proof, manifest=h))
            leaves = cg.source_lm.pinned(
                root / (name + ".rows.json"), hashes[name + ".rows.json"]
            )
            check(len(leaves) == len(c["strict"]) and all(len(v) == 4 for v in leaves))
            check([v[0] for v in leaves] == sorted({v[0] for v in leaves}))
            roles[use] = h
        result[label] = roles
    check(not envs and not entries and total == 4826)
    guard()
    return dict(
        legacy=legacy_check,
        inventory=audit,
        positive=total,
        manifests=result,
        producer=PRODUCER,
        receipts=GRANTS,
        admitted=0,
        uses=[],
        training_authorization=False,
    )


def classfield(private, guard):
    doc = supplement(
        private, guard, JOIN, "classfield-native-rights-join", "join.json.xz"
    )
    check(doc["schema"] == "track-e/classfield-native-rights-join-1")
    check(len(doc["records"]) == 1515 and len(doc["scopes"]) == 2)
    cfg = recovery87.delivery(3, True)
    cfg2 = dict(
        packet="d51e2627be6d83b87277f7f71db63776faaf899a71f0bb3cc57024efa33fab19",
        manifests={
            "e-evidence-20261222-classfieldmemoryrecovery-environment-01": dict(
                digest="756f41ae0aa3949ee38ea4a8f1b98652137c1bd48350026a29d4017f482f5946"
            )
        },
    )
    scopes = {}
    for desc, offer, size in zip(
        doc["scopes"], [cfg, cfg2], [30089656, 35959182], strict=True
    ):
        (env,) = ig.breadth.read_inventory(
            private, guard, offer, "pruned-native-436-inventory", size
        )["records"]
        check(
            (env["origin"], env["source_revision"]) == (doc["origin"], doc["revision"])
        )
        check(env["source_notices"]["sha256"] == doc["root_notice"])
        check(desc["manifest"] == next(iter(offer["manifests"].values()))["digest"])
        check(
            desc["batch"] == env["batch"]
            and desc["source_review"] == env["source_review_sha256"]
        )
        check(desc["required_records"] == digest(env["required_source_records"]))
        scopes[env["batch"]] = dict(env["required_source_records"])
    seen = set()
    counter = Counter()
    for row in doc["records"]:
        path = row["path"]
        check(path not in seen and not row["uses"] and row["required_in"])
        seen.add(path)
        sources = [
            v
            for v in [row["source_inventory_record"], row["source_supplement_record"]]
            if v is not None
        ]
        (source,) = sources
        check(
            source["path"] == path
            and source["sha256"] == row["source_sha256"]
            and not source["uses"]
        )
        counter[
            (
                "original_inventory"
                if row["source_inventory_record"]
                else "supplement_only"
            )
        ] += 1
        counter["existing_hold_records"] += bool(row["existing_holds"])
        counter["existing_review_records"] += bool(row["existing_reviews"])
        for link in row["required_in"]:
            record = scopes[link["batch"]].pop(path)
            check(
                digest(record) == link["required_record"]
                and record["source_sha256"] == source["sha256"]
            )
    counter["records"] = len(seen)
    check(not any(scopes.values()) and counter == doc["summary"])
    return dict(
        packet=JOIN, summary=counter, admitted=0, training_authorization=False, uses=[]
    )
