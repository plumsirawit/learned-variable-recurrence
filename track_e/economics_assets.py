"""Read-only preflight for economics. No execution, adoption or model inputs."""

from concurrent.futures import ThreadPoolExecutor
import json
import re
import tarfile
from urllib.request import build_opener
from urllib.error import HTTPError
from . import release_wave as w, evidence_join as ej, transport as t
from . import released_deps, release_assets, released_runtime
from .digest_offer import check, encode, pin

SOURCE = "matheconlib/matheconlib"
REV = "d8863a6e174d5c6d210595c9367280f187fda8bf"
LICENSE = "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1"
DEPS = "e9af9ad929094423ddc93fc00ab0e764ceb9cce6e95e5bacd2213ffb3587a3ff"
ARCHIVE = "2b7ab1ed8b92d2e6abfaf41344823b510064dbc9c0260cac73eb496ab2dea6eb"
RUNTIME = "f63b8342d735c0ceb8c0e3cf03260037ef0145bfe207911d979d1b54bec8207f"
OFFERS = [
    (w.PACKETS[15][0], "mathecon"),
    ("8128ffa57fa65c3aa7634c7225d7f6e27300e00627570a85bd669e12b34129e1", "mateconvolume"),
    ("5d96590fc9f16a23097b76b423e8e3736b4d120e09ae29f9a753111697fe0f45", "nestedmathecon"),
]


def source(root, guard):
    name = REV + ".json"
    if (root / name).exists():
        return json.loads(t.read(root, name))
    url = f"https://codeload.github.com/{SOURCE}/tar.gz/{REV}"
    files = {}
    with build_opener(released_deps.NoRedirect).open(url, timeout=25) as response:
        check(response.status == 200 and response.url == url)
        with tarfile.open(fileobj=response, mode="r|gz") as stream:
            for m in stream:
                guard()
                _, sep, path = m.name.partition("/")
                if not sep or not (
                    path in ("LICENSE", "lake-manifest.json")
                    or re.fullmatch(r"MathEconLib/[\w/]+\.lean", path)
                ):
                    continue
                check(
                    m.isfile()
                    and path not in files
                    and 0 < m.size <= 4 << 20
                    and len(files) < 20000
                )
                raw = stream.extractfile(m).read()
                check(len(raw) == m.size)
                files[path] = t.put(root, pin(raw), raw)
    check(files["LICENSE"] == LICENSE and "lake-manifest.json" in files)
    t.put(root, name, encode(files))
    return files


def notice(root, dep, entry, guard):
    guard()
    check(dep["rev"] == entry["revision"] and re.fullmatch("[0-9a-f]{40}", dep["rev"]))
    check(entry["license"] in ("MIT", "Apache-2.0") and not entry["uses"])
    digest = entry["notice"]
    repo = dep["url"].removeprefix("https://github.com/").removesuffix(".git")
    check(re.fullmatch(r"[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+", repo))
    if not (root / digest).exists():
        for path in ("LICENSE", "LICENSE.md", "LICENSE.txt"):
            url = f"https://raw.githubusercontent.com/{repo}/{dep['rev']}/{path}"
            try:
                with build_opener(released_deps.NoRedirect).open(url, timeout=15) as response:
                    check(response.status == 200 and response.url == url)
                    raw = response.read(1 << 20)
            except HTTPError as exc:
                if exc.code == 404:
                    continue
                raise
            if pin(raw) == digest:
                t.put(root, digest, raw)
                break
    return (root / digest).exists() and pin(t.read(root, digest)) == digest


def inspect(private, guard):
    root = t.directory(private, "econ_sources")
    files = source(root, guard)
    check(
        pin(encode(files)) == "882622b409cd734e428949dfa9f69891d7f3cd020a49bea13c3745791162f45d"
    )
    manifest = json.loads(t.read(root, files["lake-manifest.json"]))
    print(pin(encode(files)), len(files), len(manifest["packages"]), flush=True)
    targets = set()
    for packet, label in OFFERS:
        base, pins = w.packet(private, packet, guard)
        name = f"e-evidence-20261222-{label}-01"
        (c,) = ej.archive(base / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1)
        for r in c["source_reviews"].values():
            check(r["origin"] == SOURCE and r["revision"] == REV and r["license"] == LICENSE)
            check(r["teacher"] is None and not r["uses"])
            deps = r["dependency_notices"]
            check(pin(encode(deps)) == DEPS and r["environment"][0]["release"] == ARCHIVE)
            for path, file in r["files"].items():
                check(file["upstream_path"] == path and files[path] == file["sha256"])
                raw = t.read(root, files[path], 4 << 20)
                check(pin(raw) == files[path] and file["license"] == "Apache-2.0")
                check(
                    file["notice"]
                    and raw.startswith(file["notice"].encode())
                    and file["attribution"]
                )
                targets.add(path)
    check(len(targets) == 29)
    print(len(targets), flush=True)
    packages = {v["name"]: v for v in manifest["packages"]}
    check(set(deps) <= packages.keys())
    with ThreadPoolExecutor(4) as pool:
        jobs = {
            k: pool.submit(notice, root, packages[k], entry, guard) for k, entry in deps.items()
        }
        results = {k: j.result() for k, j in jobs.items()}
        check(len(results) == 9 and all(results.values()))
        print(results)


def compiler(private, guard):
    release_assets.download(private / "released_compilers", "4.36.0", ARCHIVE, guard)
    root, pins = w.packet(private, OFFERS[0][0], guard)
    name = "e-evidence-20261222-mathecon-01"
    (c,) = ej.archive(root / name, pins[name + "/manifest.json"], "crosswalk.json.xz", 1)
    tool = next(iter(c["source_reviews"].values()))["environment"][0]
    check(tool["release"] == ARCHIVE)
    check(released_runtime.install(private, tool, guard) == (12949, RUNTIME))
