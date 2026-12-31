"""Append immutable approved token blocks. No model, benchmark or raw intake interface."""

from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
import os
import sqlite3
import struct
import tempfile

from .corpus import sha

HEADER = struct.Struct("<II")  # number of uint16 tokens, offset of first response (0 for LM)
LIMIT = 8 << 20
VERSION = "formal-shards/1"


def require(ok):
    if not ok:
        raise ValueError("invalid shard, ancestry or cursor")


def encode(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def put(root, raw):
    digest = sha256(raw).hexdigest()
    path = root / digest
    if path.exists():
        require(not path.is_symlink() and sha(path) == digest)
    else:
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
            tmp.write(raw)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.rename(tmp.name, path)
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    return digest


def _connect(root, config):
    db = sqlite3.connect(root / "catalog.sqlite", isolation_level="IMMEDIATE")
    db.executescript(
        """
        PRAGMA synchronous=FULL;
        PRAGMA cache_size=-16384;
        CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY, spec BLOB);
        CREATE TABLE IF NOT EXISTS parents (n INTEGER PRIMARY KEY, pin TEXT UNIQUE, pos INTEGER, done INTEGER);
        CREATE TABLE IF NOT EXISTS seen (key BLOB PRIMARY KEY) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS chunks (
           n INTEGER PRIMARY KEY, parent INTEGER, meta BLOB);
    """
    )
    spec = encode([VERSION, config])
    with db:
        db.execute("insert or ignore into settings values(1,?)", (spec,))
        require(db.execute("select spec from settings").fetchone() == (spec,))
    return db


def append(root, config, parents, blocks, guard=lambda: None, after_publish=lambda: None):
    """Single writer. blocks(parent index, committed byte offset) yields end offset and rows.

    Each row is (objective, exact content digest, uint16 LE bytes, first answer).
    Structural dedup happens before this interface, under the screening policy.
    Parent pins describe an ordered prefix. Reject any rewrite of that prefix.
    """
    import fcntl

    root.mkdir(mode=0o700, exist_ok=True)
    require(
        root.stat().st_uid == os.getuid()
        and not root.stat().st_mode & 0o077
        and not root.is_symlink()
    )
    require(parents and len(set(parents)) == len(parents))
    with (root / "writer.lock").open("ab") as lock, closing(_connect(root, config)) as db:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old = list(db.execute("select pin,pos,done from parents order by n"))
        require([r[0] for r in old] == parents[: len(old)])
        for i, pin in enumerate(parents):
            guard()
            if i < len(old):
                _, offset, done = old[i]
                if done:
                    continue
            else:
                with db:
                    db.execute("insert into parents values(?,?,0,0)", (i, pin))
                offset = 0
            for end, rows in blocks(i, offset):
                guard()
                require(end > offset)
                buffers = {}
                stats = {}
                with db:
                    for kind, key, raw, start in rows:
                        require(
                            kind in config["roles"]
                            and len(key) == 32
                            and 0 < len(raw) <= LIMIT
                            and len(raw) % 2 == 0
                        )
                        count = len(raw) // 2
                        require(0 <= start < count and (start == 0) == (kind == "source"))
                        stat = stats.setdefault(kind, Counter())
                        # Share identities by default. Explicit separate grants can support
                        # disjoint objective views of the same theorem.
                        scope = (
                            kind
                            if kind in ("action", "segment") or config.get("separate_views")
                            else "theorem"
                        )
                        if not db.execute(
                            "insert or ignore into seen values(?)", (scope.encode() + key,)
                        ).rowcount:
                            stat["duplicates"] += 1
                            continue
                        buf = buffers.setdefault(kind, bytearray())
                        buf.extend(HEADER.pack(count, start))
                        buf.extend(raw)
                        stat.update(
                            records=1,
                            positions=count,
                            content=count - (1 if not start else 3),
                            labels=count - start if start else 0,
                        )
                    require(stats and sum(map(len, buffers.values())) <= LIMIT * 2)
                    desc = {
                        k: dict(v, blob=put(root, buffers[k]) if k in buffers else None)
                        for k, v in stats.items()
                    }
                    after_publish()
                    db.execute("insert into chunks(parent,meta) values(?,?)", (i, encode(desc)))
                    db.execute("update parents set pos=? where n=?", (end, i))
                offset = end
            with db:
                db.execute("update parents set done=1 where n=?", (i,))
        guard()
        chunks = []
        totals = [{} for _ in parents]
        for i, b in db.execute("select parent,meta from chunks order by n"):
            desc = json.loads(b)
            for k, d in desc.items():
                blob = d["blob"]
                if blob:
                    require(sha(root / blob) == blob)
                    chunks.append([i, k, blob, d["records"]])
                totals[i].setdefault(k, Counter()).update(
                    {a: v for a, v in d.items() if a != "blob"}
                )
        manifest = dict(
            version=VERSION, config=config, parents=parents, totals=totals, chunks=chunks
        )
        return put(root, encode(manifest)), manifest


def read(root, pin, role, rank=0, world=1, cursor=None):
    """Yield (next cursor, tokens as LE bytes, first answer). Persist cursor after consumption."""
    require(len(pin) == 64 and all(c in "0123456789abcdef" for c in pin))
    raw = (root / pin).read_bytes()
    require(sha256(raw).hexdigest() == pin)
    doc = json.loads(raw)
    require(doc["version"] == VERSION and role in doc["config"]["roles"] and 0 <= rank < world)
    prefix = [pin, role, rank, world]
    chunks = [c for c in doc["chunks"] if c[1] == role][rank::world]
    j, skip = (0, 0)
    if cursor is not None:
        require(cursor[:4] == prefix and len(cursor) == 6)
        j, skip = cursor[4:]
        require(type(j) == type(skip) == int and 0 <= j <= len(chunks) and 0 <= skip)
        require(skip == 0 if j == len(chunks) else skip < chunks[j][3])
    for index in range(j, len(chunks)):
        _, _, blob, n = chunks[index]
        raw = (root / blob).read_bytes()
        require(sha256(raw).hexdigest() == blob)
        pos = 0
        for row in range(n):
            require(pos + HEADER.size <= len(raw))
            size, start = HEADER.unpack_from(raw, pos)
            pos += HEADER.size
            end = pos + size * 2
            require(end <= len(raw) and start < size and (start == 0) == (role == "source"))
            if row >= skip:
                nxt = [index, row + 1] if row + 1 < n else [index + 1, 0]
                yield prefix + nxt, raw[pos:end], start
            pos = end
        require(pos == len(raw))
        skip = 0
