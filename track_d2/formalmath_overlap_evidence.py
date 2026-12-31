"""Independent private ExactOverlaps audit against frozen history. No grants."""

from collections import Counter
from hashlib import sha1
import json, lzma, re, sys
from pathlib import Path
from .formalmath_evidence import loads, checked_text, imports, REGISTER
from . import formalmath_overlap_replay as ov
from .formalmath_overlap import (
    guard,
    PRIVATE,
    t,
    sha,
    require,
    review,
    pin,
    reserve,
    SNAPSHOT,
)
from .custody_return import immutable

TRANSPORT = "37c2bc787fb83b30b72deeae703174c9b618b4e83551a5c303f86207616549d7"
REPLAY = "b33e49f5dbeba99e7c94d09b09751ea3265cfe9a7c7ec62c2b37b10cd8221875"
SOURCE = "track-e/formalmath-exactoverlaps-preflight-1"
DEPS = "track-e/formalmath-exactoverlaps-dependency-packet-1"
LABELS = [
    p + "axeloverlaps" + s
    for s in ("expansion", "volume", "wide")
    for p in ("", "source_")
]


def packets():
    archive = PRIVATE / "direct22"
    root = archive / "inbox" / TRANSPORT

    def cached(name, limit):
        return t.read(
            root if name == "transport.json" else root / "objects", name, limit
        )

    record = t.receive(archive, TRANSPORT, cached, guard)
    require(record["files"] == 4 and record["bytes"] == 1133001)
    require(t.encode(record) == t.read(archive / "receipts", TRANSPORT + ".json"))
    objects = {}
    for h, info in loads(cached("transport.json", 1 << 20))["files"].items():
        raw = cached(h, info["bytes"])
        require(pin(raw) == h)
        objects[info["path"]] = raw
    manifests = [k for k in objects if k.endswith("/manifest.json")]
    require(len(manifests) == 2)
    bound = {}
    for path in manifests:
        raw = objects.pop(path)
        m = loads(raw)
        require(
            m["schema"] == "track-e/evidence-1"
            and m["training_authorization"] is False
            and m["uses"] == []
        )
        require(m["cohorts"] == LABELS and path == m["batch_id"] + "/manifest.json")
        (entry,) = m["files"]
        compressed = objects.pop(m["batch_id"] + "/" + t.component(entry["path"]))
        require(
            pin(compressed) == entry["sha256"] and len(compressed) == entry["bytes"]
        )
        dec = lzma.LZMADecompressor(memlimit=128 << 20)
        plain = dec.decompress(compressed, max_length=40 << 20)
        require(
            dec.eof
            and not dec.unused_data
            and len(plain) == entry["uncompressed_bytes"]
            and pin(plain) == entry["uncompressed_sha256"]
        )
        doc = loads(plain)
        require(
            doc["training_authorization"] is doc["release_approved"] is False
            and doc["uses"] == []
        )
        bound[doc["schema"]] = (pin(raw), pin(compressed), doc)
    require(not objects and set(bound) == {SOURCE, DEPS})
    mh, ph, source = bound[SOURCE]
    deps = bound[DEPS][2]
    require(deps["source_manifest"] == mh and deps["source_packet"] == ph)
    require(
        REGISTER == deps["source_preflight"]
        and ph == deps["historical_inventory_reconciliation"]["source_preflight"]
    )
    return source, deps


def inventories(deps):
    e = review.g.e
    previous = {}
    counts = []
    for scope, num in zip(
        ("expansion", "volume", "wide"), (174, 345, 381), strict=True
    ):
        guard()
        doc = e.inventory(PRIVATE, guard, scope)
        r, paths, _, _ = e.inspect(doc, scope, review.PROJECT)
        packet = e.spec(scope)[0]
        stages = "deliveries79.json" if scope == "wide" else "deliveries78.json"
        ((name, h),) = loads((e.REPORTS / stages).read_bytes())["deliveries"][packet][
            "manifests"
        ].items()
        base, _ = e.b.release_wave.packet(PRIVATE, packet, guard)
        raw = t.read(base / name, "manifest.json")
        require(pin(raw) == h)
        key = loads(raw)["files"][0]["sha256"]
        (label,) = [
            k for k, v in deps["historical_inventory_sha256"].items() if v == key
        ]
        info = deps["historical_inventory_reconciliation"][label]
        current = {k: h for k, h in r["library_files"].items() if k.endswith(".olean")}
        require(previous.items() <= current.items() and len(paths) == num + 1)
        require(
            len(current)
            == num + 8238
            == info["compiled_objects"]
            == info["matches_final"]
        )
        require(
            info["inventory_sha256"] == key
            and info["native_objects"] == num
            and info["different"] == info["missing"] == 0
        )
        previous = current
        counts.append(len(current))
    return counts, previous, doc["cache"]["dependencies"]


def sources(src, edges, pkg, compiled):
    tree = t.read(PRIVATE, "tree79-" + review.PROJECT + ".json")
    require(pin(tree) == review.TREE)
    blobs = {v["path"]: v["sha"] for v in loads(tree)["tree"] if v["type"] == "blob"}
    _, built, local, _ = ov.replay.library(PRIVATE, guard, review.PROJECT, review.BUILD)
    root = src["root_grant"]
    lic = t.read(pkg, "LICENSE")
    require(
        lic == root["text"].encode()
        and pin(lic) == root["sha256"] == review.g.e.c.MIT
        and root["license"] == "MIT"
    )
    require(root["git_blob"] == blobs["LICENSE"] == git_blob(lic))
    native = {m for m, v in edges.items() if v["package"] == "project"}
    require(len(native) == len(local) == 381)
    files = {}
    for m in native:
        guard()
        v = edges[m]
        p = m.replace(".", "/") + ".lean"
        path = "formal/" + p
        base, h = local[p]
        raw = t.read(base, h, 4 << 20)
        r = v["source"]
        require(
            not v["uses"]
            and not r["uses"]
            and not r["rights_signal"]
            and r["package"] == "project"
        )
        require(r["relative"] == path and r["source_sha256"] == h == pin(raw))
        require(
            r["blob"] == blobs[path] == git_blob(raw)
            and r["revision"] == ov.join.SOURCE
        )
        require(
            r["root_grant"] == root["sha256"] and r["status"] == "source_blob_verified"
        )
        require(
            v["compiled_sha256"]
            == compiled[review.g.e.b.src.prior.PREFIX + p[:-5] + ".olean"]
        )
        if p in built:
            require(v["compiled_sha256"] == built[p]["files"][Path(p).stem + ".olean"])
        files[path] = raw
    candidates = src["candidate_records"]
    require(len(candidates) == 1140 and len(src["source_files"]) == 338)
    require(
        {v["source_path"] for v in candidates.values()} == src["source_files"].keys()
    )
    by_source = {}
    for k, item in candidates.items():
        path = item["source_path"]
        f = src["source_files"][path]
        raw = files[path]
        require(
            not f["uses"]
            and not item["uses"]
            and item["key"] == k
            and f["license"] == "MIT"
        )
        require(
            item["source_sha256"] == f["source_sha256"] == pin(raw)
            and item["source_git_blob"] == f["git_blob"] == blobs[path]
        )
        a, b = item["offsets"]
        require(0 <= a < b <= len(raw) and pin(raw[a:b]) == item["declaration_sha256"])
        by_source.setdefault((path, item["declaration_sha256"]), []).append(item)
    meta = loads(t.read(pkg, "provenance.json"))
    require(set(src["cohorts"]) == set(LABELS[::2]))
    seen = set()
    for label, cohort in src["cohorts"].items():
        require(not cohort["uses"] and cohort["consumer_frozen_membership_required"])
        for role, name in (("proof", label), ("source", "source_" + label)):
            manifest = t.read(pkg, name + "-manifest.json")
            require(pin(manifest) == ov.join.s.OFFERS[name]["pin"])
            require(
                loads(manifest)["offer"]
                in {v["manifest_sha256"] for v in cohort["role_manifests"][role]}
            )
        for _, uid, x, y in map(
            loads, t.read(pkg, label + "-direct.jsonl").splitlines()
        ):
            entry = meta[uid]
            path = entry["path"]
            (item,) = by_source[path, uid]
            a, split, b = entry["offsets"]
            require(
                uid not in seen
                and entry["cohort"] == label
                and entry["source"] == item["source_sha256"]
            )
            require(
                [a, b] == item["offsets"]
                and files[path][a:split] == x.encode()
                and files[path][split:b] == y.encode()
            )
            require(
                x.endswith(":=")
                and pin(x[:-2].encode()) == item["statement_sha256"]
                and pin(y.encode()) == item["proof_sha256"]
            )
            require(path.removeprefix("formal/") in built)
            seen.add(uid)
    require(len(seen) == 195 and seen == meta.keys())
    return native, len(built), len({u for p, u in by_source})


def git_blob(raw):
    return sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def verify():
    guard()
    src, deps = packets()
    require(
        src["revision"] == ov.join.SOURCE
        and src["frozen_register"] == REGISTER
        and src["frozen_snapshot"] == SNAPSHOT
    )
    require(src["redistribution"] == "pending_affirmative_independent_review")
    raw = (ov.OUT / "fm_overlap_replay1.json").read_bytes()
    require(pin(raw) == REPLAY)
    doc = loads(raw)
    pkg = PRIVATE / ("fm-overlap-" + doc["package"])
    require(ov.recount(pkg, doc["package"]) == doc["counts"])
    sizes, compiled, history = inventories(deps)
    edges = deps["module_source_and_compiled_edges"]
    native, built, distinct = sources(src, edges, pkg, compiled)
    require(len(edges) == 5316 and native == set(deps["native_roots"]))
    pending = set(native)
    visited = set()
    while pending:
        key = pending.pop()
        visited.add(key)
        pending.update(imports(edges[key]["imports"]) - visited)
    require(visited == edges.keys())
    tool = {k: checked_text(v) for k, v in deps["toolchain_notices"].items()}
    grants = deps["dependency_grants"]
    require(grants.keys() == history.keys() and len(grants) == 9 and len(tool) == 2)
    meta = {}
    for k, g in grants.items():
        require(
            not g["uses"]
            and g["license"] == history[k]["license"] in ("MIT", "Apache-2.0")
        )
        require(g["revision"] == history[k]["package"]["revision"])
        meta[k] = {n: checked_text(v) for n, v in g["root_and_nested_metadata"].items()}
        require(
            g["root_grant"] == history[k]["notice_sha256"]
            and g["root_grant"] in meta[k].values()
        )
    base, libs = ov.replay.build.trees(PRIVATE, guard)
    matched = Counter()
    for i, mod in enumerate(sorted(visited - native)):
        if i % 64 == 0:
            guard()
        require(re.fullmatch(r"[\w']+(?:\.[\w']+)*", mod))
        v = edges[mod]
        k = v["package"]
        r = v["source"]
        require(
            not v["uses"]
            and not r["uses"]
            and not r["rights_signal"]
            and r["package"] == k
        )
        if k == "Lean-toolchain":
            require(
                r["root_notices"] == tool and r["status"] == "source_hash_bound_release"
            )
            folder = base / "lib/lean"
        else:
            g = grants[k]
            require(
                r["root_grant"] == g["root_grant"]
                and r["revision"] == g["revision"]
                and r["status"] == "source_blob_verified"
            )
            require(
                all(meta[k][n] == h for n, h in r["applicable_notice_hashes"].items())
            )
            (folder,) = (
                [libs[0]]
                if k == "mathlib"
                else [p for p in libs[1:] if p.parents[3].name == k]
            )
        path = folder / (mod.replace(".", "/") + ".olean")
        require(path.resolve() == path and sha(path) == v["compiled_sha256"])
        matched[k] += 1
    guard()
    require(sum(matched.values()) == 4935 and matched["Lean-toolchain"] == 2048)
    return dict(
        transport=TRANSPORT,
        replay=REPLAY,
        implementation=sha(Path(__file__)),
        historical_objects=sizes,
        native=len(native),
        local_native=built,
        external=sum(matched.values()),
        toolchain=matched["Lean-toolchain"],
        grant_count=len(grants),
        candidate_records=1140,
        distinct_slices=distinct,
        joined=len(loads(t.read(pkg, "provenance.json"))),
        admitted=0,
        redistribution_cleared=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = ov.OUT / ("fm_overlap_evidence" + label + ".json")
    require(not target.exists())
    with reserve("eo_overlapevidence", 155, 2):
        result = verify()
        immutable(
            target, (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
        )
