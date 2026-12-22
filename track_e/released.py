"""Audit positive, pinned release cohorts. No execution of received code or proof admission."""

from pathlib import Path
import json
import re
from . import digest_offer, evidence_join as ej, screen_subset, transport
from .digest_offer import pin, check

SOURCES = {
    "jamesyc/proofs": (
        "1d20ff7a90d31ef26fd354b6e46fea8178de0ed0",
        "66b58a09e7e68c8b9b1299be0dcb63f49be3a29066e2b94b7df6083fbf1a57c0",
        "4.37.0",
        "7b808df6098591a7f3ce1d473e7a6d55043683fc9fb35242db744ce871f25a43",
        "8ace68f13a4e75a6379035dc8cb6366221ca8c1d",
    ),
    "siqiliu-tsinghua/tautology": (
        "261012c7540673d59a4015371b7618b7573d43da",
        "03f22eab8d0a57c38d5072228f15101ca36cd57c62975e426771d576c5795b2f",
        "4.30.0",
        "4dad74141c2c119ca1aa626656be83b8e14238afba97271fd7bf1eb3f081b319",
        "d024af099ca4bf2c86f649261ebf59565dc8c622",
    ),
}
LIBS = {
    "BHPT": "300263c129588da6a4bd719777e70a7dd339a868581d1801dedd2d2799ffdd66",
    "ErdosPosa": "4fcc009fd0cd2459c1f3a1681f818a6c26ea0b344ae3e8d57f34864512494a13",
    "PivotGray": "7ffcfcc4d1b88881c351e291ca0fe30ee945e40297f55958c3a463f7993cf01f",
    "Tautology": "7deaecd46c9f44f12f5eba2c94a0b50bbcde77d38ea660314893dfa69b92d53a",
}
PACKETS = [
    (
        "753126fc9b8b9cdfe35e091e5c4505a0d4e5542d84f80ed31e6ebb32e89a5bfc",
        "1464ddf5fa8f680d304455b1e52732b4f0e126dbc223459df9d1184d328a760d",
        3,
    ),
    (
        "140cb5690f4bd10dbaac0f826c94f23257a81073ea011e2ba8d537c16415cd2f",
        "8b3439f8739479828e91ba464ddcbf89277694c2b095907b9d671878d4c2d755",
        3,
    ),
    (
        "6b37df71cebf5636766bbaddb4ea20f5de882f7797e9126f168df701399942cd",
        "d7a8a97e0192963dd17f1f9998dd7a9c2d35028d8e94e81a23477089df28a018",
        1,
    ),
]
REGISTERS = {
    13: "74b0dda035bd88e5539cd2eb576500bdcf3e212f552caa26b5df8dc4cae0bc45",
    14: "eebbbf81177d909255b55ccec9cd636c890b8f558d70567e45f2459f01176e78",
}


def validate_origin(r, path, f, *, libraries=LIBS):
    project = r["project"]
    check(project in libraries and r["origin"] in SOURCES)
    rev, grant, version, release, commit = SOURCES[r["origin"]]
    standalone = project == "Tautology"
    check(standalone == (r["origin"] == "siqiliu-tsinghua/tautology"))
    tool, build = r["environment"]
    check(
        tool["release"] == release
        and tool["version"]
        == f"Lean (version {version}, x86_64-unknown-linux-gnu, commit {commit}, Release)"
    )
    check(tool["uses"] == build["uses"] == r["uses"] == [] and r["teacher"] is None)
    check(build["library"] == libraries[project] and build.get("project", "Tautology") == project)
    check(r["revision"] == rev and r["license"] == grant and f["license"] == "MIT")
    check(
        f["notice"] == "" and f["review"] == "candidate" and f["attribution"] and f["uses"] == []
    )
    base = "Pivot" if project == "PivotGray" else project
    check(re.fullmatch(base + r"(?:/[a-zA-Z0-9_]+)*\.lean", path))
    check(f["upstream_path"] == (path if standalone else project + "/" + path))
    check(digest_offer.digest(f["sha256"]))


def positives(private, guard):
    for q, x, r, f, _, _ in linked(private, guard):
        yield q, x, r, f


def linked(private, guard):
    guard()
    reports = Path(__file__).resolve().parents[1] / "reports/track_e"
    registers = {}
    for i, h in REGISTERS.items():
        raw = (reports / f"screening{i}.json").read_bytes()
        check(pin(raw) == h)
        registers.update(json.loads(raw))
    slot = 49
    for packet, expected, n in PACKETS:
        folder = transport.private(private / "direct22" / "quarantine" / packet)
        (evidence,) = folder.glob("e-evidence-*")
        cohorts = ej.archive(evidence, expected, "crosswalk.json.xz", n)
        for c in cohorts:
            guard()
            label = c["batch"].split("-")[2]
            entry = registers.pop(label)
            src = transport.private(folder / c["batch"])
            subset = screen_subset.load(
                src, private / "screening2" / f"additional{slot}.json", entry
            )
            slot += 1
            m = entry["offer"]
            check(
                c["projection"] == m["projection_sha256"] and c["staging"] == m["staging_sha256"]
            )
            records = {
                r["handle"]: r
                for r in digest_offer.validate(m, transport.read(src, "screen.jsonl.gz"))
            }
            for q in c["strict"]:
                handle = q["evidence"]["handle"]
                rec = records.pop(handle)
                x, r, f = ej.match_released(q, rec, c)
                check(m["source_revisions"] == {r["origin"]: r["revision"]})
                if handle in subset:
                    check(subset.pop(handle) == ej.digest(q["evidence"]))
                    yield q, x, r, f, c, entry
            check(not records and not subset)
    check(not registers and slot == 56)
    guard()


def fetch(root, source, relpath, expected, guard):
    """Only independently pinned license or original Lean bytes. Never run them."""
    from urllib.request import build_opener, HTTPRedirectHandler

    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    guard()
    check(source in SOURCES and digest_offer.digest(expected))
    rev, license_pin, *_ = SOURCES[source]
    if relpath == "LICENSE":
        check(expected == license_pin)
    else:
        check(re.fullmatch(r"[A-Za-z0-9_]+(?:/[A-Za-z0-9_]+)*\.lean", relpath))
    if not (root / expected).exists():
        url = f"https://raw.githubusercontent.com/{source}/{rev}/{relpath}"
        with build_opener(NoRedirect).open(url, timeout=15) as stream:
            check(stream.status == 200 and stream.url == url)
            data = stream.read((4 << 20) + 1)
        guard()
        check(len(data) <= 4 << 20 and pin(data) == expected)
        transport.put(root, expected, data)
    data = transport.read(root, expected, 4 << 20)
    check(pin(data) == expected)
    return data


def inspect(private, guard):
    from collections import Counter
    from concurrent.futures import ThreadPoolExecutor

    entries = list(positives(private, guard))
    check(len(entries) == 209)
    store = transport.directory(private, "released_sources")
    for source, (_, digest, *_) in SOURCES.items():
        license_text = fetch(store, source, "LICENSE", digest, guard)
        check(
            b"Permission is hereby granted" in license_text
            and b"copyright notice" in license_text
        )
    requests = sorted(
        set((r["origin"], f["upstream_path"], f["sha256"]) for _, _, r, f in entries)
    )
    with ThreadPoolExecutor(4) as pool:
        data = dict(
            zip(requests, pool.map(lambda a: fetch(store, *a, guard), requests), strict=True)
        )
    tally = {}
    for q, x, r, f in entries:
        guard()
        raw = data[(r["origin"], f["upstream_path"], f["sha256"])]
        held = re.search(
            r"copyright|all rights reserved|licen[cs]e:|adapted from|copied from|derived from|based on|ported from|port of|permission from|noncommercial|no.derivatives|no.ai",
            raw.decode(),
            re.I,
        )
        outcome = ej.reconstruct(q, x, r, f, raw, [])
        tally.setdefault(r["project"], Counter())["rights_hold" if held else outcome] += 1
    return dict(
        schema="released-audit/v1",
        registrations=REGISTERS,
        requests=ej.digest(requests),
        unique_files=len(requests),
        positive_spans=tally,
        admitted=0,
        uses=[],
        local_kernel_replay=False,
        training_authorization=False,
        release=False,
    )
