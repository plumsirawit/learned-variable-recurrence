"""Source-only cache for released Lean replay. No scripts, build systems or project binaries."""

from concurrent.futures import ThreadPoolExecutor
import json
import re
import tarfile
from urllib.request import HTTPRedirectHandler, build_opener
from . import transport, released
from .digest_offer import check, encode, pin


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


INDEX = {
    "jamesyc/proofs": "d6b96b652ed3dbce96466aaffd02e140752990e755f213ef41544c1b914ec9fa",
    "siqiliu-tsinghua/tautology": "56b60d1a3a69cdf77ab9316985798ed9aebc3f3739645d824f4caec0d42b3ddc",
}


def fetch(root, origin, guard):
    guard()
    revision, license_pin, *_ = released.SOURCES[origin]
    name = revision + ".json"
    if (root / name).exists():
        return validate(root, origin, guard)
    url = f"https://codeload.github.com/{origin}/tar.gz/{revision}"
    prefix = origin.split("/")[1] + "-" + revision + "/"
    scopes = (
        ("Tautology",) if origin.endswith("/tautology") else ("BHPT", "ErdosPosa", "PivotGray")
    )
    files = {}
    size = 0
    with build_opener(NoRedirect).open(url, timeout=30) as resp:
        check(resp.status == 200 and resp.url == url)
        with tarfile.open(fileobj=resp, mode="r|gz") as stream:
            for member in stream:
                guard()
                check(member.name.startswith(prefix) or member.name == prefix[:-1])
                path = member.name[len(prefix) :]
                if path != "LICENSE" and not (
                    path.partition("/")[0] in scopes
                    and re.fullmatch(r"[a-zA-Z0-9_]+(?:/[a-zA-Z0-9_]+)*\.lean", path)
                    and not path.endswith("/lakefile.lean")
                ):
                    continue
                size += member.size
                check(size <= 256 << 20 and len(files) < 15000)
                check(member.isfile() and 0 < member.size <= 4 << 20 and path not in files)
                data = stream.extractfile(member).read()
                check(len(data) == member.size)
                files[path] = transport.put(root, pin(data), data)
    check(files.get("LICENSE") == license_pin and len(files) > 1)
    check(pin(encode(files)) == INDEX[origin])
    guard()
    transport.put(root, name, encode(files))
    return validate(root, origin, guard)


def validate(root, origin, guard):
    revision, license_pin, *_ = released.SOURCES[origin]
    files = json.loads(transport.read(root, revision + ".json"))
    check(files.get("LICENSE") == license_pin)
    check(pin(encode(files)) == INDEX[origin])
    for digest in files.values():
        guard()
        check(pin(transport.read(root, digest, 4 << 20)) == digest)
    return files


def recover(private, guard):
    root = transport.directory(private, "released_dependencies")
    with ThreadPoolExecutor(2) as pool:
        tasks = {s: pool.submit(fetch, root, s, guard) for s in released.SOURCES}
        indexes = {s: t.result() for s, t in tasks.items()}
    n = 0
    for _, x, r, f in released.positives(private, guard):
        released.validate_origin(r, x["path"], f)
        check(indexes[r["origin"]][f["upstream_path"]] == f["sha256"])
        n += 1
    check(n == 209)
    return {s: (len(index) - 1, pin(encode(index))) for s, index in indexes.items()}
