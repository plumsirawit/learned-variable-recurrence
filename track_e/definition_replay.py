"""Original-module checks for detached source-only declarations, never proof targets."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json, lzma, time
from pathlib import Path
from . import breadth_audit, extended_command as cmd, geometry_grants as grants, transport as t
from .digest_offer import check, pin, encode
from .project_export import native_grant
from .evidence_join import AXIOMS

HARNESS = Path(__file__).with_name("Definition436.lean")
ENGINE = "ab22357eb1c9ed20bc38242697303f5d13065fa911273b12792938cadc867dfb"
REGISTER = "ccba1b903957a14f55a8c0b0663b364743d1efca81b905e8f6b895896a7e9281"
PROJECT = "DifferentialGeometry"


def inputs(private, guard):
    raw = (HARNESS.parents[1] / "reports/track_e/extended76.json").read_bytes()
    check(pin(raw) == REGISTER)
    register = json.loads(raw)["source_only"]
    geo = grants.geo
    v, base, idx = geo.index(private, guard)
    tasks = defaultdict(dict)
    seen = set()
    for suffix, (packet, returned, count) in grants.SCOPES.items():
        audit = register[suffix]
        report = audit["report"]
        check(pin(encode(report)) == audit["pin"] and report["positive_return"] == returned)
        check(report["transport"] == packet and report["source_only"] and not report["uses"])
        check(report["roles"]["source"] == count and not report["training_authorization"])
        folder, _ = geo.b.release_wave.packet(private, packet, guard)
        orig, batch, extra, manifest, supplement = geo.offer(private, suffix)
        gdir = folder / batch.replace("e-screen-", "e-source-")
        grant_raw = t.read(gdir, "grant.json")
        check(
            pin(grant_raw) == report["grant"]
            and pin(t.read(gdir, "manifest.json")) == report["manifest"]
        )
        selected = {r["id"]: r for r in json.loads(grant_raw)["records"]}
        check(len(selected) == count and seen.isdisjoint(selected))
        seen.update(selected)
        folder, hashes = geo.b.release_wave.packet(private, orig, guard)
        check(
            hashes[batch + "/manifest.json"] == manifest
            and hashes[extra + "/manifest.json"] == supplement
        )
        root = folder / batch
        size = geo.OFFERS[suffix][2]
        stream = lzma.LZMADecompressor(memlimit=256 << 20)
        payload = stream.decompress(t.read(root, "evidence.json.xz"), max_length=size + 1)
        check(len(payload) == size and stream.eof and not stream.unused_data)
        check(
            pin(payload)
            == json.loads(t.read(root, "manifest.json"))["evidence_uncompressed_sha256"]
        )
        rows = json.loads(t.read(root, "screening.json"))["records"]
        rights = json.loads(t.read(root, "rights.json"))["records"]
        views = json.loads(t.read(folder / extra, "surface.json"))["records"]
        records = json.loads(payload)["records"]
        for row, r, view, x in zip(rows, rights, views, records, strict=True):
            key = row["id"]
            if key not in selected:
                continue
            guard()
            g = selected.pop(key)
            check(x["id"] == view["id"] == r["id"] == key and not g["uses"])
            check(
                g["role"] == "source_lm"
                and g["license"] == "Apache-2.0"
                and g["proof_id"] is None
            )
            for k, obj in (
                ("candidate_rights", r),
                ("evidence", x),
                ("source_review", x["review"]),
                ("screening_record", row),
                ("surface_record", view),
            ):
                check(pin(encode(obj)) == g[k])
            path = x["path"]
            src = x["review"]["source"]
            file = x["review"]["file"]
            check(src["origin"] == v["origin"] and src["revision"] == v["source_revision"])
            check(src["teacher"] is None and src["permission"] and file["attribution"])
            check(
                src["license"] == g["grant"] == idx["LICENSE"]
                and src["notice_sha256"] == idx["NOTICE"]
            )
            check(file["upstream_path"] == path and file["sha256"] == idx[path])
            geo.owner.notices(private, PROJECT, dict(src, project=PROJECT))
            raw = t.read(base, idx[path])
            rec = geo.old.project(row, r, x, raw, parsed=True)
            span = x["result"]["span"]
            rec["name_start"] = span["name_start"] - span["start"]
            geo.surface.project([rec], [x], dict(records=[view]), guard)
            first = rec["receipt"]
            check(pin(encode(first)) == g["original_check"] and set(first["axioms"]) <= AXIOMS)
            name = first["qualified"]
            check(
                name
                and not name.startswith("_private")
                and not any(a.isspace() or a == "\x00" for a in name)
            )
            check(name not in tasks[path])
            tasks[path][name] = dict(
                id=key,
                group=suffix,
                source=row["source_id"],
                receipt=g["evidence"],
                spans=[
                    span["start"],
                    span["name_start"],
                    span["name_end"],
                    *view["ranges"]["assignment"],
                    span["stop"],
                ],
                structural=row["structural"],
                axioms=sorted(first["axioms"]),
                text=rec["text"],
            )
        check(not selected)
    return base, idx, tasks


def compare(data, mode, tasks):
    check(mode in ("source", "owner"))
    found = {}
    for raw in data.splitlines():
        if not raw.startswith(b"DEFINED "):
            continue
        name, spans, ty, val, axioms = json.loads(raw[8:])
        check(name in tasks and name not in found)
        row = tasks[name]
        check(spans == (row["spans"] if mode == "source" else []))
        check(sorted(axioms) == row["axioms"] and set(axioms) <= AXIOMS)
        check(
            row["structural"]["type"] == pin(encode(ty))
            and row["structural"]["value"] == pin(encode(val))
        )
        found[name] = row["id"]
    check(data.endswith(b"COMPLETE\n"))
    return sorted(found.values())


def run(private, guard, mode, seconds=400):
    check(mode in ("source", "owner") and 0 < seconds <= 440)
    deadline = time.monotonic() + seconds
    check(pin(HARNESS.read_bytes()) == ENGINE)
    root, built, info, origin = breadth_audit.library(private, guard)
    base, idx, groups = inputs(private, guard)
    check(base == origin)
    native = {}
    notice = t.read(base, idx["NOTICE"]).decode()

    def eligibility(path):
        if path not in native:
            h = idx[path]
            raw = t.read(base, h)
            check(pin(raw) == h == built[path]["source"])
            native[path] = dict(
                source=h, eligible=native_grant(PROJECT, path, raw.decode(), notice)
            )
        return native[path]["eligible"]

    engine = pin(
        encode(
            [
                ENGINE,
                REGISTER,
                info["verified"],
                pin(Path(__file__).read_bytes()),
                pin(Path(cmd.__file__).read_bytes()),
                mode,
            ]
        )
    )
    folder = t.directory(private, "definition-checks-" + engine)

    def one(path):
        guard()
        tasks = groups[path]
        if path not in built:
            return dict(status="build", ok=[])
        raw = t.read(base, idx[path])
        check(pin(raw) == idx[path] == built[path]["source"])
        if mode == "source":
            stops = {r["spans"][-1]: name for name, r in tasks.items()}
            check(len(stops) == len(tasks))
            request = (
                "\n".join(f"{k} {v}" for k, v in sorted(stops.items())).encode()
                + b"\0"
                + raw[: max(stops)]
            )
        else:
            request = "\n".join(sorted(tasks)).encode()
        key = pin(encode([path, idx[path], pin(request), pin(encode(tasks))])) + ".json"
        if (folder / key).exists():
            rec = json.loads(t.read(folder, key))
            check(rec["request"] == pin(request) and rec["source"] == idx[path])
            data = t.read(folder, rec["output"])
            check(pin(data) == rec["output"])
        else:
            args = cmd.command(private, root / "library", PROJECT, path)
            args[args.index(str(cmd.HARNESS))] = str(HARNESS)
            args.insert(-1, mode)
            result = cmd.rr.call(args, request)
            guard()
            if result is None:
                return dict(status="timeout", ok=[])
            if result.returncode or result.stderr or not result.stdout.endswith(b"COMPLETE\n"):
                diag = encode(
                    dict(
                        code=result.returncode, out=pin(result.stdout), err=pin(result.stderr)
                    )
                )
                return dict(
                    status="compiler", ok=[], diagnostic=t.put(folder, pin(diag), diag)
                )
            data = result.stdout
            t.put(folder, pin(data), data)
        ok = compare(data, mode, tasks)
        deps = []
        if mode == "owner":
            (imports,) = [
                json.loads(line[8:])
                for line in data.splitlines()
                if line.startswith(b"IMPORTS ")
            ]
            deps = sorted(
                x.replace(".", "/") + ".lean" for x in imports if x.startswith(PROJECT + ".")
            )
            check(path in deps and set(deps) <= built.keys())
            check(
                not set(x.split(".")[0] for x in imports).intersection(
                    grants.geo.owner.SUPPLEMENT
                )
            )
            if not all(eligibility(dep) for dep in deps):
                return dict(status="dependency", ok=[])
        doc = dict(
            status="ok" if len(ok) == len(tasks) else "partial",
            ok=ok,
            request=pin(request),
            source=idx[path],
            output=pin(data),
            native=deps,
        )
        t.put(folder, key, encode(doc))
        return doc

    paths = sorted(groups)
    print(mode, len(paths), sum(map(len, groups.values())), flush=True)
    first = one(paths[0])
    print("first", first["status"], len(first["ok"]), flush=True)
    check(first["status"] == "ok")
    results = {paths[0]: first}
    with ThreadPoolExecutor(6) as pool:
        for start in range(1, len(paths), 6):
            guard()
            if time.monotonic() >= deadline:
                return None
            batch = paths[start : start + 6]
            results.update(zip(batch, pool.map(one, batch), strict=True))
    guard()
    doc = encode(dict(results=results, native=native))
    digest = t.put(folder, pin(doc) + ".json", doc)
    report = dict(
        mode=mode,
        engine=engine,
        library=info["verified"],
        receipt=digest,
        modules=len(native),
        files=dict(Counter(d["status"] for d in results.values())),
        matched=sum(len(v["ok"]) for v in results.values()),
        uses=[],
        training_authorization=False,
        release=False,
        admitted=0,
    )
    print(report, t.put(private, "checked77-" + mode + ".json", encode(report)), flush=True)
    return report
