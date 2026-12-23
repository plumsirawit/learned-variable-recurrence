"""Authenticate the ordinary Programme C trace handoff, with no membership grants."""

from hashlib import sha256
from io import BytesIO
import gzip
import json
import os
from pathlib import Path
import stat
import sys
import tarfile

from ..cpu_budget import require, reserve
from ..custody_return import immutable
from . import trace_intake, full_tree as f
from .limits import WORK, check, room

HANDOFF = "028e46da4a72303c1a6f09c3c85ea377bbeca258de7552e5444b61f78eb5d855"
ARCHIVE = "dda4019a9ef8753c4a2f067dc3fe0de89a9b64130612eb170c8339ba5b0707fa"
REGISTER = "8385f1bc2a76bbfc5a131ad76537c232eead6cbab649f25cb086395a1930738a"
SOURCE = "e7bde639d4349e71bc2229f50dfd14608c23d360576b208c4799c132b960ad3c"
STORE = WORK / ("ordinary-" + ARCHIVE)
TAR = "traces_0c200c9.tar"


def checked(path, limit, digest):
    check()
    folder = path.parent
    meta = folder.lstat()
    require(
        folder.resolve() == folder
        and stat.S_ISDIR(meta.st_mode)
        and meta.st_uid == os.getuid()
    )
    require(
        stat.S_IMODE(meta.st_mode) == 0o700
        and not any((folder / n).exists() for n in ("STOP", "REVOKED"))
    )
    with os.fdopen(
        os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"
    ) as inp:
        s = os.fstat(inp.fileno())
        require(
            stat.S_ISREG(s.st_mode)
            and s.st_uid == os.getuid()
            and stat.S_IMODE(s.st_mode) == 0o600
        )
        require(0 < s.st_size <= limit)
        raw = inp.read(limit + 1)
        require(len(raw) == s.st_size and sha256(raw).hexdigest() == digest)
    return raw


def archive():
    return checked(STORE / TAR, 77240320, ARCHIVE), checked(
        STORE / "files.sha256", 4 << 20, REGISTER
    )


def inventory():
    p = WORK / "tree-v2-1/sources.json"
    require(f.sha(p) == SOURCE)
    src = json.loads(p.read_bytes())
    require(src["mathlib"] == f.BASE and not src["uses"] and not src["action_grants"])
    tree = {p: (oid, h, tr) for p, oid, h, tr in src["files"]}
    require(len(tree) == len(src["files"]) == 8743)
    require(f.modules(f.SOURCE, f.BASE) == {p: v[0] for p, v in tree.items()})
    return tree


def receive(src):
    room(128 << 20)
    STORE.mkdir(mode=0o700, exist_ok=True)
    for name, limit, h in [
        (TAR, 77240320, ARCHIVE),
        ("files.sha256", 4 << 20, REGISTER),
    ]:
        immutable(STORE / name, checked(src / name, limit, h))
    data, sums = archive()
    require(len(data) == 77240320)
    print("transport verified", flush=True)
    result = trace_intake.verify(
        data, sums, archive_pin=ARCHIVE, checksums_pin=REGISTER, prefix="traces/"
    )
    tree = inventory()
    previous = {
        p.replace("/", "__") + ".json.gz": v[2] for p, v in tree.items() if v[2]
    }
    require(len(previous) == 3760)
    identical = recompressed = changed = 0
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as tar:
        for i, m in enumerate(tar):
            if i % 32 == 0:
                check()
            name = m.name.removeprefix("traces/")
            if name not in previous:
                continue
            prior = f.ROOT / "traces" / name
            raw = prior.read_bytes()
            require(sha256(raw).hexdigest() == previous.pop(name))
            new = tar.extractfile(m).read()
            if raw == new:
                identical += 1
            elif gzip.decompress(raw) == gzip.decompress(new):
                recompressed += 1
            else:
                changed += 1
    require(not previous)
    check()
    return dict(
        result,
        handoff=HANDOFF,
        source_inventory=SOURCE,
        archive_bytes=len(data),
        register_bytes=len(sums),
        identical=identical,
        recompressed=recompressed,
        changed=changed,
        additional_modules=len(tree) - 3760,
        verifier=f.sha(Path(trace_intake.__file__)),
        implementation=f.sha(Path(__file__)),
        release=False,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    require(label.isdigit() and os.environ["CUDA_VISIBLE_DEVICES"] == "")
    with reserve("pc_delivery" + label, 155, 1):
        check(155)
        result = receive(Path(os.environ["PC_TRACE_SOURCE"]))
        immutable(
            STORE / "intake.json",
            (json.dumps(result, indent=2, sort_keys=True) + "\n").encode(),
        )
        print(
            result["raw_actions"],
            result["files_with_errors"],
            result["identical"],
            result["recompressed"],
            result["changed"],
        )
