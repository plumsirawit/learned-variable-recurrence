"""In-memory Programme C intake validation. No network, extraction or role grants."""

from hashlib import sha256
from io import BytesIO
import json
import re
import tarfile
import zlib

from ..cpu_budget import require
from .full_tree import BASE, SOURCE, modules
from .limits import check

MIB = 1 << 20


def _unique(items):
    result = dict(items)
    require(len(result) == len(items))
    return result


def _trace(payload, path):
    stream = zlib.decompressobj(wbits=31)
    raw = stream.decompress(payload, 32 * MIB + 1)
    require(len(raw) <= 32 * MIB and stream.eof and not stream.unused_data)
    doc = json.loads(raw, object_pairs_hook=_unique)
    require(
        set(doc) == {"file", "n_lines", "errors", "tactics"} and doc["file"] == path
    )
    require(all(type(doc[k]) is int and doc[k] >= 0 for k in ("n_lines", "errors")))
    require(type(doc["tactics"]) is list)
    keys = set("file decl_kind decl decl_line line col tactic goals used first".split())
    for row in doc["tactics"]:
        require(set(row) == keys and row["file"] == path)
        require(
            all(
                type(row[k]) is int and row[k] >= 0
                for k in ("decl_line", "line", "col")
            )
        )
        require(all(type(row[k]) is str for k in ("tactic", "goals")))
        require(
            all(row[k] is None or type(row[k]) is str for k in ("decl", "decl_kind"))
        )
        require(type(row["used"]) is list and all(type(s) is str for s in row["used"]))
        require(type(row["first"]) is bool)
    return len(doc["tactics"]), int(doc["errors"] > 0)


def _verify(archive, checksums, tree, guard, *, prefix=""):
    require(prefix in ("", "traces/"))
    names = {prefix + p.replace("/", "__") + ".json.gz": p for p in tree}
    require(len(names) == len(tree) and names)
    pending = {}
    for line in checksums.decode("utf-8").splitlines():
        digest, sep, name = line.partition("  ")
        require(sep and name in names and name not in pending)
        require(re.fullmatch("[a-f0-9]{64}", digest))
        pending[name] = digest
    require(pending.keys() == names.keys())
    actions = errors = 0
    with tarfile.open(fileobj=BytesIO(archive), mode="r:") as tar:
        for i, member in enumerate(tar):
            if i % 32 == 0:
                guard()
            require(member.name in pending and member.type == tarfile.REGTYPE)
            require(0 < member.size <= 4 * MIB and not member.sparse)
            payload = tar.extractfile(member).read()
            require(
                len(payload) == member.size
                and sha256(payload).hexdigest() == pending.pop(member.name)
            )
            n, err = _trace(payload, names[member.name])
            actions += n
            errors += err
        require(not pending and len(archive) >= tar.offset + 1024)
        require(not any(archive[tar.offset :]))
    guard()
    return dict(
        modules=len(names),
        raw_actions=actions,
        files_with_errors=errors,
        mathlib=BASE,
        admitted=0,
        uses=[],
        training_authorization=False,
    )


def verify(archive, checksums, *, archive_pin, checksums_pin, prefix=""):
    """Requires independently authenticated pins and separate transport authorization."""
    check()
    require(len(archive) <= 128 * MIB and len(checksums) <= 4 * MIB)
    require(
        sha256(archive).hexdigest() == archive_pin
        and sha256(checksums).hexdigest() == checksums_pin
    )
    tree = modules(SOURCE, BASE)
    require(len(tree) == 8743)
    return dict(
        _verify(archive, checksums, tree, check, prefix=prefix),
        archive=archive_pin,
        checksums=checksums_pin,
    )
