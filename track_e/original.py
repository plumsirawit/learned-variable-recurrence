"""Independent reconstruction and offline replay of conditional original proof offers."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
import json
import subprocess as sp
import os
import sys
import time
import re

from . import evidence_join as ej
from .digest_offer import check, encode, pin
from .evidence_join import digest

RESERVATION_STOP = datetime.fromisoformat("2027-01-01T00:00:00+01:00").timestamp() - 300
OFFER = "4a07a0c97677dc03a49fadce7967f86c9c0bed9793c438da5db6d94970923d96"
PARSER = "430550bac1f301aeaee67c41cde5ed236a2e806947bff86e3673d9edb540c6b8"
RIGHTS = "c4aab8105e6123fb8c3b5726c43e0abe11432241b0a1b3220c4ad0876221abaa"
REPLAY = "ab328e500d75bb125a0dbbc97957c33aa9e56a0d7c316ff1877b190931b20f8f"


def pinned(p, expected):
    raw = p.read_bytes()
    check(pin(raw) == expected)
    return json.loads(raw)


def profile(label):
    if label == "init":
        return dict(offer=OFFER, parser=PARSER, rights=RIGHTS)
    return json.loads(Path(__file__).with_name("followups.json").read_bytes())[label]


def directory(private, label):
    return private / ("original_a" if label == "init" else "original_" + label)


def originals(base, private, label="init"):
    check(
        label
        in (
            "init",
            "range",
            "longstd",
            "stdmap",
            "longmore",
            "volume",
            "replaycore",
            "replaypartial",
        )
    )
    folder = directory(private, label)
    pins = profile(label)
    m = pinned(folder / "manifest.json", pins["offer"])
    check(m["batch_id"] == f"e-original-{label}-20261221-01")
    parser = pinned(folder / (m["batch_id"] + ".parser.json"), pins["parser"])
    graph = pinned(folder / (m["batch_id"] + ".rights.json"), pins["rights"])
    check(graph["artifact_sha256"] == parser["manifest"] == pins["offer"])
    check(m["split_policy_id"] == "zahedi-screen-2-subset-v1" and m["kind"] == "pilot")
    check(parser["uses"] == [] and parser["profile"] == "strict-prefix-outer-declValSimple-v1")
    args = {
        **{
            key: (
                "evidence_f",
                "14e517f585bcc88d19237f57f05616d5111feabda0fa16fb1a6a0114e0bbade2",
                "crosswalk6.json.xz",
                2,
            )
            for key in ("replaycore", "replaypartial")
        },
        "longstd": (
            "evidence_c",
            "1ab22c0fd777d167efcdaa884a7ad65e540e096e82b30043ae1d91cfa5efdd46",
            "crosswalk3.json.xz",
            1,
        ),
        "volume": (
            "evidence_e",
            "975442aecf5df290de39d613674101d60f903e0b565f4e65a1c62706a4f0d17a",
            "crosswalk5.json.xz",
            1,
        ),
        "longmore": (
            "evidence_d",
            "d166d919fdf2fdd4fe3f5c6e1e605ccca59440fe9b20f40d00b83ce2a6e9cc5a",
            "crosswalk4.json.xz",
            1,
        ),
        "stdmap": ("evidence_b", ej.SECOND, "crosswalk2.json.xz", 2),
    }
    folder, pin0, name, n = args.get(label, ("evidence_a", ej.MANIFEST, "crosswalk.json.xz", 3))
    (cohort,) = [
        c for c in ej.archive(private / folder, pin0, name, n) if c["batch"] == parser["screening"]
    ]
    roots = {
        "leanprover/lean4": base / "lean-4.37.0-rc2-linux",
        "leanprover-community/batteries": base / "ready/runtime/.lake/packages/batteries",
    }
    jobs = defaultdict(list)
    for q in cohort["strict"]:
        row = q["row"]
        src = cohort["source_reviews"][row["parent"]]
        x = row["local_receipt"]
        p = x["path"]
        check(src["origin"] in roots)
        jobs[p].append(q)
    check(set(jobs) == set(parser["modules"]) and len(jobs) > 0)
    for p, rows in jobs.items():
        rows.sort(key=lambda q: q["row"]["syntax"]["proof"][1])
        src = cohort["source_reviews"][rows[0]["row"]["parent"]]
        root = roots[src["origin"]]
        path = ej.source_path(p, src["origin"], roots, set())
        raw = path.read_bytes()
        ev = parser["modules"][p]
        spans = [q["row"]["syntax"] for q in rows]
        end = ev["prefix_end"]
        f = src["files"][p]
        check(pin(raw) == f["sha256"] and pin(raw[:end]) == ev["prefix_sha256"])
        check(raw.startswith(f["notice"].encode()) and f["license"] == "Apache-2.0")
        check(pin((root / "LICENSE").read_bytes()) == src["license"] and src["teacher"] is None)
        check(
            end == spans[-1]["proof"][1]
            and digest(spans) == ev["spans_sha256"]
            and len(rows) == ev["count"]
        )
        yield raw, rows, cohort, m, graph


def command(base, private):
    exe = private / "replay/replay"
    check(pin(exe.read_bytes()) == REPLAY)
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
    return args


def replay(base, private, dest, limit=None):
    jobs = list(originals(base, private))
    if limit:
        jobs = jobs[:limit]
    check_jobs(base, private, dest, jobs, dict(offer=OFFER, parser=PARSER))


def check_jobs(base, private, dest, jobs, pins):
    start = time.monotonic()
    cmd = command(base, private)
    from queue import SimpleQueue

    differences = SimpleQueue()
    dest.mkdir(mode=0o700)

    def one(job):
        raw, rows, _, _, _ = job
        raw = raw[: rows[-1]["row"]["syntax"]["proof"][1]]
        check(
            not any((p / "STOP").exists() for p in (base, private, base / "night21"))
            and time.time() < RESERVATION_STOP
        )
        wanted = {}
        for q in rows:
            x = q["row"]["local_receipt"]
            s = q["row"]["syntax"]
            start, a = s["statement"]
            header = raw[start:a].decode()
            match = re.match(
                r"^(?:@\[[^\n]*?\] +)?(?:public +)?(theorem) +([A-Za-z_][\w'?!]*)\s", header
            )
            if not match or match[2] != x["name"].split(".")[-1]:
                differences.put("header")
                continue
            pos = start + len(header[: match.start(1)].encode())
            span = [pos, *s["assignment"], *s["term"]]
            wanted[span[-1]] = (
                span,
                x["name"],
                digest(q["type"]),
                sorted(x["axioms"]),
                q["example_id"],
            )
        if not wanted:
            return ("header", [])
        req = "\n".join(f"{stop} {v[1]}" for stop, v in wanted.items())
        try:
            proc = sp.run(cmd, input=req.encode() + b"\x00" + raw, capture_output=True, timeout=150)
        except sp.TimeoutExpired:
            return ("timeout", [])
        if proc.returncode or proc.stderr or not proc.stdout.endswith(b"COMPLETE\n"):
            return ("isolation" if proc.stderr.startswith(b"bwrap:") else "compiler", [])
        ok = []
        for line in proc.stdout.splitlines():
            if not line.startswith(b"CHECKED "):
                continue
            span, name, ty, ax = json.loads(line[8:])
            target = wanted.pop(span[-1])
            if (span, name, digest(ty), sorted(ax)) == target[:4] and set(ax) <= ej.AXIOMS:
                ok.append(target[-1])
            else:
                differences.put("mismatch")
        for _ in wanted:
            differences.put("missing")
        return ("ok" if len(ok) == len(rows) else "partial", ok)

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(one, jobs))
    ids = sorted(v for _, values in results for v in values)
    check(len(ids) == len(set(ids)))
    receipt = dict(
        differences=Counter(differences.get() for _ in range(differences.qsize())),
        modules=Counter(k for k, _ in results),
        count=len(ids),
        ids=digest(ids),
        tool=REPLAY,
        **pins,
    )
    (dest / "ids.json").write_bytes(encode(ids))
    (dest / "receipt.json").write_bytes(encode(receipt))
    print(json.dumps(receipt), round(time.monotonic() - start, 2))


if __name__ == "__main__":
    os.umask(0o077)
    base, private = map(Path, sys.argv[1:3])
    replay(base, private, private / sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else None)
