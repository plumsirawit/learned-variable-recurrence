"""Verify, isolate and unpack the pinned Mathlib cache. No project commands or network."""

import hashlib
import os
import json
from pathlib import Path
import shutil
import subprocess
from . import mathlib_cache as mc, transport as t, released_replay as rr
from .digest_offer import pin, encode, check

UNPACKER = "06d613dffd2a6fd996b095bfd835c2bb720886f9eb7e13ed2adddd7df4507bf3"
RECEIPT = "ae5c9134b91e3d212d81e007a209fc7553cb6c026b905cd88d026988bf7be752"


def run(private, guard, tag, count=9117):
    files = mc.index(private, guard)
    root = t.private(private / "mathlib436")
    unpack(root, guard, tag, count, files, RECEIPT, root / "leantar")


def unpack(root, guard, tag, count, files, receipt, tool, unpacker=UNPACKER, *, use_argv=False):
    archive = t.private(root / "archives")
    check(tool.resolve() == tool and pin(tool.read_bytes()) == unpacker)
    check(pin(Path("/usr/bin/bwrap").read_bytes()) == rr.BWRAP)
    doc = t.read(root, "archives.json")
    check(pin(doc) == receipt and json.loads(doc)["archives"] == pin(encode(files)))
    check(0 < count <= len(files) and shutil.disk_usage(root).free > 32 << 30)
    chosen = sorted(files)[:count]
    for name in chosen:
        guard()
        check(pin(t.read(archive, name, files[name]["bytes"])) == files[name]["sha256"])
    out = t.directory(root, tag)
    check(not list(out.iterdir()))
    for start in range(0, count, 512):
        guard()
        batch = chosen[start : start + 512]
        args = [
            "/usr/bin/prlimit",
            "--cpu=90",
            "--as=8589934592",
            "--core=0",
            "--fsize=268435456",
            "--",
            "/usr/bin/bwrap",
            "--unshare-all",
            "--unshare-user",
            "--disable-userns",
            "--die-with-parent",
            "--new-session",
            "--clearenv",
            "--cap-drop",
            "ALL",
            "--ro-bind",
            str(tool),
            "/leantar",
            "--ro-bind",
            str(archive),
            "/in",
            "--bind",
            str(out),
            "/out",
            "--chdir",
            "/out",
            "--dev",
            "/dev",
            "--remount-ro",
            "/",
            "/leantar",
            "--jobs",
            "6",
            "-x",
            "-",
        ]
        # leantar 0.1.17 expects JSON on stdin. Pass only checked digest names.
        data = "".join("/in/" + x + "\n" for x in batch).encode()
        if use_argv:
            args[-1:] = ["/in/" + x for x in batch]
            data = b""
        result = subprocess.run(
            args,
            env={},
            input=data,
            capture_output=True,
            timeout=60,
        )
        if result.returncode or result.stderr:
            print(
                "status",
                result.returncode,
                len(result.stderr),
                pin(result.stderr),
                "hash_required",
                b"hash" in result.stderr.lower(),
                flush=True,
            )
            if result.stderr:
                t.put(root, tag + "-diagnostic", result.stderr)
            check(False)
    guard()
    print("archives unpacked", count, flush=True)


LIBRARY = "af3bd274fd88c9c6c4cd3317cc4a8d536957d51f386634c4ffaba8e8eb819c90"


def compare(actual, expected):
    check(actual.keys() <= expected.keys())
    check(all(actual[k] == expected[k] for k in actual))
    absent = expected.keys() - actual.keys()
    check(len(absent) == 234 and all(k.startswith(".lake/build/lib/lean/Cache/") for k in absent))


def library_hashes(folder, guard):
    actual = {}
    for i, file in enumerate(folder.rglob("*")):
        if i % 256 == 0:
            guard()
        check(not file.is_symlink())
        if file.is_dir():
            continue
        check(file.is_file() and file.stat().st_uid == os.getuid())
        rel = str(file.relative_to(folder))
        if "/lib/lean/" not in rel:
            continue
        with file.open("rb") as f:
            actual[rel] = hashlib.file_digest(f, "sha256").hexdigest()
    return actual


def verify(private, guard, tag):
    obj = mc.inventory(private, guard)
    root = t.private(private / "mathlib436")
    check(pin(t.read(root, "archives.json")) == RECEIPT)
    folder = t.private(root / t.component(tag))
    actual = library_hashes(folder, guard)
    compare(actual, obj["cache"]["library_files"])
    check(len(actual) == 118521 and pin(encode(actual)) == LIBRARY)
    counts = [mc.inv.compare(r["library_files"], actual) for r in obj["records"]]
    check(sorted(counts) == [671, 1071])
    guard()
    receipt = dict(
        archive_receipt=RECEIPT,
        unpacker=UNPACKER,
        library=LIBRARY,
        files=len(actual),
        oleans=sum(k.endswith(".olean") for k in actual),
        excluded_cache_files=234,
        overlaps=counts,
        admitted=0,
        uses=[],
        training_authorization=False,
    )
    print(receipt, t.put(root, tag + "-verified.json", encode(receipt)), flush=True)
    return receipt
