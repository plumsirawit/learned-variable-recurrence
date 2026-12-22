"""Recover pinned original Lean files and notices as inert data, excluding Lake scripts."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection, HTTPException
import json, re
from threading import Event, Lock
from time import monotonic
from . import (
    native_wave as wave,
    project_sources as prior,
    project_build as built,
    transport as t,
)
from .digest_offer import pin, encode, check

PROJECTS = {
    "DifferentialGeometry": (*prior.PROJECTS["DifferentialGeometry"][:2], 845, "geometry"),
    "Nyll": (*prior.PROJECTS["Nyll"][:2], 875, "mixed"),
    "InfinitaryCombinatorics": (
        "EgoFakeFantasy/InfinitaryCombinatorics",
        "fc2c313e9355eb4aeb876129e1c1f827664c6bab",
        32,
        "mixed",
    ),
    "YesMetaZFC": (
        "lanxinge/YesMetaZFC",
        "fdf328e5e071457225cbe981b98f7091b7e341b5",
        102,
        "logic",
    ),
}


def allowed(project, path):
    return bool(
        re.fullmatch(project + r"/(?:[a-zA-Z0-9_]+/)*[a-zA-Z0-9_]+\.lean", path)
        and "External/" not in path
        and (
            project != "DifferentialGeometry"
            or path.split("/")[1] in {"Topology", "Geometry", "Analysis"}
        )
    )


def scope(private, guard, project):
    origin, rev, count, kind = PROJECTS[project]
    obj = wave.inventory(private, guard, kind)
    records = [v for v in obj.get("records", [obj]) if v["project"] == project]
    sources = {}
    outputs = {}
    for v in records:
        check(v["origin"] == origin and v.get("source_revision", v.get("revision")) == rev)
        check(pin(encode(v["library_files"])) == v["environment"]["library"])
        for k, h in v["library_files"].items():
            if not k.startswith(prior.PREFIX) or not k.endswith(".olean"):
                continue
            path = k[len(prior.PREFIX) : -6] + ".lean"
            check(allowed(project, path) and outputs.setdefault(path, h) == h)
        for path, h in v["source_scope"].items():
            check(path in outputs and sources.setdefault(path, h) == h)
        if project == "YesMetaZFC":
            for m, r in v["source_records"].items():
                path = r["path"]
                check(path == m.replace(".", "/") + ".lean" and path in outputs)
                check(sources.setdefault(path, r["sha256"]) == r["sha256"])
        elif project == "InfinitaryCombinatorics":
            for module, h in v["source_notices"]["closure_source_hashes"].items():
                path = module.replace(".", "/") + ".lean"
                check(path in outputs and sources.setdefault(path, h) == h)
    check(len(outputs) == count)
    if project not in prior.PROJECTS:
        check(sources.keys() == outputs.keys())
    return records, outputs, sources


def recover(private, guard, project):
    origin, rev, count, kind = PROJECTS[project]
    records, outputs, sources = scope(private, guard, project)
    v = records[0]
    root = t.directory(private, "wave73-" + rev)
    old = private / ("upstream-" + rev)
    old_index = {}
    if project in prior.PROJECTS:
        raw = t.read(old, "index.json")
        check(pin(raw) == built.INDEX[project])
        old_index = json.loads(raw)
        check(all(x in outputs for x in old_index if x.endswith(".lean")))
    docs = {
        "LICENSE": v["source_license"],
        "NOTICE": (
            v["source_notice_sha256"] if kind == "logic" else v["source_notices"]["sha256"]
        ),
    }
    paths = sorted(docs) + sorted(outputs)
    expected = {**docs, **sources}
    lock = Lock()
    stop = Event()
    deadline = monotonic() + 250
    index = {}
    total = 0

    def worker(i):
        nonlocal total
        conn = HTTPSConnection("raw.githubusercontent.com", timeout=12)
        try:
            for name in paths[i::4]:
                if stop.is_set() or monotonic() >= deadline:
                    break
                guard()
                marker = pin(encode(name)) + ".json"
                if name in old_index:
                    h = old_index[name]
                    raw = t.read(old, h, 4 << 20)
                    check(pin(raw) == h)
                elif (root / marker).exists():
                    h = json.loads(t.read(root, marker))["sha256"]
                    raw = t.read(root, h, 4 << 20)
                    check(pin(raw) == h)
                else:
                    for attempt in range(2):
                        try:
                            conn.request(
                                "GET",
                                "/" + origin + "/" + rev + "/" + name,
                                headers={"Accept-Encoding": "identity"},
                            )
                            with conn.getresponse() as reply:
                                if reply.status != 200:
                                    print(
                                        project,
                                        reply.status,
                                        name if name in docs else "module",
                                        flush=True,
                                    )
                                check(reply.status == 200)
                                raw = reply.read((4 << 20) + 1)
                            break
                        except (TimeoutError, ConnectionError, HTTPException):
                            conn.close()
                            if attempt:
                                raise
                    h = pin(raw)
                guard()
                check(0 < len(raw) <= 4 << 20 and b"\x00" not in raw)
                raw.decode()
                check(name not in expected or h == expected[name])
                with lock:
                    total += len(raw)
                    check(total <= 192 << 20)
                    index[name] = h
                t.put(root, h, raw)
                t.put(root, marker, encode(dict(path=name, sha256=h, revision=rev)))
        except BaseException:
            stop.set()
            raise
        finally:
            conn.close()

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(worker, range(4)))
    check(set(index) == set(paths))
    guard()
    print(
        project,
        count,
        len(sources),
        total,
        t.put(root, "index.json", encode(index)),
        flush=True,
    )
