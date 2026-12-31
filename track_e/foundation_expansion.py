"""Foundation expansion. Verify original source and cache metadata, no admission."""

import hashlib
from http.client import HTTPSConnection
import json

from . import expansion as e, transport as t
from .digest_offer import check, encode, pin

TRANSPORT = "c3cd9bad6a47eada3f7c3fd26666d03dcba832180ae0910a341ed0e3fa287830"
PACKET = "7d21a14ee620b9b36a7a23b86d5ab0f2467c80543ec2d3373a1502ada649abe0"
PROVENANCE = "de6fa8de891e02182d427b36325c686b37be026684f9f36bfa4c363077c59d2e"


def packet(key):
    raw = (e.REPORTS / "deliveries80.json").read_bytes()
    check(pin(raw) == TRANSPORT)
    ((name, digest),) = json.loads(raw)["deliveries"][key]["manifests"].items()
    return name, digest


def inventory(private, guard):
    name, digest = packet(PACKET)
    entry = dict(packet=PACKET, manifests={name: dict(digest=digest)})
    doc = e.b.read_inventory(private, guard, entry, "native-437-cache-inventory", 5095469)
    pilot = e.inventory(private, guard, "foundation")
    check(doc["cache"] == pilot["cache"])
    previous, prior, _, _ = e.inspect(pilot, "foundation", "Foundation")
    (r,) = doc["records"]
    check(r["project"] == "Foundation" and r["compiler"] == previous["compiler"])
    check(r["source_license"] == e.APACHE and r["configuration"] == previous["configuration"])
    check(r["source_docs"] == previous["source_docs"])
    lib = e.c.common(r, *e.FOUNDATION, e.release_assets.SOURCES["jamesyc/proofs"][3])
    prefix = ".lake/packages/"
    deps = {k.removeprefix(prefix + "mathlib/"): v for k, v in lib.items() if k.startswith(prefix)}
    delta = e.c.sidecars(doc["cache"]["library_files"], deps, 0)
    paths = {}
    for row in r["source_records"].values():
        path = row["path"]
        key = e.source_path(path, True)
        check(path not in paths and e.b.src.prior.PREFIX + key[:-5] + ".olean" in lib)
        check(row["root_candidate"] and not any(
            row[k] for k in ("protected_signal", "restriction", "unsafe", "provenance", "uses")
        ))
        paths[path] = row["sha256"]
    check(len(paths) == 148 == r["environment"]["native_oleans"])
    for key, item in r["source_scope"].items():
        check(e.source_path(item["upstream_path"], True) == key and paths[key] == item["sha256"])
    paths.update({k: prior[k] for k in e.DOCS | {"LICENSE"}})
    check(prior.items() <= paths.items())
    return doc, r, paths, prior, delta


def recover(private, guard):
    _, r, paths, prior, delta = inventory(private, guard)
    base = t.private(private / ("original78-" + e.FOUNDATION[1]))
    check(t.read(base, "index-foundation.json") == encode(prior))
    return e.c.recover_one(private, guard, (r, paths, base, prior, 0, delta),
                           "original78-", "-foundationexpansion")


def dependency(private, guard):
    doc, r, _, _, _ = inventory(private, guard)
    name, digest = packet(PROVENANCE)
    folder, pins = e.b.release_wave.packet(private, PROVENANCE, guard)
    check(pins[name + "/manifest.json"] == digest)
    manifest = json.loads(t.read(folder / name, "manifest.json"))
    check(manifest["schema"] == "track-e/dependency-provenance-supplement-manifest-1")
    (f,) = manifest["files"]
    raw = t.read(folder / name, "provenance.json")
    check(pin(raw) == f["sha256"] and len(raw) == f["bytes"])
    q = json.loads(raw)
    check(q["schema"] == "track-e/dependency-provenance-supplement-1")
    check(not q["uses"] and q["training_authorization"] is False)
    check(q["module"] == "Batteries.Tactic.OpenPrivate" and q["compiler"] == r["compiler"])
    cache = doc["cache"]
    reader = q["cache_reader"]
    check(reader["source_revision"] == cache["revision"] and reader["network_isolated"])
    check(not reader["uses"])
    prefix = ".lake/packages/batteries/"
    artifacts = {k[len(prefix):]: v for k, v in cache["library_files"].items()
                 if k.startswith(prefix + ".lake/build/lib/lean/Batteries/Tactic/OpenPrivate.")}
    check(len(artifacts) == 13 and artifacts == q["artifacts"])
    unpack, pilot, expanded = q["stages"]
    for stage in q["stages"]:
        check(stage["artifact_map"] == pin(encode(artifacts)) and not stage["uses"])
    check(pilot["inventory_manifest"] == "371a5075411ee9c28e2eaf94530935f888d945e6f3af3b44c14ec0d7b5c7d992")
    check(expanded["inventory_manifest"] == packet(PACKET)[1])
    for stage in (pilot, expanded):
        check(not stage["openprivate_reachable"] and not stage["unresolved_imports"])
    source = q["source"]
    dep = cache["dependencies"]["batteries"]
    check(source["origin"] == dep["package"]["url"] == "https://github.com/leanprover-community/batteries")
    check(source["tree"] == dep["tree"] and source["revision"] == dep["package"]["revision"])
    check(source["path"] == "Batteries/Tactic/OpenPrivate.lean")
    check(source["license"] == dep["license"] == "Apache-2.0")
    check(source["license_sha256"] == dep["notice_sha256"] == pin(dep["notice"].encode()))
    for path, h in [(source["path"], source["sha256"]), ("LICENSE", source["license_sha256"])]:
        guard()
        if not (private / ("batteries80-" + h)).exists():
            conn = HTTPSConnection("raw.githubusercontent.com", timeout=12)
            try:
                conn.request("GET", "/leanprover-community/batteries/" + source["revision"] + "/" + path)
                reply = conn.getresponse()
                check(reply.status == 200)
                data = reply.read(1 << 20)
                check(pin(data) == h)
                t.put(private, "batteries80-" + h, data)
            finally:
                conn.close()
        data = t.read(private, "batteries80-" + h)
        check(pin(data) == h)
        if path == source["path"]:
            check(hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == source["git_blob"])
    return dict(artifacts=pin(encode(artifacts)), source=source, scope_receipt=dep["source_receipt"],
                compiled_imports_checked=False, admitted=0, uses=[], training_authorization=False)
