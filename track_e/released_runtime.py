"""Minimal isolated compiler trees from the official pinned Lean archives only."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
import subprocess
import tarfile
from . import release_assets, released, transport
from .digest_offer import check, encode


def install(private, tool, guard):
    version = tool["version"].split(",")[0].split()[-1]
    archive = private / "released_compilers" / tool["release"]
    release_assets.verify(archive, version, tool["release"], guard)
    base = transport.directory(
        transport.directory(private, "released_runtime"), tool["release"]
    )
    prefix = f"lean-{version}-linux/"
    seen = {}
    with subprocess.Popen(["/usr/bin/zstd", "-qdc", archive], stdout=subprocess.PIPE) as proc:
        try:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as stream:
                for member in stream:
                    if not member.name.startswith(prefix):
                        continue
                    rel = member.name[len(prefix) :]
                    if rel != "bin/lean" and not (
                        rel.startswith("lib/lean/")
                        and rel.endswith(
                            (
                                ".olean",
                                ".olean.private",
                                ".olean.server",
                                ".ir",
                                ".ir.sig",
                                ".so",
                            )
                        )
                    ):
                        continue
                    guard()
                    check(member.isfile() and 0 < member.size <= 512 << 20 and rel not in seen)
                    check(all(x not in ("", ".", "..") for x in rel.split("/")))
                    path = base / rel
                    path.parent.mkdir(parents=True, exist_ok=True)
                    check(path.resolve() == path and path.is_relative_to(base))
                    mode = 0o700 if rel == "bin/lean" else 0o600
                    digest = hashlib.sha256()
                    create = not path.exists()
                    tmp = path.with_name(".pending-" + os.urandom(12).hex())
                    out = (
                        open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode), "wb")
                        if create
                        else None
                    )
                    try:
                        with stream.extractfile(member) as data:
                            while chunk := data.read(4 << 20):
                                digest.update(chunk)
                                if out:
                                    out.write(chunk)
                    finally:
                        if out:
                            out.close()
                    if create:
                        os.link(tmp, path, follow_symlinks=False)
                    check(path.is_file() and path.stat().st_mode & 0o777 == mode)
                    with path.open("rb") as f:
                        check(hashlib.file_digest(f, "sha256").digest() == digest.digest())
                    seen[rel] = digest.hexdigest()
            while proc.stdout.read(1 << 20):
                guard()
            check(proc.wait() == 0)
        finally:
            if proc.poll() is None:
                proc.terminate()
    check(seen["bin/lean"] == tool["lean"] and "lib/lean/Lean.olean" in seen)
    return len(seen), transport.put(base, "files.json", encode(seen))


def recover(private, guard):
    tools = {}
    for _, x, r, f in released.positives(private, guard):
        released.validate_origin(r, x["path"], f)
        tool = r["environment"][0]
        check(tools.setdefault(tool["release"], tool) == tool)
    check(len(tools) == 2)
    with ThreadPoolExecutor(2) as pool:
        tasks = [pool.submit(install, private, t, guard) for t in tools.values()]
        return [t.result() for t in tasks]
