"""Cross-check original source anchors and producer inventories. No local proof credit."""

import re
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection
from time import monotonic
from . import breadth as b, logic_volume, native_wave, native_audit as n, transport as t
from .digest_offer import pin, check, encode

MIT = "9826cc7b61d70e0bad7e938c5d1b049c29ece942368c325abe2d1def1afbdc0a"
RELEASE = "089f7e513ed3e9436d191f4986330c0b53809c86b5997f5eb7f25550c374fa48"
PROJECTS = {
    "MathResearch": ("AxelHu/math-research", "9a368c2e113188b54c3838c9bd1d046d67a0ca92", 67, 5),
    "ExactOverlaps": (
        "AxelHu/exact-overlaps",
        "1585e00d322f1ed7742d7a585b2e1c9f6f0dcb9f",
        51,
        1,
    ),
}


def common(r, origin, rev, release):
    check(r["network_isolated"] and r["source_read_only"] and not r["uses"])
    check((r["origin"], r["source_revision"]) == (origin, rev))
    check(not any(r[k]["uses"] for k in ("environment", "compiler", "build_plan")))
    check(
        r["compiler"]["release"] == release
        and pin(encode(r["build_plan"]) + b"\n") == r["build_plan_sha256"]
    )
    check(pin(r["license_text"].encode()) == r["source_license"])
    lib = r["library_files"]
    check(
        len(lib) == r["environment"]["file_count"]
        and pin(encode(lib)) == r["environment"]["library"]
    )
    return lib


def sidecars(expected, actual, count):
    check(expected.keys() == actual.keys())
    delta = {k: [h, actual[k]] for k, h in expected.items() if actual[k] != h}
    check(
        len(delta) == count
        and all(
            k.endswith((".ilean.hash", ".olean.hash", ".olean.private.hash")) for k in delta
        )
    )
    return pin(encode(delta))


def candidates(private, guard, kind):
    if kind == "infenv":
        r = b.inventory(private, guard, kind)
        project = r["project"]
        check(project == "InfinitaryCombinatorics")
        origin, rev, _, _ = b.src.PROJECTS[project]
        lib = common(r, origin, rev, n.mc.assets.ARCHIVE)
        old = next(
            x
            for x in native_wave.inventory(private, guard, "mixed")["records"]
            if x["project"] == project
        )
        z = native_wave.inventory(private, guard, "logic", expansion=logic_volume.w.EXPANSION)
        check(old["library_files"].items() <= lib.items())
        check(
            {
                k.removeprefix("reviewed-yesmeta/"): v
                for k, v in lib.items()
                if k.startswith("reviewed-yesmeta/")
            }
            == z["library_files"]
        )
        paths = {
            m.replace(".", "/") + ".lean": h for m, h in r["closure_source_hashes"].items()
        }
        check(
            len(paths) == 44
            and r["source_scope"].items() <= paths.items()
            and all(b.src.allowed(project, k) for k in paths)
        )
        check(all(b.src.prior.PREFIX + k[:-5] + ".olean" in lib for k in paths))
        base, idx = n.index(private, guard, project)
        check({k: v for k, v in idx.items() if k.endswith(".lean")}.items() <= paths.items())
        check(
            r["source_license"] == idx["LICENSE"]
            and r["source_notices"]["sha256"]
            == idx["NOTICE"]
            == pin(r["source_notices"]["text"].encode())
        )
        yield r, dict(paths, LICENSE=idx["LICENSE"], NOTICE=idx["NOTICE"]), base, idx, 0, None
    else:
        check(kind == "axel_env")
        doc = b.inventory(private, guard, kind)
        cache = doc["cache"]
        check(not cache["uses"] and len(cache["library_files"]) == 90582)
        check(
            {r["project"] for r in doc["records"]} == set(PROJECTS) and len(doc["records"]) == 2
        )
        for r in doc["records"]:
            origin, rev, count, diff = PROJECTS[r["project"]]
            lib = common(r, origin, rev, RELEASE)
            check(r["configuration"]["source_dir"] == "formal" and r["source_license"] == MIT)
            deps = {
                k.removeprefix(".lake/packages/mathlib/"): h
                for k, h in lib.items()
                if k.startswith(".lake/packages/")
            }
            difference = sidecars(cache["library_files"], deps, diff)
            paths = {}
            for row in r["source_records"].values():
                path = row["path"]
                check(
                    re.fullmatch(r"formal/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.lean", path)
                    and path not in paths
                )
                check(
                    row["root_candidate"]
                    and not any(
                        row[x]
                        for x in (
                            "protected_signal",
                            "restriction",
                            "unsafe",
                            "provenance",
                            "uses",
                        )
                    )
                )
                check(b.src.prior.PREFIX + path[7:-5] + ".olean" in lib)
                paths[path] = row["sha256"]
            check(len(paths) == count == r["environment"]["native_oleans"])
            for key, x in r["source_scope"].items():
                check(
                    x["upstream_path"] == "formal/" + key
                    and paths[x["upstream_path"]] == x["sha256"]
                )
            yield r, dict(paths, LICENSE=MIT), None, {}, diff, difference


def recover(private, guard, kind):
    deadline = monotonic() + 180
    for r, paths, base, prior, count, delta in candidates(private, guard, kind):
        origin, rev = r["origin"], r["source_revision"]
        root = t.directory(private, "original75-" + rev)
        names = sorted(paths)

        def worker(i):
            conn = HTTPSConnection("raw.githubusercontent.com", timeout=12)
            try:
                for name in names[i::4]:
                    guard()
                    check(monotonic() < deadline)
                    h = paths[name]
                    if name in prior or (root / h).exists():
                        data = t.read(base if name in prior else root, h, 4 << 20)
                    else:
                        conn.request(
                            "GET",
                            f"/{origin}/{rev}/{name}",
                            headers={"Accept-Encoding": "identity"},
                        )
                        with conn.getresponse() as reply:
                            check(reply.status == 200)
                            data = reply.read((4 << 20) + 1)
                    guard()
                    check(len(data) <= 4 << 20 and pin(data) == h and b"\0" not in data)
                    data.decode()
                    t.put(root, h, data)
            finally:
                conn.close()

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(worker, range(4)))
        guard()
        index = t.put(root, "index.json", encode(paths))
        report = dict(
            project=r["project"],
            origin=origin,
            revision=rev,
            index=index,
            license=r["source_license"],
            modules=sum(k.endswith(".lean") for k in paths),
            reviewed=len(r["source_scope"]),
            library=r["environment"]["library"],
            checksum_sidecars=count,
            delta=delta,
            admitted=0,
            uses=[],
            training_authorization=False,
            release=False,
        )
        print(r["project"], t.put(root, "source.json", encode(report)), flush=True)
