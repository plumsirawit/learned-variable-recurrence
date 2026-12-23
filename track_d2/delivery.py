"""Build local, immutable, allowlisted private delivery objects. No remote I/O."""

from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json, os, re
from .native87 import guard, PRIVATE
from .shards import require
from track_e import transport as t
from track_e.digest_offer import pin

BASE = "zahedi-deliveries"


def json_bytes(doc):
    return (json.dumps(doc, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def index(entries):
    return [
        dict(path=name, bytes=len(raw), sha256=pin(raw))
        for name, raw in sorted(entries.items())
    ]


def package(batch, filename, entries, summary):
    guard()
    require(
        re.fullmatch(r"FM01-[A-Z0-9-]+", batch)
        and re.fullmatch(r"[a-z0-9-]+\.zip", filename)
    )
    require(
        entries and len(entries) < 10000 and not os.environ.get("CUDA_VISIBLE_DEVICES")
    )
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, raw in sorted(entries.items()):
            require(
                type(raw) is bytes and raw and re.fullmatch(r"[a-zA-Z0-9._/-]+", name)
            )
            path = PurePosixPath(name)
            require(
                str(path) == name and not path.is_absolute() and ".." not in path.parts
            )
            require(
                not any(
                    token in raw
                    for token in (
                        b"/tmp/spongn",
                        b"/home/c/spongn",
                        b"drive.google.com",
                        b"-----BEGIN PRIVATE KEY",
                    )
                )
            )
            info = ZipInfo(name)
            info.external_attr = 0o100600 << 16
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, raw)
    payload = buf.getvalue()
    manifest = json_bytes(
        dict(
            schema="fm-delivery/v1",
            batch_id=batch,
            files=index({filename: payload}),
            members=index(entries),
            summary=summary,
            training=False,
            release=False,
            uses=[],
        )
    )
    dest = t.directory(t.directory(PRIVATE, BASE), batch)
    require({x.name for x in dest.iterdir()} <= {filename, "manifest.json"})
    guard()
    t.put(dest, filename, payload)
    with ZipFile(BytesIO(t.read(dest, filename))) as arc:
        require(arc.namelist() == sorted(entries))
        for name, raw in entries.items():
            require(arc.read(name) == raw)
    guard()
    t.put(dest, "manifest.json", manifest)
    require(t.read(dest, "manifest.json") == manifest)
    print(batch, len(entries), len(payload), len(manifest), pin(manifest), flush=True)
