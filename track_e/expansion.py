"""Independent native source recovery and grant preflight. No compiler execution."""

import json
from pathlib import Path
import re

from . import breadth as b, breadth_grants as g, composite_intake as c
from . import release_assets, transport as t
from .digest_offer import check, pin, encode

DELIVERIES = "b502ed2b4edebcac469f83c682d8e56a99e323bedcb7e97ef75ddfced9b8d432"
SCOPES = {
    "expansion": (
        "7c5ead2b0189961851e26e1bec6d05de4ce98372bc28986957752b896f31dfdc",
        44199023,
        {"MathResearch": 344, "ExactOverlaps": 174},
    ),
    "volume": (
        "a95c1e750548b890ff12254c4181153ad301777dc7a6e9c04ceffa4db86d99fd",
        45437883,
        {"MathResearch": 1010, "ExactOverlaps": 345},
    ),
    "foundation": (
        "f3e55d72577f8489072ae425c4f88c88f98ee029a52e389e105765567c685fec",
        4817049,
        {"Foundation": 50},
    ),
}
FOUNDATION = ("FormalizedFormalLogic/Foundation", "9167f2d0e383d5ab6bd2ff4af6d00a4eca893de5")
APACHE = "37823cdb626011c7f658442954b53cfca18c34c589c5326d4fe307f1158b1145"
DOCS = {
    "CITATION.cff",
    "contribute/alpha-centauri.md",
    "contribute/index.md",
    "contribute/refactoring.md",
    "contribute/style.md",
    "references.bib",
}
EXPANSION = [
    "axeloverlapsexpansion",
    27,
    93,
    "6a40c5ba2bee61dd27e975fbee302db30cb213579f85810598fda4ab04a3be46",
    "d6b4a2bf8f45fc3dd8a729dea03d514130eda3f413952aab2fa82aeb0bf2ca40",
    "d96885b9578f2e7678d2bf1be0f9985a66de1dd3504fad5528fc66e065b49df5",
    "50c280dbd0aed57032f6d4547c9dc5240d272856",
]
REPORTS = Path(__file__).resolve().parents[1] / "reports/track_e"


WIDE = (
    "8dc992dadf8246a668c54ac5aba56cc4822df6272b516686b432b2412863e290",
    47380944,
    {"MathResearch": 2310, "ExactOverlaps": 381},
)
DELIVERIES79 = "cf1495dabb8cb2ded048098c5ec4501475ab5c42597d6faea05a8a8e6958b7f8"


def spec(scope):
    return WIDE if scope == "wide" else SCOPES[scope]


def inventory(private, guard, scope):
    packet, size, counts = spec(scope)
    name, digest = ("deliveries79.json", DELIVERIES79) if scope == "wide" else ("deliveries78.json", DELIVERIES)
    raw = (REPORTS / name).read_bytes()
    check(pin(raw) == digest)
    ((name, h),) = json.loads(raw)["deliveries"][packet]["manifests"].items()
    foundation = scope == "foundation"
    kind = "native-437-cache-inventory" if foundation else "native-429-cache-inventory"
    doc = b.read_inventory(
        private, guard, dict(packet=packet, manifests={name: dict(digest=h)}), kind, size
    )
    check(
        len(doc["records"]) == len(counts)
        and {r["project"] for r in doc["records"]} == set(counts)
    )
    check(
        not doc["cache"]["uses"]
        and len(doc["cache"]["library_files"]) == (15314 if foundation else 90582)
    )
    return doc


def source_path(path, foundation):
    prefix = "Foundation/" if foundation else "formal/"
    check(re.fullmatch(prefix + r"(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.lean", path))
    if foundation:
        check(not any(k in path.lower() for k in ("arith", "centauri")))
    return path if foundation else path[len(prefix) :]


def inspect(doc, scope, project):
    (r,) = [r for r in doc["records"] if r["project"] == project]
    foundation = project == "Foundation"
    if foundation:
        origin, rev = FOUNDATION
        release = release_assets.SOURCES["jamesyc/proofs"][3]
        license_hash, diff = APACHE, 0
    else:
        origin, rev, _, diff = c.PROJECTS[project]
        release, license_hash = c.RELEASE, c.MIT
    lib = c.common(r, origin, rev, release)
    check(r["configuration"]["source_dir"] == ("." if foundation else "formal"))
    check(r["source_license"] == license_hash)
    deps = {
        k.removeprefix(".lake/packages/mathlib/"): v
        for k, v in lib.items()
        if k.startswith(".lake/packages/")
    }
    delta = c.sidecars(doc["cache"]["library_files"], deps, diff)
    paths = {}
    for row in r["source_records"].values():
        path = row["path"]
        key = source_path(path, foundation)
        check(path not in paths and b.src.prior.PREFIX + key[:-5] + ".olean" in lib)
        check(
            row["root_candidate"]
            and not any(
                row[k]
                for k in ("protected_signal", "restriction", "unsafe", "provenance", "uses")
            )
        )
        paths[path] = row["sha256"]
    check(len(paths) == spec(scope)[2][project] == r["environment"]["native_oleans"])
    for key, x in r["source_scope"].items():
        path = x["upstream_path"]
        check(source_path(path, foundation) == key and paths[path] == x["sha256"])
    paths["LICENSE"] = license_hash
    if foundation:
        check(set(r["source_docs"]) == DOCS)
        for k, v in r["source_docs"].items():
            check(v["sha256"] == pin(v["text"].encode()))
            paths[k] = v["sha256"]
    return r, paths, diff, delta


def recover(private, guard, scope, project):
    doc = inventory(private, guard, scope)
    r, paths, diff, delta = inspect(doc, scope, project)
    prior = {}
    base = None
    rev = r["source_revision"]
    if project != "Foundation":
        raw = (REPORTS / "composite75.json").read_bytes()
        check(pin(raw) == g.INVENTORY)
        base = t.private(private / ("original75-" + rev))
        idx = t.read(base, "index.json")
        check(pin(idx) == json.loads(raw)["projects"][project]["report"]["index"])
        prior = json.loads(idx)
        check(prior.items() <= paths.items())
    report = c.recover_one(
        private, guard, (r, paths, base, prior, diff, delta), "original78-", "-" + scope
    )
    if (scope, project) == ("expansion", "ExactOverlaps"):
        grant = g.verify_mit(
            private,
            guard,
            EXPANSION,
            r["origin"],
            rev,
            report,
            t.private(private / ("original78-" + rev)),
            "index-expansion.json",
        )
        check(grant["selected"] == 140)
        report = dict(report, paired=grant)
    return t.put(private, "audit78-" + scope + "-" + project + ".json", encode(report))


# Public dependency archives are verification inputs only.
ARCHIVES = {
    "expansion": (
        "mathlib429",
        "8a178386ffc0f5fef0b77738bb5449d50efeea95",
        8232,
        406279574,
        "df56bc5e8848c71ff2acb023e5fdcf0ff2957c4c9fd90bb9bab0c1dcf44ff31d",
    ),
    "foundation": (
        "foundation437",
        "b19a33db3379b26e9dd8e640ee93c4f0548fca0a",
        1158,
        89705252,
        "6cfc465c60d863b4c48705c9cc44ff83d0316353eb77189e9230fb9172c61bc2",
    ),
}


def cache(private, guard, scope, limit=None, seconds=350):
    from .mathlib_cache import download_pinned

    folder, revision, count, size, digest = ARCHIVES[scope]
    doc = inventory(private, guard, scope)
    d = doc["cache"]
    check(d["origin"] == "leanprover-community/mathlib4" and d["revision"] == revision)
    check(all(r["compiler"] == d["compiler"] for r in doc["records"]))
    files = d["archives"]["files"]
    check(not d["archives"]["uses"] and pin(encode(files)) == digest)
    check(len(files) == count and sum(v["bytes"] for v in files.values()) == size)
    return download_pinned(
        private,
        guard,
        files,
        folder,
        revision,
        pin(encode(doc)),
        count if limit is None else limit,
        seconds,
        6,
    )


def unpack(private, guard, scope, tag, verify_only=False):
    """Use the pinned local offline extractor. Accept only matched library files."""
    from . import cache_unpack as cu

    folder, revision, count, size, digest = ARCHIVES[scope]
    doc = inventory(private, guard, scope)
    files = doc["cache"]["archives"]["files"]
    check(pin(encode(files)) == digest and len(files) == count)
    root = t.private(private / folder)
    expected = dict(
        revision=revision,
        inventory=pin(encode(doc)),
        archives=digest,
        verified=count,
        bytes=size,
        admitted=0,
        uses=[],
        training_authorization=False,
    )
    receipt = pin(encode(expected))
    check(pin(t.read(root, "archives.json")) == receipt)
    tool = root / "leantar"
    if scope == "foundation":
        unpacker = FOUNDATION_UNPACKER
        check(doc["cache"]["leantar"] == unpacker)
    else:
        unpacker = UNPACKER429
        check(doc["cache"]["leantar"]["binary"] == unpacker)
    if not verify_only:
        cu.unpack(
            root, guard, tag, count, files, receipt, tool, unpacker, use_argv=scope == "expansion"
        )
    actual = cu.library_hashes(t.private(root / t.component(tag)), guard)
    target = doc["cache"]["library_files"]
    missing = target.keys() - actual.keys()
    print(
        "readback",
        len(actual),
        "unknown",
        len(actual.keys() - target.keys()),
        "mismatch",
        sum(target.get(k) != v for k, v in actual.items()),
        "missing",
        len(missing),
        "nonutility",
        sum(not k.startswith(".lake/build/lib/lean/Cache/") for k in missing),
        flush=True,
    )
    check(actual.items() <= target.items())
    utility = {k for k in target if k.startswith(".lake/build/lib/lean/Cache/")}
    check(len(utility) == (30 if scope == "expansion" else 247))
    # The targeted Foundation archive set also omits one module. No project
    # replay may use this diagnostic inventory without a separate closure check.
    absent = set()
    if scope == "foundation":
        prefix = ".lake/packages/batteries/.lake/build/lib/lean/Batteries/Tactic/OpenPrivate."
        absent = {k for k in target if k.startswith(prefix)}
        check(len(absent) == 13 and pin(encode(actual)) == FOUNDATION_SUBSET)
    check(missing == utility | absent)
    guard()
    result = dict(
        receipt=receipt,
        unpacker=unpacker,
        files=len(actual),
        library=pin(encode(actual)),
        missing_cache_utilities=len(utility),
        missing_dependency_files=len(absent),
        expected=pin(encode(target)),
        admitted=0,
        uses=[],
        training_authorization=False,
    )
    return t.put(root, tag + "-readback.json", encode(result))


FOUNDATION_UNPACKER = "8d3e3f9d3dbb094652c9130b8cfc0c51703c41ab8e45e3fde4e572a1f8bc39f0"


def foundation_tool(private, guard):
    """Recover only the native unpacker bundled with the verified official toolchain."""
    import subprocess
    import tarfile

    digest = release_assets.SOURCES["jamesyc/proofs"][3]
    archive = private / "released_compilers" / digest
    release_assets.verify(archive, "4.37.0", digest, guard)
    tool = t.private(private / "foundation437") / "leantar"
    if not tool.exists():
        raw = None
        with subprocess.Popen(["/usr/bin/zstd", "-qdc", archive], stdout=subprocess.PIPE) as proc:
            try:
                with tarfile.open(fileobj=proc.stdout, mode="r|") as stream:
                    for member in stream:
                        if member.name == "lean-4.37.0-linux/bin/leantar":
                            check(raw is None and member.isfile() and 0 < member.size < 32 << 20)
                            raw = stream.extractfile(member).read()
                            check(raw.startswith(b"\x7fELF") and pin(raw) == FOUNDATION_UNPACKER)
                        guard()
                while proc.stdout.read(1 << 20):
                    guard()
                check(proc.wait() == 0 and raw is not None)
            finally:
                if proc.poll() is None:
                    proc.terminate()
        save_tool(tool, raw, guard)
    check(tool.resolve() == tool and pin(tool.read_bytes()) == FOUNDATION_UNPACKER)


def save_tool(tool, raw, guard):
    import os

    tmp = tool.with_name(".pending-" + os.urandom(12).hex())
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o700), "wb") as out:
        out.write(raw)
    guard()
    os.link(tmp, tool, follow_symlinks=False)


FOUNDATION_SUBSET = "d6fca1f41376fb858e9cc7f2222122526ad02f940093dab981852fa4e90b1577"
RUNTIME429 = "ab255e4096a593a9462b83140b5767f695cebe3c77c5e9d57ae851f662bc6595"

UNPACKER429 = "831227d30a5be50e553124d8ac6138743305963011c0c11d97dc10065ae49f81"
TOOL_ARCHIVE = "46564c5a15b0a5919dee06b246ac1297399968c828269f675212104d7d1ac445"


def tool429(private, guard):
    """The native utility referenced in the pinned Mathlib Cache/IO.lean."""
    import io
    import tarfile
    from urllib.request import urlopen

    metadata = inventory(private, guard, "expansion")["cache"]["leantar"]
    check(metadata["archive"] == TOOL_ARCHIVE and metadata["binary"] == UNPACKER429)
    check(not metadata["uses"] and metadata["version"] == "leantar 0.1.17")
    root = t.private(private / "mathlib429")
    tool = root / "leantar"
    stem = "leantar-v0.1.17-x86_64-unknown-linux-musl"
    if not tool.exists():
        guard()
        url = "https://github.com/digama0/leangz/releases/download/v0.1.17/" + stem + ".tar.gz"
        with urlopen(url, timeout=20) as f:
            check(f.status == 200 and f.url.startswith("https://"))
            blob = f.read(1146767)
        check(len(blob) == 1146766 and pin(blob) == TOOL_ARCHIVE)
        t.put(root, "utility.tar.gz", blob)
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as stream:
            (member,) = [m for m in stream if m.name == stem + "/leantar"]
            check(member.isfile() and 0 < member.size < 16 << 20)
            raw = stream.extractfile(member).read()
            check(raw.startswith(b"\x7fELF") and pin(raw) == UNPACKER429)
        save_tool(tool, raw, guard)
    check(tool.resolve() == tool and pin(tool.read_bytes()) == UNPACKER429)
