"""Frozen local runner comparison, separate from the joint E-Fast trial."""

from collections import defaultdict
from pathlib import Path
import json
from . import replay88 as r, transport as t
from .digest_offer import pin, check, encode


def freeze(private, guard):
    base = t.directory(private, "fast23")
    plan = []
    for project, indices in sorted(r.GROUPS.items()):
        guard()
        # Source cohorts only. Do not read screening returns or replay outcomes.
        inputs = r.prepare87.manifest()["inputs"][project]
        token = inputs["plan"]["token"]
        root = t.private(private / ("verified87-" + token))
        coverage = (r.audit.rec.ROOT / "coverage87.json").read_bytes()
        check(pin(coverage) == r.rights88.COVERAGE)
        (receipt,) = json.loads(coverage)["builds"][
            "g" if project == r.audit.GEO else "n"
        ]["reports"]
        raw = t.read(root, "progress-" + receipt["report"] + ".json")
        check(pin(raw) == receipt["report"])
        inv = t.read(root, "inventory.json")
        check(pin(inv) == json.loads(raw)["verified"])
        built = json.loads(inv)
        origin = t.private(private / ("recovery87-" + inputs["revision"]))
        rows = defaultdict(list)
        for i in indices:
            label, _, _, _, packet, _, _ = r.link.SCOPES[i]
            folder, hashes = r.link.w.packet(private, packet, guard)
            name = f"e-evidence-20261222-{label}-01"
            (c,) = r.link.ej.archive(
                folder / name, hashes[name + "/manifest.json"], "crosswalk.json.xz", 1
            )
            for q in c["strict"]:
                x = q["row"]["local_receipt"]
                p = x["path"]
                if p in built:
                    rows[p].append((q, x))
        groups = []
        for path, items in rows.items():
            guard()
            length = max(x["offsets"][-1] for _, x in items)
            groups.append((length, pin(encode(["efast23", project, path])), path))
        groups.sort()
        n = len(groups) // 4
        check(n >= 3)
        for stratum, group in (("short", groups[:n]), ("long", groups[-n:])):
            for order, (length, _, path) in enumerate(
                sorted(group, key=lambda v: v[1])[:3]
            ):
                source = built[path]["source"]
                raw = t.read(origin, source)
                check(pin(raw) == source)
                wanted = r.rr.targets(raw, rows[path])
                item = dict(
                    project=project,
                    token=token,
                    inventory=pin(inv),
                    path=path,
                    source=source,
                    role="dev" if order == 0 else "validation",
                    stratum=stratum,
                    length=length,
                    attempts=len(rows[path]),
                    wanted=list(wanted.values()),
                )
                plan.append(item)
    check(len(plan) == len({(v["project"], v["path"]) for v in plan}) == 12)
    digest = t.put(base, "modules.json", encode(plan))
    return dict(
        plan=digest,
        planner=pin(Path(__file__).read_bytes()),
        harness=r.original.HARNESS_DIGEST,
        cohorts=[
            dict(
                source=p,
                split=s,
                modules=len(group),
                attempts=sum(v["attempts"] for v in group),
                requests=sum(len(v["wanted"]) for v in group),
                prefix_bytes=sorted(v["length"] for v in group),
            )
            for p in sorted(r.GROUPS)
            for s in ("dev", "validation")
            for group in [[v for v in plan if v["project"] == p and v["role"] == s]]
        ],
        admitted=0,
        uses=[],
    )
