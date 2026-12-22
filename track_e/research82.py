"""Pinned MathResearch breadth inventory and incremental original source checks."""

import json
from pathlib import Path
import time

from . import axel_build as build, axel_replay, axel_review, math_research as old
from . import expansion as e, transport as t
from .digest_offer import check, pin, encode

REGISTER = "33bbe8113442cf04b51f167d78e8a197c07278700e2937949e5ec6ee6632cca4"
PACKET = "7952562bc276f924bb157ce66143c7cb9c70bae9c82c2f7f7bf35ee403c90716"
PROJECT = "MathResearch"


def inventory(private, guard):
    guard()
    raw = (e.REPORTS / "deliveries82.json").read_bytes()
    check(pin(raw) == REGISTER)
    ((name, digest),) = json.loads(raw)["deliveries"][PACKET]["manifests"].items()
    doc = e.b.read_inventory(
        private, guard, dict(packet=PACKET, manifests={name: dict(digest=digest)}),
        "native-429-cache-inventory", 34515446,
    )
    (r,) = doc["records"]
    old_doc = e.inventory(private, guard, "wide")
    prior, index, diff, _ = e.inspect(old_doc, "wide", PROJECT)
    check(doc["cache"] == old_doc["cache"] and r["project"] == PROJECT)
    check(r["configuration"] == prior["configuration"] and r["source_license"] == e.c.MIT)
    lib = e.c.common(r, prior["origin"], prior["source_revision"], e.c.RELEASE)
    deps = {k.removeprefix(".lake/packages/mathlib/"): v
            for k, v in lib.items() if k.startswith(".lake/packages/")}
    delta = e.c.sidecars(doc["cache"]["library_files"], deps, diff)
    paths = {"LICENSE": e.c.MIT}
    for row in r["source_records"].values():
        name = row["path"]
        key = e.source_path(name, False)
        check(name not in paths and e.b.src.prior.PREFIX + key[:-5] + ".olean" in lib)
        check(row["root_candidate"] and not any(
            row[k] for k in ("protected_signal", "restriction", "unsafe", "provenance", "uses")
        ))
        paths[name] = row["sha256"]
    check(len(paths) - 1 == r["environment"]["native_oleans"] == 3994)
    check(index.items() <= paths.items())
    for key, row in r["source_scope"].items():
        name = row["upstream_path"]
        check(e.source_path(name, False) == key and paths[name] == row["sha256"])
    base = t.private(private / ("original78-" + r["source_revision"]))
    check(t.read(base, "index-wide.json") == encode(index))
    return r, paths, base, index, diff, delta


def recover(private, guard):
    job = inventory(private, guard)
    report = e.c.recover_one(private, guard, job, "original78-", "-breadth")
    return t.put(private, "audit82-breadth.json", encode(report))
