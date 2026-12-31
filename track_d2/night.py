"""Bounded read-only access to the GREEN training snapshot for 21 December."""

import datetime as dt
import json
import os
from pathlib import Path
import shutil
import time

from .corpus import sha
from .e_review import reviewed
from .f2_data import evidence, formal
from .f2_scan import F, read
from .frontier import MANIFEST, inputs, digest
from .guard import ROOT, check
from .replay import runtime

BASE = ROOT / "release-1"
OUT = ROOT / "night21"
END = dt.datetime.fromisoformat("2026-12-22T00:00:00+01:00").timestamp()


def active():
    check()
    if time.time() >= END - 180 or (ROOT / "REVOKED").exists() or (OUT / "STOP").exists():
        raise RuntimeError("activity stopped")
    if shutil.disk_usage(ROOT).free < 150 * 2**30:
        raise RuntimeError("disk reserve")
    if OUT.stat().st_uid != os.getuid() or OUT.stat().st_mode & 0o077:
        raise RuntimeError("private store")


def approved(roles):
    active()
    runtime()
    if not roles or set(roles) - {"dense", "sft"}:
        raise ValueError("role")
    for group in roles:
        reviewed(BASE, "supervision" if group == "sft" else "pretraining")
    parents = json.loads((BASE / "direct-parents.json").read_bytes())
    notices = json.loads((BASE / "direct-notices.json").read_bytes())
    with (BASE / "direct.jsonl").open() as fp:
        targets = {
            uid: x + y
            for k, uid, x, y in map(json.loads, fp)
            if k in ("whole", "source") and parents[uid]["role"] in roles
        }
    if len(targets) != sum({"dense": 30873, "sft": 14791}[r] for r in roles):
        raise ValueError("coverage drift")
    selected = {parents[u]["path"] for u in targets}
    pins = inputs(MANIFEST)
    for j, (path, oid, _) in enumerate(pins):
        if path not in selected:
            continue
        active()
        doc = read(F / "input" / f"{j:04}.json", pins)
        notice = notices[path]
        if (
            notice["decision"] != "GREEN"
            or digest(doc["raw"]) != notice["source_sha256"]
            or oid != notice["oid"]
            or doc["group"] not in roles
        ):
            raise ValueError("unapproved document")
        rows = []
        for r in doc["decls"]:
            uid = r["id"]
            if uid not in targets:
                continue
            t = targets.pop(uid)
            if (
                parents[uid]["path"] != path
                or parents[uid]["oid"] != oid
                or t != r["head"] + r["body"]
                or digest(t) != uid
                or not formal(t)
            ):
                raise ValueError("source substitution")
            rows.append({k: r[k] for k in ("id", "head", "body", "name", "line")})
        yield j, doc["raw"], rows
    if targets:
        raise ValueError("missing parent")


def binding():
    return dict(
        source=evidence("rights")["direct"],
        lineage=sha(BASE / "lineage.json"),
        inputs=sha(BASE / "direct.jsonl"),
        implementation=sha(Path(__file__)),
    )
