"""Candidate-only evidence checks for the reviewed pinned draft cohorts. No student output."""

from collections import Counter
from functools import lru_cache
import json
import lzma
from pathlib import Path
import re
import subprocess as sp

from . import digest_offer as wire, screen_subset
from .admission import screened
from .digest_offer import check, encode, pin

MANIFEST = "08715e2f72aae94ff582b66cb42964c196a425f58cff20371b0a5b9bf454a78f"
SECOND = "708785d0d251a5b9982cdb01f6502aa69ba5f67dd4508886a07dc241d8c27a1e"
FRONTIER = "68bfe91ffb37a8c62cf0b7beef5efc77f95815118524fc8979f1e08c36e1a8cc"
SLOTS = {
    "init": "init",
    "range": "range",
    "fields": "additional0",
    "stdmap": "additional1",
    "affine": "additional2",
    "longstd": "additional3",
    "longmore": "additional4",
    "volume": "additional5",
    "replaycore": "additional7",
    "replaypartial": "additional8",
}
AXIOMS = {"Classical.choice", "propext", "Quot.sound"}


def digest(x):
    return pin(encode(x))


def identity(kind, x):
    return kind + "-v1-" + digest(x)


def archive(directory, expected, name, n):
    m = (directory / "manifest.json").read_bytes()
    check(pin(m) == expected)
    m = json.loads(m)
    check(
        isinstance(m, dict) and m.get("training_authorization") is False and m.get("uses") == []
    )
    check("training_autparation" not in m)
    (f,) = m["files"]
    check(f["path"] == name)
    raw = (directory / name).read_bytes()
    check(pin(raw) == f["sha256"] and len(raw) == f["bytes"])
    stream = lzma.LZMADecompressor(memlimit=512 << 20)
    data = stream.decompress(raw, max_length=f["uncompressed_bytes"] + 1)
    check(
        stream.eof
        and not stream.unused_data
        and len(data) == f["uncompressed_bytes"]
        and pin(data) == f["uncompressed_sha256"]
    )
    d = wire.parse(data.removesuffix(b"\n"))
    check(d["uses"] == [] and d["schema"] == m["schema"] == "track-e/evidence-1")
    check(len(d["cohorts"]) == n)
    for r, c in zip(m["cohorts"], d["cohorts"], strict=True):
        check(
            c["uses"] == []
            and all(c[k] == r[k] for k in ["batch", "rights", "projection", "staging", "draft"])
        )
        check(len(c["strict"]) == r["strict"] and len(c["context_only"]) == r["context_only"])
    return d["cohorts"]


def receipt(q):
    return digest(receipt_object(q))


def receipt_object(q):
    ev = q["evidence"]
    row = q["row"]
    return dict(
        example_id=q["example_id"],
        handle=ev["handle"],
        binding=digest(ev),
        row=digest(row),
        syntax=row["syntax"],
        source=q["source_id"],
        role=ev["role"],
        checks=row["local_receipt"]["evidence"],
        compiled=row["compiled_keys"],
        dependencies=ev["dependencies"],
        uses=[],
    )


def match(q, rec, c):
    return _match(q, rec, c, False)


def match_released(q, rec, c, *, libraries=None):
    """Screening evidence only. Original Apache intake never uses this path."""
    return _match(q, rec, c, True, libraries)


def _match(q, rec, c, released, libraries=None, *, geometry_root=None):
    ev = q["evidence"]
    row = q["row"]
    x = row["local_receipt"]
    s = row["syntax"]
    k = row["compiled_keys"]
    r = c["source_reviews"][row["parent"]]
    p = x["path"]
    file = r["files"][p]
    check(
        ev["handle"] == rec["handle"]
        and digest(ev) == rec["binding"]
        and ev["family"] == rec["family"]
    )
    check(ev["role"] == rec["role"] == "proof_supervision" and row["role"] == "strict")
    check(
        ev["member"] == digest(row)
        and ev["source"] == digest(r)
        and ev["rights"]
        == rec["source_review"]
        == digest([r["license"], file, r["permission"], r["teacher"]])
    )
    check(
        ev["software"] == digest(c["software"])
        and ev["parent"] == row["parent"]
        and ev["context"] == x["prefix"]
    )
    check(ev["dependencies"] == digest([x["refs"], x["proof"], x["axioms"]]))
    check(rec["dependencies"] == sorted({digest(n) for n in x["refs"] + x["proof"]}))
    check(
        rec["origins"]
        == [digest([r["origin"], x["revision"], p]), digest([x["revision"], p, x["offsets"]])]
    )
    check(ev["type_key"] == digest(["type", c["staging"], rec["structural"]]))
    check(ev["family"] == digest(["exact-class", c["staging"], rec["structural"]]))
    check(
        ev["features"]
        == digest(
            dict(
                statement=rec["surface"],
                structural=rec["structural"],
                windows=rec["windows"],
                subtrees=rec["subtrees"],
            )
        )
    )
    check(ev["staging"] == c["staging"] and receipt(q) == q["receipt_sha256"])
    check(digest(q["type"]) == k["tagged"] == rec["structural"] and k["local"] == x["normalized"])
    check(
        s["key"] == x["key"] == k["key"]
        and p in c["modules"]
        and digest(x["name"]) == rec["name_hash"]
    )
    check(
        x["revision"] == r["revision"]
        and x["environment"] == digest(r["environment"]) == rec["environment"]
    )
    check(all(obj["uses"] == [] for obj in (x, s, row, k, file)))
    check(x["stable"] and x["paired"] and x["compiled"] and set(x["axioms"]) <= AXIOMS)
    if geometry_root is not None:
        from .project_link import native_geometry
        check(not released)
        native_geometry(geometry_root, r, p, file)
    if released:
        from .released import validate_origin
        if libraries is None:
            validate_origin(r, p, file)
        else:
            validate_origin(r, p, file, libraries=libraries)
    else:
        check(
            file["license"] == "Apache-2.0"
            and file["review"] == "candidate"
            and (file["notice"] or geometry_root is not None)
            and r["teacher"] is None
        )
    check(
        r["modification"]
        and r["permission"]
        and pin(c["licenses"][r["license"]].encode()) == r["license"]
    )
    sid = identity(
        "source",
        dict(
            origin=r["origin"],
            revision=r["revision"],
            module=p,
            grant=r["license"],
            review=file,
            modification=r["modification"],
            teacher=r["teacher"],
            permission=r["permission"],
        ),
    )
    check(sid == q["source_id"])
    return x, r, file


@lru_cache(maxsize=128)
def read_source(path):
    return path.read_bytes()


def source_path(p, origin, roots, frontier):
    check(re.fullmatch(r"[a-zA-Z0-9_./']+", p) and ".." not in p)
    root = roots[origin]
    if origin == "leanprover/lean4":
        check(p.startswith(("src/Init/", "src/Std/Data/")))
        path = root / "src/lean" / p[4:]
    elif origin == "leanprover-community/batteries":
        path = root / "Batteries/Data" / (p.replace(".", "/") + ".lean")
    else:
        check(origin == "leanprover-community/mathlib4")
        if p not in frontier:
            return None
        path = root / p
    check(path.resolve().is_relative_to(root.resolve()))
    return path


def reconstruct(q, x, r, file, raw, observations):
    check(pin(raw) == file["sha256"] and raw.startswith(file["notice"].encode()))
    start, end = x["offsets"]
    s = q["row"]["syntax"]
    a, b = s["assignment"]
    check(
        s["statement"] == [start, a]
        and s["proof"] == [b, end]
        and 0 <= start < a < b < end <= len(raw)
    )
    check(
        raw[a:b] == b":="
        and pin(raw[:start]) == x["prefix"]
        and pin(raw[start:end]) == x["declaration"]
    )
    check(pin(raw[b:end]) == x["body"] and len(raw[b:end]) == x["body_bytes"])
    prompt, body = raw[start:b].decode(), raw[b:end].decode()
    env = identity("environment", r["environment"])
    pid = identity(
        "problem", dict(source=raw[:b].decode() + " by sorry", target=x["name"], environment=env)
    )
    proof = identity("proof", dict(problem=pid, term=body))
    eid = identity(
        "example",
        dict(
            kind="proof",
            family_id=q["evidence"]["family"],
            environment_id=env,
            input_lean=prompt,
            target_lean=body,
            problem_id=pid,
            proof_id=proof,
            context_sha256=x["prefix"],
            render_policy_id="original-declaration-byte-spans-v1",
        ),
    )
    check(eid == q["example_id"])
    original = (
        8
        if r["origin"].endswith("batteries")
        else (
            1
            if r["origin"].endswith("mathlib4")
            else 4 if x["path"].startswith("src/Std/") else 2
        )
    )
    observations.append(
        (
            x["name"],
            prompt + body,
            len(prompt.encode()),
            digest(q["type"]),
            original,
            x["body_bytes"],
        )
    )
    if screened(prompt) and screened(body):
        return "lexical_pass"
    raw_text = prompt + body
    for kind, pattern in [
        ("comment", r"--|/-|-/"),
        ("quote", r'["`]+'),
        ("hash", r"#"),
        ("pipe", r"\|>|<\||>\|"),
        ("ellipsis", r"…|⋯|\.\.\."),
    ]:
        if re.search(pattern, raw_text):
            return "hold_" + kind
    return "hold_other"


def probe(base, private, items):
    exe = private / "evidence_b/reparse2"
    check(
        pin(exe.read_bytes())
        == "07b43069b3e559391b1e3d6ade83ee29f7db57f5226d17741812474406bd192b"
    )
    bwrap = Path("/usr/bin/bwrap")
    check(
        pin(bwrap.read_bytes())
        == "e318903862396f96de3df57264e0158682b952fd3fb53ac23d876413e7b30f71"
    )
    libs = (base / "ready/lean.path").read_text().strip()
    args = [
        "/usr/bin/prlimit",
        "--cpu=120",
        "--core=0",
        "--as=34359738368",
        "--",
        str(bwrap),
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        "--cap-drop",
        "ALL",
    ]
    for p in ["/lib", "/lib64", *libs.split(":")]:
        if Path(p).is_dir():
            args.extend(["--ro-bind", p, p])
    args += [
        "--ro-bind",
        str(exe),
        "/check",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--remount-ro",
        "/",
        "--setenv",
        "LEAN_NUM_THREADS",
        "2",
        "--setenv",
        "LEAN_SYSROOT",
        str(base / "lean-4.37.0-rc2-linux"),
        "--setenv",
        "LEAN_PATH",
        libs,
        "--",
        "/check",
    ]
    controls = [
        ["True", "theorem sample : True := by trivial", len("theorem sample : True :=")],
        ["True", "theorem sample : True := by trivial", 3],
    ]
    data = b"".join(encode(x) + b"\n" for x in controls + [q[:3] for _, _, q in items])
    proc = sp.run(args, input=data, capture_output=True, timeout=165)
    check(proc.returncode == 0 and not proc.stderr)
    responses = proc.stdout.splitlines()
    check([json.loads(x)[0] for x in responses[:2]] == [15, 0])
    stats = Counter()
    for (label, status, (_, _, _, expected, profile, size)), result in zip(
        items, responses[2:], strict=True
    ):
        boundary, ty = json.loads(result)
        ok = digest(ty) == expected
        stats["type_matches"] += int(ok)
        stats["boundary_matches"] += int(bool(boundary))
        stats["combined"] += int(bool(boundary & 1))
        stats["source_profile"] += int(bool(boundary & profile))
        stats["unresolved"] += int(not boundary)
        if ok and boundary and status == "lexical_pass":
            stats["lexical_and_boundary"] += 1
            stats["eligible_draft_bytes"] += size
        if ok and boundary:
            stats[label + "_" + status] += 1
    return stats


def run(private, candidate, base, manifest, drafts=None):
    report = Path(__file__).resolve().parents[1] / "reports/track_e"
    register = (report / "screening2.json").read_bytes()
    check(
        pin(register)
        == json.loads((report / "lineage.json").read_bytes())["screened_offers"]["sha256"]
    )
    check(pin(manifest.read_bytes()) == FRONTIER)
    frontier = {p for p, _, _ in json.loads(manifest.read_bytes())["inputs"]}
    math = base / "ready/runtime"
    roots = {
        "leanprover/lean4": base / "lean-4.37.0-rc2-linux",
        "leanprover-community/mathlib4": math,
        "leanprover-community/batteries": math / ".lake/packages/batteries",
    }
    registry = json.loads(register)
    result = {}
    items = []
    for c in [
        *archive(private / "evidence_a", MANIFEST, "crosswalk.json.xz", 3),
        *archive(private / "evidence_b", SECOND, "crosswalk2.json.xz", 2),
        *archive(
            private / "evidence_c",
            "1ab22c0fd777d167efcdaa884a7ad65e540e096e82b30043ae1d91cfa5efdd46",
            "crosswalk3.json.xz",
            1,
        ),
        *archive(
            private / "evidence_d",
            "d166d919fdf2fdd4fe3f5c6e1e605ccca59440fe9b20f40d00b83ce2a6e9cc5a",
            "crosswalk4.json.xz",
            1,
        ),
    ]:
        (label,) = [
            tag
            for tag in SLOTS
            if tag in registry and registry[tag]["offer"]["batch_id"] == c["batch"]
        ]
        check(label not in result)
        entry = registry[label]
        m = entry["offer"]
        check(m["staging_sha256"] == c["staging"] and m["projection_sha256"] == c["projection"])
        folder = candidate / label
        selection = screen_subset.load(
            folder, private / "screening2" / (SLOTS[label] + ".json"), entry
        )
        records = {
            r["handle"]: r for r in wire.validate(m, (folder / "screen.jsonl.gz").read_bytes())
        }
        counts = Counter()
        for ctx in c["context_only"]:
            row = records.pop(ctx["handle"])
            check(
                row["role"] == "context_only"
                and all(ctx[k] == row[k] for k in ("binding", "family", "role"))
            )
            counts["context"] += 1
        for q in c["strict"]:
            u = q["evidence"]["handle"]
            x, r, file = match(q, records.pop(u), c)
            check(m["source_revisions"][r["origin"]] == r["revision"])
            counts["bound"] += 1
            if u not in selection:
                continue
            check(pin(read_source(roots[r["origin"]] / "LICENSE")) == r["license"])
            path = source_path(x["path"], r["origin"], roots, frontier)
            if path is None:
                counts["outside_positive_frontier"] += 1
                continue
            observed = []
            ok = reconstruct(q, x, r, file, read_source(path), observed)
            if drafts is not None and label != "init":
                drafts.setdefault((label, path), []).append(q)
            items.append((label, ok, observed[0]))
            counts["reconstructed"] += 1
            counts[ok] += 1
            if ok == "lexical_pass":
                counts["proof_bytes"] += x["body_bytes"]
        check(not records)
        result[label] = counts
    if drafts is None:
        result["local"] = probe(base, private, items)
    return result


if __name__ == "__main__":
    import sys

    print(json.dumps(run(*map(Path, sys.argv[1:])), sort_keys=True))
