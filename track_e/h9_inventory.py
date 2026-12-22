"""Verify the source-wide geometry planning join. No authorization or compilation."""

from functools import lru_cache
import json
import lzma
from . import recovery87 as rec, rights88, release_wave
from .digest_offer import check, pin
from .evidence_join import digest
from .transport import read

PACKET = "5ef39d21ecfbb5c6e235aa6a51b5a57cebe9c09685834ea9da0a9bcd44a838c7"


def measure(graph, roots):
    @lru_cache(None)
    def visit(key):
        result = set()
        depth = 1
        for dep in graph[key]:
            ancestors, length = visit(dep)
            result.add(dep)
            result.update(ancestors)
            depth = max(depth, length + 1)
        return result, depth

    closure = set(roots)
    for key in roots:
        closure.update(visit(key)[0])
    return closure, {k: (len(visit(k)[0]), visit(k)[1]) for k in graph}


def verify(private, guard):
    folder, pins = release_wave.packet(private, PACKET, guard)
    check(len(pins) == 2)
    (name,) = [k.split("/")[0] for k in pins if k.endswith("/manifest.json")]
    m = json.loads(read(folder / name, "manifest.json"))
    check(
        m["batch_id"] == name
        and m["schema"] == "track-e/geometry-native-coverage-manifest-1"
    )
    (f,) = m["files"]
    check(f["path"] == "coverage.json.xz")
    raw = read(folder / name, f["path"])
    check(len(raw) == f["bytes"] and pin(raw) == f["sha256"])
    stream = lzma.LZMADecompressor(memlimit=256 << 20)
    data = stream.decompress(raw, max_length=3015904)
    check(
        stream.eof
        and not stream.unused_data
        and len(data) == f["uncompressed_bytes"] == 3015903
    )
    check(pin(data) == f["uncompressed_sha256"])
    doc = json.loads(data)
    check(doc["schema"] == "track-e/geometry-native-coverage-join-1")
    check(all(not d["uses"] and not d["training_authorization"] for d in (m, doc)))
    _, rights_files = release_wave.packet(private, rights88.PACKET, guard)
    check(
        doc["source_rights_manifest"] == rights88.MANIFEST
        and doc["source_rights_review"]
        == rights_files[rights88.BATCH + "/review.json.xz"]
    )
    evidence = rights88.read(private, guard)
    for k in ("library", "origin", "revision"):
        check(doc[k] == evidence[k])
    records = doc["records"]
    check(records.keys() == evidence["results"].keys())
    scopes = {c["batch"]: c for c in doc["cohorts"]}
    check(len(scopes) == len(doc["cohorts"]) == 3)
    roots = {}
    for i in range(3):
        guard()
        offer = rec.delivery(i, True)
        _, files = release_wave.packet(private, offer["packet"], guard)
        env = rec.inventory(private, guard, i)
        c = scopes.pop(env["batch"])
        check(c["manifest"] == next(iter(offer["manifests"].values()))["digest"])
        check([c["inventory"]] == [v for k, v in files.items() if k.endswith(".xz")])
        check(c["source_review"] == env["source_review_sha256"])
        check(
            c["source_modules"] == len(env["source_scope"])
            and c["source_scope"] == digest(env["source_scope"])
        )
        check(
            env["environment"]["library"] == doc["library"]
            and env["source_revision"] == doc["revision"]
        )
        check(
            doc["shared_environment_commitments"]
            == {
                k: digest(env[k])
                for k in (
                    "build_plan",
                    "compiler",
                    "configuration",
                    "dependencies",
                    "environment",
                    "library_files",
                )
            }
        )
        for path, src in env["source_scope"].items():
            key = path[:-5].replace("/", ".")
            check(key not in roots and src == records[key]["source_sha256"])
            roots[key] = env["batch"]
    graph = {}
    for key, r in records.items():
        guard()
        ev = evidence["results"][key]
        check(not r["uses"] and r["candidate_batch"] == roots.get(key))
        check(
            digest(ev) == r["source_rights_record"]
            and ev["status"] == r["source_rights_status"]
        )
        check(all(ev[k] == r[k] for k in ("path", "source_sha256", "compiled_sha256")))
        graph[key] = [d for d in ev["direct_imports"] if d in records]
        check(graph[key] == r["direct_native_imports"])
        check(
            [d for d in ev["direct_imports"] if d not in records]
            == r["direct_external_imports"]
        )
    closure, stats = measure(graph, roots)
    for k, (size, depth) in stats.items():
        check(
            (size, depth)
            == (
                records[k]["native_transitive_import_count"],
                records[k]["native_dependency_depth"],
            )
        )
    counts = dict(
        candidate_scope_modules=len(roots),
        candidate_scope_static_native_closure=len(closure),
        compiled_native=len(records),
        max_static_depth=max(d for n, d in stats.values()),
    )
    check(counts == m["counts"] == doc["counts"])
    guard()
    return dict(
        packet=PACKET, counts=counts, admitted=0, uses=[], training_authorization=False
    )
