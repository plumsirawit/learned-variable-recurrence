"""Private v0.1 evidence check. No producer binaries, remote paths or new grants."""

from collections import Counter
from hashlib import sha1
import json
import lzma
from pathlib import Path
import re
import sys

from track_e import prepare87
from . import formalmath_subset as fm, formalmath_replay as fr
from .formalmath_subset import t, pin, require, reserve, PRIVATE, guard, sha, OUT
from .formalmath_overlap import REGISTER

TRANSPORT = "b08e4a317ed6563a0adb0e35fa400ed9f29642f9dedc6aa56dbfa050c2f18b3d"
SOURCE = "track-e/formalmath-source-packet-1"
DEPS = "track-e/formalmath-dependency-source-packet-1"


def unique(items):
    require(len(dict(items)) == len(items))
    return dict(items)


def loads(raw):
    return json.loads(raw, object_pairs_hook=unique)


def packets():
    archive = PRIVATE / "direct22"
    root = archive / "inbox" / TRANSPORT

    def cached(name, limit):
        return t.read(
            root if name == "transport.json" else root / "objects", name, limit
        )

    record = t.receive(archive, TRANSPORT, cached, guard)
    require(record["files"] == 4 and record["bytes"] == 382786)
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
        require(
            m["cohorts"] == list(fm.LABELS) and path == m["batch_id"] + "/manifest.json"
        )
        (entry,) = m["files"]
        compressed = objects.pop(m["batch_id"] + "/" + t.component(entry["path"]))
        require(
            pin(compressed) == entry["sha256"] and len(compressed) == entry["bytes"]
        )
        dec = lzma.LZMADecompressor(memlimit=128 << 20)
        plain = dec.decompress(compressed, max_length=16 << 20)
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
    return source, deps


def checked_text(entry):
    data = entry["text"].encode()
    require(len(data) == entry["bytes"] and pin(data) == entry["sha256"])
    return pin(data)


def imports(edges):
    return {i["module"] for i in edges}


def verify():
    guard()
    src, deps = packets()
    require(
        src["teacher"] is None
        and src["frozen_register"] == REGISTER
        and src["frozen_snapshot"] == fm.SNAPSHOT
    )
    require(src["import_gaps"] == [] and deps["potential_restrictions"] == [])
    require(src["redistribution"] == "pending_affirmative_independent_review")
    require(src["cohort"] == fm.PROOF)
    export = (OUT / "fm_export3.json").read_bytes()
    require(pin(export) == fr.EXPORT)
    snapshot = loads(export)
    package = PRIVATE / ("fm-subset-" + snapshot["package"])
    require(fm.recount(package, snapshot["package"]) == snapshot["counts"])
    fm.store.guard()
    for name, role in zip(fm.LABELS, ("proof_supervision", "source_lm"), strict=True):
        raw = t.read(package, name + "-manifest.json")
        require(pin(raw) == fm.store.OFFERS[name]["pin"])
        grant = src["role_manifests"][role]
        require(grant["manifest_sha256"] == loads(raw)["offer"] and not grant["uses"])
    orig, index = fm.claims.n.index(PRIVATE, guard, fm.PROJECT)
    root = src["root_grant"]
    require(root["license"] == "Apache-2.0" and root["source_revision"] == fm.REV)
    for name in ["LICENSE", "NOTICE"]:
        require(t.read(package, name) == root[name.lower() + "_text"].encode())
        require(
            pin(t.read(package, name)) == root[name.lower() + "_sha256"] == index[name]
        )
    _, built, _, _ = fr.frozen_library()
    native = src["source_modules"]
    require(
        len(native) == deps["native_source_count"] == 32
        and native.keys() == src["compiled_native_imports"].keys()
    )
    for module, row in native.items():
        guard()
        path = row["path"]
        require(
            module.replace(".", "/") + ".lean" == path
            and not row["uses"]
            and row["revision"] == fm.REV
        )
        data = t.read(orig, index[path])
        require(
            len(data) == row["bytes"]
            and pin(data) == row["source_sha256"] == index[path]
        )
        require(
            sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            == row["git_blob"]
            == src["upstream_tree"]["files"][path]["sha"]
        )
        require(
            row["root_grant"] == index["LICENSE"]
            and row["root_notice"] == index["NOTICE"]
        )
        require(
            row["file_review"]["license"] == "Apache-2.0"
            and row["file_review"]["sha256"] == index[path]
        )
        if path in built:
            require(
                row["compiled_sha256"]
                == built[path]["files"][Path(path).stem + ".olean"]
            )
    candidates = {}
    for item in src["candidate_records"]:
        row = native[item["source_module"]]
        require(
            row["candidate_source"]
            and item["source_review"] == src["source_review"]
            and not item["uses"]
        )
        require(
            item["source_sha256"] == row["source_sha256"]
            and item["source_git_blob"] == row["git_blob"]
        )
        start, end = item["offsets"]
        raw = t.read(orig, item["source_sha256"])
        require(
            0 <= start < end <= len(raw)
            and pin(raw[start:end]) == item["declaration_sha256"]
        )
        candidates[item["declaration_sha256"]] = item
    require(len(candidates) == len(src["candidate_records"]) == 68)
    texts = set()
    for _, uid, x, y in map(
        loads, t.read(package, fm.PROOF + "-direct.jsonl").splitlines()
    ):
        r = candidates[uid]
        require(
            x.endswith(":=")
            and pin(x[:-2].encode()) == r["statement_sha256"]
            and pin(y.encode()) == r["proof_sha256"]
        )
        require(native[r["source_module"]]["path"] in built)
        texts.add(uid)
    require(len(texts) == 23)
    require(
        {loads(v)[1] for v in t.read(package, fm.SOURCE + "-direct.jsonl").splitlines()}
        == texts
    )
    guard()
    external = deps["module_source_and_compiled_edges"]
    require(
        len(external) == deps["external_module_count"] == 2743
        and native.keys().isdisjoint(external)
    )
    direct = {
        m for edges in src["compiled_native_imports"].values() for m in imports(edges)
    } - native.keys()
    require(
        direct == src["direct_external_modules"].keys() and direct <= external.keys()
    )
    require(
        all(
            external[k]["compiled_sha256"] == v["compiled_sha256"]
            for k, v in src["direct_external_modules"].items()
        )
    )
    pending = set(direct)
    visited = set()
    while pending:
        module = pending.pop()
        visited.add(module)
        pending.update(imports(external[module]["imports"]) - visited)
    require(visited == external.keys())
    tool = {k: checked_text(v) for k, v in src["toolchain_notices"].items()}
    meta = {}
    for k, package in src["dependencies"].items():
        require(
            not package["uses"]
            and not package["unread_metadata"]
            and package["license"] in ("MIT", "Apache-2.0")
        )
        meta[k] = {
            name: checked_text(v)
            for name, v in package["root_and_nested_metadata"].items()
        }
        require(package["root_grant"] in meta[k].values())
    base, libs = prepare87.eb.trees(PRIVATE)
    matched = Counter()
    for i, (mod, edge) in enumerate(external.items()):
        if i % 64 == 0:
            guard()
        require(re.fullmatch(r"[\w']+(?:\.[\w']+)*", mod))
        r = edge["source"]
        k = edge["package"]
        require(not edge["uses"] and not r["uses"] and r["package"] == k)
        if k == "Lean-toolchain":
            require(
                r["root_notices"] == tool and r["status"] == "source_hash_bound_release"
            )
            folders = [base / "lib/lean"]
        else:
            package = src["dependencies"][k]
            require(
                r["root_grant"] == package["root_grant"]
                and r["revision"] == package["revision"]
                and r["status"] == "source_blob_verified"
            )
            require(
                all(meta[k][n] == v for n, v in r["applicable_notice_hashes"].items())
            )
            folders = (
                [libs[0]]
                if k == "mathlib"
                else [v for v in libs[1:] if v.parents[3].name == k]
            )
        (folder,) = folders
        path = folder / (mod.replace(".", "/") + ".olean")
        require(path.resolve() == path and sha(path) == edge["compiled_sha256"])
        matched[k] += 1
    require(matched == deps["package_counts"])
    guard()
    return dict(
        transport=TRANSPORT,
        export=fr.EXPORT,
        implementation=sha(Path(__file__)),
        native=len(native),
        locally_compiled_native=len(built),
        candidate_slices=len(candidates),
        joined=len(texts),
        external_compiled=len(visited),
        direct=len(direct),
        package_metadata=sum(map(len, meta.values())),
        tool_notices=len(tool),
        cited_gaps=len(src["rights_gaps"]),
        admitted=0,
        redistribution_cleared=0,
        training=False,
        release=False,
        uses=[],
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit())
    path = OUT / ("fm_evidence" + label + ".json")
    require(not path.exists())
    with reserve("eo_fmevidence", 155, 2):
        result = verify()
        with path.open("x") as out:
            json.dump(result, out, indent=2, sort_keys=True)
            out.write("\n")
