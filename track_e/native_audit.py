"""Cross-check native inventory commitments against earlier exact libraries and raw sources."""

from . import native_sources as sources, native_wave as w, project_inventories as pi
from . import cache_unpack as cache, mathlib_cache as mc, transport as t
from .digest_offer import check, encode, pin
import json

INDEX = {
    "YesMetaZFC": "050d98f0bdcc94c7f0242e6a3fd310d29dd79ad658a1ecc85f98fcd85b626a9d",
    "Nyll": "795ae296f067f779dcac0d8453208589616365d842462779ceb836d90ad1b816",
    "DifferentialGeometry": "aea77015b43f691797a6c31aade6895b7cffe0b95b54fbb895c283382a08631e",
    "InfinitaryCombinatorics": "6a09ce74d979c0945caf498ac43b58e60140f6706c66d467e86e7828acb8899f",
}


def index(private, guard, project):
    root = t.private(private / ("wave73-" + sources.PROJECTS[project][1]))
    raw = t.read(root, "index.json")
    check(pin(raw) == INDEX[project])
    idx = json.loads(raw)
    for k, h in idx.items():
        guard()
        check(k in ("LICENSE", "NOTICE") or sources.allowed(project, k))
        check(pin(t.read(root, h, 4 << 20)) == h)
    return root, idx


def check_native(private, guard, project):
    root, idx = index(private, guard, project)
    records, outputs, scope = sources.scope(private, guard, project)
    check(scope.items() <= idx.items() and set(idx) == set(outputs) | {"LICENSE", "NOTICE"})
    pins = t.read(private, "role73-preflight.json")
    check(pin(pins) == w.GRANTS)
    grants = json.loads(pins)
    info = {}
    if project != "YesMetaZFC":
        all_cache = mc.inventory(private, guard)["cache"]["library_files"]
        official = {
            k: h
            for k, h in all_cache.items()
            if not k.startswith(".lake/build/lib/lean/Cache/")
        }
        check(pin(encode(official)) == cache.LIBRARY)
    if project in ("Nyll", "DifferentialGeometry"):
        old, old_outputs, _ = sources.prior.scope(private, guard, project)
        check(old_outputs.items() <= outputs.items())
    for v in records:
        guard()
        name = v["batch"].split("-")[2]
        check(
            not v.get("uses") and not v["environment"]["uses"] and not v["build_plan"]["uses"]
        )
        check(v["compiler"]["release"] == mc.assets.ARCHIVE and not v["compiler"]["uses"])
        check(pin(encode(v["build_plan"]) + b"\n") == v["build_plan_sha256"])
        lib = v["library_files"]
        check(len(lib) == v["environment"]["file_count"])
        check(v["source_license"] == idx["LICENSE"])
        if project == "YesMetaZFC":
            check(
                v["source_read_only"] and v["network_isolated"] and not v["external_packages"]
            )
            check(pin(v["source_license_text"].encode()) == idx["LICENSE"])
            check(
                pin(v["source_notice"].encode()) == v["source_notice_sha256"] == idx["NOTICE"]
            )
            check(len(lib) == 510 and v["environment"]["native_oleans"] == 102)
        else:
            check(pin(v["license_text"].encode()) == idx["LICENSE"])
            check(
                pin(v["source_notices"]["text"].encode())
                == v["source_notices"]["sha256"]
                == idx["NOTICE"]
            )
            if project == "InfinitaryCombinatorics":
                # This independently built inventory matches even the two Lake checksum sidecars.
                pairs = [
                    (k.removeprefix(".lake/packages/mathlib/"), h)
                    for k, h in lib.items()
                    if k.startswith(".lake/packages/")
                ]
                check(len(pairs) == len(all_cache) and dict(pairs) == all_cache)
            else:
                check(pi.compare(lib, official) == 9117 and pi.compare(lib, all_cache) == 9135)
            if project in ("Nyll", "DifferentialGeometry"):
                check(pin(encode(lib)) == grants[name]["library"])
        info[name] = dict(
            project=project,
            revision=sources.PROJECTS[project][1],
            files=len(lib),
            library=pin(encode(lib)),
            review=v["source_review_sha256"],
            license=idx["LICENSE"],
            notice=idx["NOTICE"],
            index=INDEX[project],
            uses=[],
            admitted=0,
        )
    return info
