"""Independent readback of private MathResearch evidence. No model or release rights."""

from collections import Counter
import json, lzma, re, sys
from pathlib import Path
from track_e import research82, replay84, math_research
from . import formalmath_research_join as join
from .formalmath_combined import (
    guard,
    PRIVATE,
    require,
    OUT,
    reserve,
    immutable,
    sha,
    t,
    loads,
    pin,
    store,
    oe,
)
from .formalmath_evidence import checked_text, imports
from .formalmath_overlap_evidence import git_blob, ov

MEMBERS = "e095c2da5461c74bbed8191637819d00486ff984addbbf0a883b83245bea9792"


def inputs():
    guard()
    store.guard()
    src = join.packets()
    objects, cache = join.stored(join.TRANSPORT)
    # The paired reader above has already authenticated the exact two envelopes.
    for h, v in objects.items():
        if v["path"].endswith("/manifest.json"):
            continue
        raw = cache(h, v["bytes"])
        require(pin(raw) == h)
        d = lzma.LZMADecompressor(memlimit=128 << 20)
        packet = loads(d.decompress(raw, max_length=24 << 20))
        require(d.eof and not d.unused_data)
        if "module_source_and_compiled_edges" in packet:
            deps = packet
    raw = (OUT / "fm_research_members3.json").read_bytes()
    require(pin(raw) == MEMBERS)
    key = loads(raw)["commitment"]
    raw = t.read(PRIVATE, "fm-research-ancestry-" + key + ".json")
    require(pin(raw) == key)
    return src, deps, loads(raw)


def inventories(deps):
    e = research82.e
    previous = {}
    counts = []
    for scope, num in (
        ("expansion", 344),
        ("volume", 1010),
        ("wide", 2310),
        ("breadth", 3994),
    ):
        guard()
        if scope == "breadth":
            r, paths, *_ = research82.inventory(PRIVATE, guard)
            packet = research82.PACKET
            stages = "deliveries82.json"
        else:
            doc = e.inventory(PRIVATE, guard, scope)
            r, paths, _, _ = e.inspect(doc, scope, research82.PROJECT)
            history = doc["cache"]["dependencies"]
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
        print("inventory", len(current), flush=True)
    return counts, previous, history


def native_sources(src, edges, compiled, ancestry):
    tree = t.read(PRIVATE, "tree79-" + math_research.PROJECT + ".json")
    require(pin(tree) == math_research.TREE)
    blobs = {
        x["path"]: x["sha"]
        for x in loads(tree)["tree"]
        if x["type"] == "blob" and x["mode"] == "100644"
    }
    _, prior, _, _ = ov.replay.library(
        PRIVATE, guard, math_research.PROJECT, math_research.BUILD
    )
    _, later, local, _ = replay84.library(PRIVATE, guard)
    built = prior | later
    require(
        all(prior[k]["files"] == later[k]["files"] for k in prior.keys() & later.keys())
    )
    root = src["root_grant"]
    lic = t.read(next(iter(local.values()))[0], root["sha256"])
    require(
        lic == root["text"].encode()
        and pin(lic) == root["sha256"] == research82.e.c.MIT
    )
    require(root["git_blob"] == blobs["LICENSE"] == git_blob(lic))
    native = {m for m, v in edges.items() if v["package"] == "project"}
    require(len(native) == len(local) == 3994)
    per_file = {}
    for k, item in src["candidate_records"].items():
        per_file.setdefault(item["source_path"], []).append(item)
    require(per_file.keys() == src["source_files"].keys() and len(per_file) == 3605)
    for i, m in enumerate(sorted(native)):
        if i % 64 == 0:
            guard()
        p = m.replace(".", "/") + ".lean"
        path = "formal/" + p
        base, h = local[p]
        data = t.read(base, h, 4 << 20)
        edge = edges[m]
        rec = edge["source"]
        require(
            not edge["uses"]
            and not rec["uses"]
            and not rec["rights_signal"]
            and rec["package"] == "project"
        )
        require(rec["relative"] == path and rec["source_sha256"] == h == pin(data))
        require(
            rec["blob"] == blobs[path] == git_blob(data)
            and rec["revision"] == src["revision"]
        )
        require(
            rec["root_grant"] == root["sha256"]
            and rec["status"] == "source_blob_verified"
        )
        require(
            edge["compiled_sha256"]
            == compiled[research82.e.b.src.prior.PREFIX + p[:-5] + ".olean"]
        )
        if p in built:
            require(
                edge["compiled_sha256"] == built[p]["files"][Path(p).stem + ".olean"]
                and built[p]["source"] == h
            )
        for item in per_file.pop(path, []):
            a, b = item["offsets"]
            require(
                0 <= a < b <= len(data) and pin(data[a:b]) == item["declaration_sha256"]
            )
            require(
                item["source_sha256"] == h
                and item["source_git_blob"] == blobs[path]
                and not item["uses"]
            )
    require(not per_file and len(ancestry) == 1071)
    paths = set()
    for uid, (_, _, path, offsets, k) in ancestry.items():
        item = src["candidate_records"][k]
        require(
            item["source_path"] == path
            and item["offsets"] == offsets
            and item["declaration_sha256"] == uid
        )
        require(path.removeprefix("formal/") in built)
        paths.add(path)
    print("native", len(built), len(paths), flush=True)
    return native, len(built), len(paths)


def verify():
    src, deps, ancestry = inputs()
    sizes, compiled, history = inventories(deps)
    edges = deps["module_source_and_compiled_edges"]
    native, built, parents = native_sources(src, edges, compiled, ancestry)
    require(len(edges) == 14275 and native == set(deps["native_roots"]))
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
        if i % 1024 == 0:
            print("external", i, flush=True)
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
    require(sum(matched.values()) == 10281 and matched["Lean-toolchain"] == 2049)
    store.guard()
    return dict(
        implementation=sha(Path(__file__)),
        members=MEMBERS,
        transport=join.TRANSPORT,
        historical_objects=sizes,
        native=len(native),
        local_native=built,
        proof_modules=parents,
        external=sum(matched.values()),
        toolchain=matched["Lean-toolchain"],
        grant_count=len(grants),
        metadata=sum(map(len, meta.values())),
        candidate_records=len(src["candidate_records"]),
        joined=len(ancestry),
        admitted=0,
        redistribution_cleared=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    target = OUT / ("fm_research_evidence" + label + ".json")
    require(not target.exists())
    with reserve("eo_mrevidence", 305, 2):
        result = verify()
        immutable(
            target, (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
        )
