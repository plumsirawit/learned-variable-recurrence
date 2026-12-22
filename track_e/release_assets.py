"""Fetch pinned official binary archives into private scratch. No extraction or execution."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
import stat
from pathlib import Path
from urllib.request import urlopen
from .released import SOURCES
from .digest_offer import check
from .transport import directory, private


SIZES = {"4.29.0": 539746558, "4.36.0": 607649028, "4.37.0": 661249391, "4.30.0": 529208534}


def verify(path, version, expected, guard):
    digest = hashlib.sha256()
    private(path.parent)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(fd)
        check(stat.S_ISREG(meta.st_mode) and meta.st_uid == os.getuid())
        check(stat.S_IMODE(meta.st_mode) == 0o600)
        check(os.fstat(f.fileno()).st_size == SIZES[version])
        while block := f.read(4 << 20):
            guard()
            digest.update(block)
    check(digest.hexdigest() == expected)


def download(root, version, expected, guard):
    guard()
    final = root / expected
    if not final.exists():
        name = f"lean-{version}-linux.tar.zst"
        url = f"https://github.com/leanprover/lean4/releases/download/v{version}/{name}"
        # A pending file is never reused as trusted input. A retry skips completed
        # archives and preserves interrupted files for inspection.
        pending = root / (".pending-" + os.urandom(12).hex())
        with urlopen(url, timeout=25) as response, pending.open("xb") as out:
            check(response.url.startswith("https://") and response.status == 200)
            while block := response.read(4 << 20):
                guard()
                check(out.tell() + len(block) <= SIZES[version])
                out.write(block)
            out.flush()
            os.fsync(out.fileno())
        verify(pending, version, expected, guard)
        guard()
        os.link(pending, final, follow_symlinks=False)
    verify(final, version, expected, guard)
    return version, expected


def recover(base: Path, guard):
    guard()
    root = directory(base, "released_compilers")
    with ThreadPoolExecutor(2) as pool:
        futures = [
            pool.submit(download, root, v, pin, guard) for _, _, v, pin, _ in SOURCES.values()
        ]
        return dict(f.result() for f in futures)


def binary_digests(root, tool, guard):
    """Check the actual files inside a verified archive, without extracting or running them."""
    import subprocess
    import tarfile

    version = tool["version"].split(",")[0].split()[-1]
    matches = [d for _, _, v, d, _ in SOURCES.values() if v == version]
    if version == "4.29.0":
        from .composite_intake import RELEASE

        matches = [RELEASE]
    check(matches == [tool["release"]])
    archive = root / tool["release"]
    verify(archive, version, tool["release"], guard)
    names = {f"lean-{version}-linux/bin/" + key: key for key in ("lake", "lean")}
    found = {}
    with subprocess.Popen(["/usr/bin/zstd", "-qdc", archive], stdout=subprocess.PIPE) as proc:
        try:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as stream:
                for member in stream:
                    if member.name not in names:
                        continue
                    guard()
                    key = names[member.name]
                    check(key not in found and member.isfile() and 0 < member.size < 512 << 20)
                    with stream.extractfile(member) as data:
                        found[key] = hashlib.file_digest(data, "sha256").hexdigest()
            while proc.stdout.read(1 << 20):
                guard()
            check(proc.wait() == 0)
        finally:
            if proc.poll() is None:
                proc.terminate()
    check(set(found) == {"lean", "lake"} and all(tool[k] == v for k, v in found.items()))
    return version, found
