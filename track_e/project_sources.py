"""Recover only source and notices for pinned, already built modules. No build scripts."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection, HTTPException
import json
from pathlib import Path
import re
from threading import Event, Lock
from time import monotonic

from . import project_inventories as pi, transport as t
from .digest_offer import pin, encode, check

PREFIX = ".lake/build/lib/lean/"
PROJECTS = {
    "MathFinLib": (
        "formal-applied-math/mathfinlib",
        "93491b7b6d0d2c5f4996d8c6b03c188d418cccfc",
        399,
    ),
    "DifferentialGeometry": (
        "qinz1yang/differential-geometry",
        "260d78bde1734eea2c25ed8b015c254d680f481f",
        322,
    ),
    "Nyll": (
        "n-yamaguchi-0729/ClassFieldTheory",
        "dd6dad148c10d51f94b4d1972d89a4fcaff89314",
        520,
    ),
}


def scope(private, guard, project):
    origin, rev, count = PROJECTS[project]
    outputs = {}
    sources = {}
    records = []
    for spec in pi.PACKETS:
        if project == "MathFinLib" and spec[0] == 21:
            continue
        for v in pi.load(private, guard, *spec)["records"]:
            if v["project"] != project:
                continue
            check(v["origin"] == origin and v["source_revision"] == rev)
            check(v["environment"]["library"] == pin(encode(v["library_files"])))
            for path, h in v["library_files"].items():
                if not path.startswith(PREFIX) or not path.endswith(".olean"):
                    continue
                path = path[len(PREFIX) : -6] + ".lean"
                check(
                    re.fullmatch(project + r"/[a-zA-Z0-9_/]+\.lean", path) and "//" not in path
                )
                if project == "DifferentialGeometry":
                    check(
                        path.split("/")[1] in {"Analysis", "Topology", "Geometry"}
                        and "External/" not in path
                    )
                check(outputs.setdefault(path, h) == h)
            for path, h in v["source_scope"].items():
                check(path in outputs and sources.setdefault(path, h) == h)
            records.append(v)
    check(len(outputs) == count)
    return records, outputs, sources


def recover(private, guard, project):
    origin, rev, count = PROJECTS[project]
    records, outputs, sources = scope(private, guard, project)
    v = records[0]
    root = t.directory(private, "upstream-" + rev)
    docs = {"LICENSE": v["source_license"]}
    if project != "MathFinLib":
        docs.update(
            {
                "NOTICE": v["source_notices"]["sha256"],
                "lakefile.toml": v["configuration"]["lakefile_sha256"],
            }
        )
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
                if (root / marker).exists():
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
