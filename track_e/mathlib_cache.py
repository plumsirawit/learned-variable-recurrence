"""Private resumable download of the pinned public Mathlib 4.36 master cache, no extraction."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection, HTTPException
import json
import lzma
import re
import shutil
from threading import Event
from time import monotonic
from . import economics_inventory as inv, economics_assets as assets, transport as t
from .digest_offer import check, encode, pin

HOST = "cache.mathlib.org"
PREFIX = "/mathlib4-master/f/"
REVISION = "fc4f59e577feb1a4956671bc04ac18aaaf8cd842"


def inventory(private, guard):
    guard()
    inv.verify(private, guard)
    root = (
        private
        / "direct22"
        / "quarantine"
        / inv.PACKET
        / "e-evidence-20261222-economics-cache-inventory-01"
    )
    manifest = t.read(root, "manifest.json")
    check(pin(manifest) == inv.MANIFEST)
    (f,) = json.loads(manifest)["files"]
    raw = t.read(root, f["path"])
    check(pin(raw) == f["sha256"])
    data = lzma.decompress(raw, memlimit=256 << 20)
    check(pin(data) == inv.INVENTORY)
    obj = json.loads(data)
    cache = obj["cache"]
    origin = cache["origin"]
    check(origin["source_revision"] == REVISION and origin["scope"] == "master")
    check(
        origin["endpoint"] == "https://" + HOST
        and origin["compiler"]["release"] == assets.ARCHIVE
    )
    check(origin["uses"] == cache["archives"]["uses"] == [])
    files = cache["archives"]["files"]
    check(len(files) == 9117 and sum(v["bytes"] for v in files.values()) == 460999207)
    return obj


def index(private, guard):
    return inventory(private, guard)["cache"]["archives"]["files"]


def fetch(folder, name, entry, guard, conn):
    guard()
    check(re.fullmatch(r"[0-9a-f]{16}\.ltar", name))
    size, digest = entry["bytes"], entry["sha256"]
    check(type(size) is int and 0 < size <= 4 << 20 and t.HASH.fullmatch(digest))
    if (folder / name).exists():
        data = t.read(folder, name, size)
        check(len(data) == size and pin(data) == digest)
        return False
    conn.request("GET", PREFIX + name, headers={"Accept-Encoding": "identity"})
    with conn.getresponse() as reply:
        check(reply.status == 200)
        data = reply.read(size + 1)
    guard()
    check(len(data) == size and pin(data) == digest)
    check(t.put(folder, name, data) == digest)
    return True


def download(private, guard, *, limit=9117, seconds=420, workers=6):
    return download_pinned(
        private,
        guard,
        index(private, guard),
        "mathlib436",
        REVISION,
        inv.INVENTORY,
        limit,
        seconds,
        workers,
    )


def download_pinned(
    private, guard, files, folder_name, revision, inventory_digest, limit, seconds, workers
):
    stop = monotonic() + seconds
    check(0 < limit <= len(files) and 0 < workers <= 6)
    root = t.directory(private, folder_name)
    folder = t.directory(root, "archives")
    check(shutil.disk_usage(folder).free > 2 << 30)
    names = sorted(files)[:limit]
    halted = Event()

    def worker(i):
        conn = HTTPSConnection(HOST, timeout=12)
        verified = fresh = 0
        try:
            for name in names[i::workers]:
                if halted.is_set() or monotonic() >= stop:
                    break
                try:
                    fresh += fetch(folder, name, files[name], guard, conn)
                except (HTTPException, TimeoutError, ConnectionError):
                    conn.close()
                    fresh += fetch(folder, name, files[name], guard, conn)
                verified += 1
            return verified, fresh
        except BaseException:
            halted.set()
            raise
        finally:
            conn.close()

    with ThreadPoolExecutor(workers) as pool:
        totals = list(pool.map(worker, range(workers)))
    guard()
    verified, fresh = map(sum, zip(*totals))
    print("verified", verified, "new", fresh, "requested", limit, flush=True)
    if verified == len(files):
        record = dict(
            revision=revision,
            inventory=inventory_digest,
            archives=pin(encode(files)),
            verified=verified,
            bytes=sum(x["bytes"] for x in files.values()),
            admitted=0,
            uses=[],
            training_authorization=False,
        )
        print("receipt", t.put(root, "archives.json", encode(record)), flush=True)
    return verified
