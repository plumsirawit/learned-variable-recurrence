"""Intersect frozen validation requests with previously returned role grants in private."""

import json
from . import h9_link as h, link88 as prior, project_owner, transport as t
from .digest_offer import pin, check, validate, encode


def eligible(private, guard, ids, formal):
    raw = (h.hg.REPORT / "grant_reuse1.json").read_bytes()
    check(pin(raw) == h.BINDINGS)
    grants = json.loads(raw)
    raw = (h.hg.REPORT / "screening_reuse1.json").read_bytes()
    check(pin(raw) == grants["register"] == h.hg.REGISTER)
    reg = json.loads(raw)
    check(grants["producer"] == h.hg.PRODUCER and not grants["uses"])
    selected = {}
    covered = set()
    for i, spec in enumerate(prior.SCOPES):
        guard()
        label, n, slot, register, packet, grant, producer = spec
        original = h.cg.verify(private, guard, spec)
        check(pin(encode(original)) == prior.PREFLIGHT[i])
        raw = (h.hg.REPORT / f"screening{n}.json").read_bytes()
        check(pin(raw) == register)
        entry = json.loads(raw)[label]
        folder, pins = h.w.packet(private, packet, guard)
        name = f"e-evidence-20261222-{label}-01"
        (cohort,) = h.ej.archive(
            folder / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1
        )
        rows = [q for q in cohort["strict"] if q["example_id"] in ids]
        if not rows:
            continue
        batch = folder / cohort["batch"]
        records = {
            r["handle"]: r
            for r in validate(entry["offer"], t.read(batch, "screen.jsonl.gz"))
        }
        one = h.screen_subset.load(
            batch, private / "screening2" / f"additional{slot}.json", entry
        )
        item = reg["offers"][label]
        check(
            item["parent"] == entry["comparison"]
            and item["manifest"] == entry["manifest"]
        )
        path = private / "screening-reuse1" / (label + ".json")
        raw = t.read(path.parent, path.name)
        check(pin(raw) == item["subset"])
        two = h.screen_subset.load(
            batch,
            path,
            dict(
                entry,
                subset=item["subset"],
                comparison=reg["comparison"],
                retained=len(json.loads(raw)["rows"]),
            ),
        )
        check(one.keys().isdisjoint(two))
        project = "Nyll" if i == 3 else h.b.GEO
        origin, revision, *_ = h.src.PROJECTS[project]
        local = t.private(private / ("recovery87-" + revision))
        raw = t.read(local, "index.json")
        check(pin(raw) == h.b.INDEX[project])
        idx = json.loads(raw)
        for review in cohort["source_reviews"].values():
            check(not review["uses"] and review["teacher"] is None)
            deps = review["dependency_notices"]
            check(pin(encode(deps)) == project_owner.ea.DEPS)
            for dep in deps.values():
                check(not dep["uses"] and dep["license"] in ("Apache-2.0", "MIT"))
                check(
                    pin(t.read(private / "econ_sources", dep["notice"]))
                    == dep["notice"]
                )
        for q in rows:
            check(q["example_id"] not in covered)
            covered.add(q["example_id"])
        for suffix, positive, packet, digests, subset, author in [
            ("01", one, grant, original["manifests"], entry["subset"], producer),
            (
                "02",
                two,
                h.hg.PACKETS[label],
                grants["manifests"][label],
                item["subset"],
                h.hg.PRODUCER,
            ),
        ]:
            guard()
            root, hashes = h.w.packet(private, packet, guard)
            rendered = []
            for q in rows:
                handle = q["evidence"]["handle"]
                if handle not in positive:
                    continue
                check(positive[handle] == pin(encode(q["evidence"])))
                rec = records[handle]
                file = cohort["source_reviews"][q["row"]["parent"]]["files"][
                    q["row"]["local_receipt"]["path"]
                ]
                if file["notice"]:
                    x, r, f = h.ej.match(q, rec, cohort)
                else:
                    x, r, f = h.geometry_match(q, rec, cohort, idx)
                check(
                    (r["origin"], r["revision"], r["project"])
                    == (origin, revision, project)
                )
                check(f["license"] == "Apache-2.0" and f["attribution"] and file == f)
                check(
                    idx["LICENSE"] == r["license"] == pin(t.read(local, idx["LICENSE"]))
                )
                if project == "Nyll":
                    check(
                        f["notice"]
                        and idx["NOTICE"]
                        == pin(t.read(local, idx["NOTICE"]))
                        == "639d0387cdd87947a0e49193c5806bd111b47b8e5c1bdfea6619e08f861c1c97"
                    )
                else:
                    check(
                        idx["NOTICE"]
                        == r["notice_sha256"]
                        == pin(r["original_notice"].encode())
                        == pin(t.read(local, idx["NOTICE"]))
                    )
                raw = t.read(local, f["sha256"])
                check(pin(raw) == idx[x["path"]] == f["sha256"])
                if h.ej.reconstruct(q, x, r, f, raw, []) != "lexical_pass":
                    continue
                view = h.original_offer.render(q, raw, x, r)
                ex = view[0]
                a, b = ex["input_lean"], ex["target_lean"]
                if not all(
                    formal(z) and h.original_offer.clean_checked_original(z, label)
                    for z in (a, b, a + b)
                ):
                    continue
                rendered.append((q, x, r, f, view))
            for kind, role in [
                ("source", "source_lm"),
                ("original", "proof_supervision"),
            ]:
                name = f"e-{kind}-{label}-20261222-{suffix}"
                digest = digests[role]
                check(hashes[name + "/manifest.json"] == digest)
                m = json.loads(t.read(root / name, "manifest.json"))
                check(
                    m["batch_id"] == name
                    and m["exclusion_digest"] == subset
                    and m["producer_commit"] == author
                )
                graph = json.loads(t.read(root, name + ".rights.json"))
                sources = h.original_offer._grants(
                    graph, m, cohort, digest, role, "Apache-2.0"
                )
                parser = json.loads(t.read(root, name + ".parser.json"))
                check(parser["manifest"] == digest and not parser["uses"])
                payload = []
                for q, x, r, f, view in rendered:
                    source = sources[q["source_id"]]
                    check(source["review"] == f and f["upstream_path"] == x["path"])
                    marker = parser["modules"][x["path"]]
                    check(marker["semantic_module"] == x["path"][:-5].replace("/", "."))
                    check(
                        pin(t.read(local, f["sha256"])[: marker["prefix_end"]])
                        == marker["prefix_sha256"]
                    )
                    payload.append(
                        h.source_lm.project(view) if kind == "source" else view
                    )
                h.source_lm.commitments(
                    root / (name + ".rows.json"),
                    hashes[name + ".rows.json"],
                    payload,
                    len(cohort["strict"]),
                )
            for q, x, r, f, view in rendered:
                key = q["example_id"]
                check(key not in selected)
                selected[key] = dict(
                    project=project,
                    path=x["path"],
                    view=view,
                    source=h.source_lm.project(view),
                    packet=packet,
                    roles=digests,
                    subset=subset,
                )
        print("scope", i, flush=True)
    check(covered == ids)
    return selected


def dependencies(private, guard, owners, builds):
    from pathlib import Path
    from . import rights88 as rights, supplements as sup, project_export as old

    geometry = rights.read(private, guard)
    check(
        sup.classfield(private, guard)
        == json.loads((sup.ROOT / "classfield37_verified.json").read_bytes())
    )
    cf = sup.supplement(
        private, guard, sup.JOIN, "classfield-native-rights-join", "join.json.xz"
    )
    records = {v["path"]: v for v in cf["records"]}
    result = {}
    for project, build in builds.items():
        root = t.private(private / ("joint-" + build["key"]))
        raw = t.read(root, "inventory.json")
        check(pin(raw) == build["inventory"])
        built = json.loads(raw)
        base = private / ("recovery87-" + h.src.PROJECTS[project][1])
        raw = t.read(base, "index.json")
        check(pin(raw) == h.b.INDEX[project])
        idx = json.loads(raw)
        notice = t.read(base, idx["NOTICE"])
        license = t.read(base, idx["LICENSE"])
        check(
            pin(license) == idx["LICENSE"]
            and pin(notice) == idx["NOTICE"]
            and b"Apache License" in license
        )
        if project == "Nyll":
            check(pin(notice) == cf["root_notice"])
        else:
            check(
                pin(notice) == geometry["notice"]
                and pin(license) == geometry["license"]
            )
        for path, item in owners.items():
            if not path.startswith(project + "/"):
                continue
            check(path in item["native"] and set(item["native"]) <= built.keys())
            ok = True
            for p in item["native"]:
                guard()
                src = t.read(base, idx[p])
                check(pin(src) == idx[p] == built[p]["source"])
                target = Path(p).with_suffix(".olean")
                compiled = built[p]["files"][target.name]
                check(
                    pin(t.read(root / "library" / target.parent, target.name))
                    == compiled
                )
                if project == "Nyll":
                    rec = records.get(p)
                    if (
                        not rec
                        or rec["existing_holds"]
                        or rec["source_sha256"] != idx[p]
                        or not old.native_grant(
                            project, p, src.decode(), notice.decode()
                        )
                    ):
                        ok = False
                else:
                    row = geometry["results"][p[:-5].replace("/", ".")]
                    state, _ = rights.match(p, src, row, idx[p], compiled)
                    ok &= state in ("explicit", "supplement", "inherited")
            result[path] = ok
    check(result.keys() == owners.keys())
    return result
