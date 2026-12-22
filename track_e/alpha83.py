"""AlphaCentauri pilot source recovery only. No import, compilation or admission."""

import json
import re
from . import foundation_expansion as f, transport as t
from .digest_offer import pin, encode, check

DELIVERIES = "e54ec525dc6797e931be8e64455ba64dbaabd6b1e858203e9f1cb9ad0a96f294"
PACKET = "b0b87b5c6e6d68733e01e97962f517cbe6052e87ba3141047105d10cbe807b9a"
ORIGIN = "FormalizedFormalLogic/AlphaCentauri"
REV = "639affd056abde0ec92b786abed50df1fcb1c377"


def sources(private, guard):
    raw = (f.e.REPORTS / "deliveries83.json").read_bytes()
    check(pin(raw) == DELIVERIES)
    ((name, h),) = json.loads(raw)["deliveries"][PACKET]["manifests"].items()
    doc = f.e.b.read_inventory(
        private, guard, dict(packet=PACKET, manifests={name: dict(digest=h)}),
        "native-alphacentauri-437-inventory", 11110262,
    )
    (r,) = doc["records"]
    base, parent, *_ = f.inventory(private, guard)
    check(r["compiler"] == parent["compiler"] and r["project"] == "AlphaCentauri")
    check(doc["cache"]["revision"] == base["cache"]["revision"])
    check(base["cache"]["library_files"].items() <= doc["cache"]["library_files"].items())
    check(len(doc["cache"]["library_files"]) == 32825)
    check(r["source_license"] == pin(r["license_text"].encode()) == f.e.APACHE)
    check(r["origin"] == ORIGIN and r["source_revision"] == REV and not r["uses"])
    check(len(r["library_files"]) == 35001 and r["environment"]["source_revision"] == REV)
    check(not r["environment"]["uses"] and r["environment"]["training_authorization"] is False)
    paths = {"LICENSE": f.e.APACHE}
    for row in r["source_records"].values():
        path = row["path"]
        check(re.fullmatch(r"AlphaCentauri/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.lean", path))
        check(path not in paths and not row["uses"] and not row["signals"])
        paths[path] = row["sha256"]
    check(len(paths) == 43 and len(r["source_scope"]) == 27)
    for item in r["source_scope"].values():
        check(paths[item["upstream_path"]] == item["sha256"])
    check(set(r["source_docs"]) == {"AGENTS.md", "README.md", "references.yml"})
    for path, record in r["source_docs"].items():
        check(pin(record["text"].encode()) == record["sha256"])
        paths[path] = record["sha256"]
    return r, paths


def recover(private, guard):
    r, paths = sources(private, guard)
    # The two sidecar fields remain unset until the separate environment audit.
    inventory = dict(r, environment=dict(library=pin(encode(r["library_files"]))))
    report = f.e.c.recover_one(private, guard, (inventory, paths, None, {}, None, None), "alpha83-")
    return t.put(private, "alpha83.json", encode(report))
