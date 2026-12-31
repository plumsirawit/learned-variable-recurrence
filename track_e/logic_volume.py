"""Strict superset of the 102-module package-free Lean library for definition screening."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection
import re
from time import monotonic
from . import native_wave as w, native_audit as audit, native_sources as sources, transport as t
from .digest_offer import check, pin, encode

PROJECT = "YesMetaZFC"


def scope(private, guard):
    v = w.inventory(private, guard, "logic", expansion=w.EXPANSION)
    old = w.inventory(private, guard, "logic")
    for k in (
        "origin",
        "revision",
        "compiler",
        "source_license",
        "source_notice_sha256",
        "source_license_text",
        "source_notice",
        "project",
    ):
        check(v[k] == old[k])
    check(v["source_read_only"] and v["network_isolated"] and not v["external_packages"])
    check(not v["environment"]["uses"] and not v["build_plan"]["uses"])
    check(pin(encode(v["build_plan"]) + b"\n") == v["build_plan_sha256"])
    check(len(v["library_files"]) == v["environment"]["file_count"] == 1435)
    check(pin(encode(v["library_files"])) == v["environment"]["library"])
    check(old["library_files"].items() <= v["library_files"].items())
    check(v["environment"]["native_oleans"] == len(v["source_records"]) == 287)
    original, idx = audit.index(private, guard, PROJECT)
    expected = {"LICENSE": idx["LICENSE"], "NOTICE": idx["NOTICE"]}
    for name, record in v["source_records"].items():
        path = name.replace(".", "/") + ".lean"
        check(
            path == record["path"]
            and re.fullmatch(r"YesMetaZFC/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.lean", path)
            and path not in expected
        )
        check(
            record["role"]
            in ("mathematical", "dependency", "isolated_compiler_dependency_only")
        )
        check(sources.prior.PREFIX + path[:-5] + ".olean" in v["library_files"])
        expected[path] = record["sha256"]
    check(idx.items() <= expected.items())
    return v, original, idx, expected


def recover(private, guard):
    v, original, idx, expected = scope(private, guard)
    origin, rev, _, _ = sources.PROJECTS[PROJECT]
    check((v["origin"], v["revision"]) == (origin, rev))
    root = t.directory(private, "expanded74-" + rev)
    paths = sorted(expected)
    deadline = monotonic() + 200

    def worker(i):
        conn = HTTPSConnection("raw.githubusercontent.com", timeout=12)
        try:
            for path in paths[i::4]:
                guard()
                check(monotonic() < deadline)
                h = expected[path]
                if path in idx:
                    data = t.read(original, h, 4 << 20)
                elif (root / h).exists():
                    data = t.read(root, h, 4 << 20)
                else:
                    conn.request(
                        "GET",
                        f"/{origin}/{rev}/{path}",
                        headers={"Accept-Encoding": "identity"},
                    )
                    with conn.getresponse() as reply:
                        check(reply.status == 200)
                        data = reply.read((4 << 20) + 1)
                check(0 < len(data) <= 4 << 20 and pin(data) == h and b"\0" not in data)
                data.decode()
                guard()
                t.put(root, h, data)
        finally:
            conn.close()

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(worker, range(4)))
    guard()
    return t.put(root, "index.json", encode(expected))


def index(private, guard):
    v, _, _, expected = scope(private, guard)
    root = t.private(private / ("expanded74-" + sources.PROJECTS[PROJECT][1]))
    check(t.read(root, "index.json") == encode(expected))
    for h in expected.values():
        guard()
        check(pin(t.read(root, h, 4 << 20)) == h)
    return v, root, expected
