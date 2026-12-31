"""Match geometry dependency evidence to the screen33 library. No model-use grants."""

from collections import Counter
from hashlib import sha1
import json
import lzma
from pathlib import Path
import re

from . import build87 as b, prepare87, project_link as link, transport as t
from .digest_offer import check, encode, pin

PACKET = "d55ce7f79e4823700fe6e2f430cca4bef3a493ec7c9eba3e55be02e965a7ee08"
BATCH = "e-evidence-20261222-geometry-finalbreadth-dependency-rights-01"
MANIFEST = "a8a58b3c274d5d8d67aef5c5d1db6006111ffb5a6018f341334e9de24a350451"
REVIEW = "fdbcdb3995282e189132d8bb23fb662eb4488184e11e749ad82072a19f5d2f48"
COVERAGE = "1866f600729e6fe3d0526a0b1222cd72587720449d559a05acc7bb6c1c87e1a6"
APACHE = "Apache 2.0 license as described in the file LICENSE"
FLAGS = re.compile(
    r"non[- ]?commercial|no[- ]?derivatives|no[-_ ]?(?:AI|ML|training)\b|"
    r"do not use|all rights reserved|opt[- ]?out|\b(?:AGPL|LGPL|GPL|MIT)\b|"
    r"CC[- ]BY[- ](?:NC|ND|SA)|copied from|derived from|adapted from|based on|"
    r"ported from|permission from|licen[cs]e:|PutnamBench|miniF2F|proofnet|"
    r"\b(?:not permitted|not allowed|prohibited|forbidden)\b", re.I
)


def read(private, guard):
    root, pins = b.rec.b.release_wave.packet(private, PACKET, guard)
    raw = t.read(root / BATCH, "manifest.json")
    check(pin(raw) == MANIFEST)
    doc = json.loads(raw)
    check(doc["batch_id"] == BATCH and doc["schema"] == "track-e/native-source-rights-manifest-1")
    (spec,) = doc["files"]
    check(spec["path"] == "review.json.xz" and spec["uncompressed_sha256"] == REVIEW)
    check(pins == {BATCH + "/manifest.json": MANIFEST, BATCH + "/review.json.xz": spec["sha256"]})
    compressed = t.read(root / BATCH, "review.json.xz", 469560)
    check(len(compressed) == spec["bytes"] == 469560 and pin(compressed) == spec["sha256"])
    stream = lzma.LZMADecompressor(memlimit=256 << 20)
    data = stream.decompress(compressed, max_length=3807808)
    check(stream.eof and not stream.unused_data and len(data) == spec["uncompressed_bytes"] == 3807807)
    check(pin(data) == REVIEW)
    evidence = json.loads(data)
    for d in (doc, evidence):
        check(d["training_authorization"] is False and d["uses"] == [])
    check(evidence["schema"] == "track-e/native-source-rights-review-1")
    check(evidence["counts"] == {"candidate": 3520} and len(evidence["results"]) == 3520)
    return evidence


def attribution(raw, row):
    text = raw.decode()
    check(row["root_grant"] == link.GEOMETRY_LICENSE and row["root_notice"] == link.GEOMETRY_NOTICE)
    check(row["status"] == "candidate" and row["uses"] == [])
    check(row["signals"] == dict(protected_signal=False, restriction=False, root_candidate=True, unsafe=False))
    front, sep, body = text.partition("-/")
    header = front + sep
    if row["provenance"] is True:
        check(row["header_review"] == "permissive_candidate" and text.count("Copyright") == 1)
        check("Authors:" in front and row["notice_sha256"] == pin(header.encode()))
    else:
        check(row["provenance"] is False and row["notice_sha256"] is None)
        check(row["header_review"] == "missing_or_ambiguous_notice")
        check("copyright" not in text.lower())
    # A standard copyright line in an explicitly granted Apache header is
    # distinct from a reservation in the body or a header without the grant.
    scan = text
    if row["provenance"] and APACHE in front and front.count("All rights reserved.") == 1:
        scan = text.replace("All rights reserved.", "", 1)
    if FLAGS.search(scan):
        return "hold", None
    if APACHE in front and sep and text.startswith("/-"):
        if "license" in body.lower():
            return "hold", None
        return ("explicit" if row["provenance"] else "supplement"), header.encode()
    check(not row["provenance"])
    return ("hold" if "license" in text.lower() else "inherited"), None


def match(path, data, row, source, compiled):
    module = path[:-5].replace("/", ".")
    check(b.rec.b.src.allowed(b.GEO, path) and row["path"] == path and row["module"] == module)
    check(row["source_sha256"] == source == pin(data))
    check(row["compiled_sha256"] == compiled)
    check(row["blob"] == sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest())
    check(row["direct_imports"] == b.compiler.rr.imports(data.decode()))
    return attribution(data, row)


def audit(private, guard, reverse=False):
    guard()
    evidence = read(private, guard)
    project = b.GEO
    info = prepare87.manifest()["inputs"][project]
    env, _, _, paths, committed = b.rec.scope(private, guard, project)
    check(evidence["origin"] == env["origin"] and evidence["revision"] == env["source_revision"])
    check(evidence["library"] == env["environment"]["library"])
    check(evidence["native_plan"] == env["build_plan"]["selection"])
    check(evidence["native_scope"] == env["source_notices"]["native_scope"] == "Analysis/Geometry/Topology")
    check(len(paths) == len(evidence["results"]) == 3520)
    origin = t.private(private / ("recovery87-" + info["revision"]))
    raw = t.read(origin, "index.json")
    check(pin(raw) == info["plan"]["source"])
    idx = json.loads(raw)
    check(set(idx) == paths | {"LICENSE", "NOTICE"} and committed.items() <= idx.items())
    for label, key, digest in (("LICENSE", "license", link.GEOMETRY_LICENSE),
                               ("NOTICE", "notice", link.GEOMETRY_NOTICE)):
        check(evidence[key] == idx[label] == digest == pin(t.read(origin, digest)))
    coverage = (b.rec.ROOT / "coverage87.json").read_bytes()
    check(pin(coverage) == COVERAGE)
    (receipt,) = json.loads(coverage)["builds"]["g"]["reports"]
    root = t.private(private / ("verified87-" + info["plan"]["token"]))
    progress = t.read(root, "progress-" + receipt["report"] + ".json")
    check(pin(progress) == receipt["report"] and json.loads(progress)["finished"])
    inv = t.read(root, "inventory.json")
    check(pin(inv) == json.loads(progress)["verified"])
    built = json.loads(inv)
    check(built.keys() <= paths and len(built) == 1084)
    selected = b.targets(private, project, idx)
    check(selected.keys() <= built.keys())
    dest = t.directory(private, "geometry-rights88-" + pin(encode([REVIEW, pin(Path(__file__).read_bytes())])))
    records, counts, compiled_counts = {}, Counter(), Counter()
    extra = paths - committed.keys()
    check(len(extra) == 507)
    for path in sorted(paths, reverse=reverse):
        guard()
        module = path[:-5].replace("/", ".")
        row = evidence["results"][module]
        data = t.read(origin, idx[path], 4 << 20)
        target = Path(path).with_suffix(".olean")
        compiled = env["library_files"][b.rec.b.src.prior.PREFIX + str(target)]
        status, header = match(path, data, row, idx[path], compiled)
        counts[status] += 1
        if path in built:
            check(built[path]["source"] == idx[path] and built[path]["files"][target.name] == compiled)
            check(pin(t.read(root / "library" / target.parent, target.name)) == compiled)
            compiled_counts[status] += 1
        records[path] = dict(source=idx[path], evidence=pin(encode(row)), status=status,
                             header=t.put(dest, pin(header), header) if header else None,
                             compiled=compiled, local=path in built, extra=path in extra, uses=[])
    guard()
    index = t.put(dest, "index.json", encode(dict(sorted(records.items()))))
    result = dict(packet=PACKET, manifest=MANIFEST, review=REVIEW, coverage=COVERAGE,
                  origin=evidence["origin"], revision=evidence["revision"], index=index,
                  source_review=dict(counts), local_review=dict(compiled_counts),
                  extra=len(extra), extra_built=len(extra & built.keys()), targets=len(selected),
                  selected=sum(selected.values()), library=evidence["library"],
                  license=evidence["license"], notice=evidence["notice"],
                  reviewer=pin(Path(__file__).read_bytes()), teacher=None, uses=[], admitted=0,
                  training_authorization=False, release=False)
    t.put(dest, "receipt.json", encode(result))
    return result
