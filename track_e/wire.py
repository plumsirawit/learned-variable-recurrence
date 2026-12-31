"""Strict consumer profile of track-e/v1. Unspecified layouts fail closed."""

import json
import os
import re
import stat
from hashlib import sha256
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

CONTRACT = "8cf27013e69a922f1c8f3128ed84b4327a01ebd5e1fd05d09741dc36f2dfcef6"
BATCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
COMMIT = re.compile(r"[a-f0-9]{40}")
HASH = re.compile(r"[a-f0-9]{64}")
MAX_ROWS = 50000
LIMIT = 64 << 20
EXAMPLE = "example_id family_id environment_id kind input_lean problem_id proof_id target_lean"
AUDIT = """example_id source_id source_revision location rights permitted_use split exclusion teacher
semantic_review original_sha256 rendered_sha256 context_sha256 checker_environment result axioms receipt_sha256"""
FILES = {"examples.parquet": EXAMPLE.split(), "audit.parquet": AUDIT.split()}
INVENTORY = sorted([*FILES, "evidence.json"])
NULLABLE = set("problem_id proof_id target_lean".split())
USES = dict(source="lm", statement="search", proof="proof", segment="segment", transition="transition")


class Reject(ValueError):
    """Static reason codes only. Never expose payloads through exception text."""


def require(ok, reason):
    if not ok:
        raise Reject(reason)


def canonical(obj):
    return json.dumps(
        obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def digest(data):
    return sha256(data).hexdigest()


def identity(obj):
    return digest(canonical(obj))


def parse(data):
    def strict(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate_field")
        return result

    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=strict)
        canonical(obj)
        return obj
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise Reject("invalid_json") from exc


def exact(obj, keys):
    require(type(obj) == dict and set(obj) == set(keys.split()), "schema")


def matches(rx, s):
    return type(s) == str and bool(rx.fullmatch(s))


def private(path):
    s = Path(path).lstat()
    require(
        stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid() and not s.st_mode & 0o077, "unsafe_directory"
    )


def read_at(fd, name, limit):
    handle = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(handle, "rb") as f:
        s = os.fstat(f.fileno())
        require(
            stat.S_ISREG(s.st_mode)
            and s.st_nlink == 1
            and s.st_uid == os.getuid()
            and not s.st_mode & 0o077
            and 0 < s.st_size <= limit,
            "unsafe_file",
        )
        data = f.read(limit + 1)
        require(len(data) == s.st_size, "size")
        return data


def manifest(data, offer):
    return _manifest(data, offer, None)


def released_manifest(data, offer, environment):
    """Only for a known released compiler and library pair from the validated evidence."""
    require(type(environment) is list and len(environment) == 2 and
            all(type(x) is dict and x for x in environment), "released_environment")
    return _manifest(data, offer, environment)


def _manifest(data, offer, released):
    require(digest(data) == offer["sha256"], "manifest_digest")
    m = parse(data)
    exact(
        m,
        "schema batch_id kind producer_commit supersedes source_revisions environment_pins split_policy_id exclusion_digest render_policy_id counts files",
    )
    require(m["schema"] == "track-e/v1" and m["kind"] in ("fixture", "pilot", "expansion"), "version")
    require(
        m["batch_id"] == offer["batch_id"]
        and m["producer_commit"] == offer["producer_commit"]
        and m["kind"] == offer["kind"],
        "offer_mismatch",
    )
    require(
        m["supersedes"] is None
        or (matches(BATCH, m["supersedes"]) and m["supersedes"] != m["batch_id"]),
        "supersedes",
    )
    require(canonical(m) + b"\n" == data, "canonical")
    if released is not None:
        require(m["environment_pins"] == {"environment-v1-" + identity(released): released},
                "released_environment")
    for field, typ in [("source_revisions", str), ("environment_pins", dict if released is None else list)]:
        d = m[field]
        require(type(d) == dict and d and all(k and type(v) == typ and v for k, v in d.items()), "pins")
    for env, pin in m["environment_pins"].items():
        require(env == "environment-v1-" + identity(pin), "environment")
    require(
        matches(HASH, m["exclusion_digest"])
        and all(matches(BATCH, m[k]) for k in ("split_policy_id", "render_policy_id")),
        "policy",
    )
    require(
        type(m["counts"]) == dict
        and m["counts"]
        and set(m["counts"]) == set(USES) | {"families"}
        and all(type(n) == int and n >= 0 for n in m["counts"].values()),
        "counts",
    )
    n = sum(m["counts"][k] for k in USES)
    require(
        0 < n <= MAX_ROWS and type(m["files"]) == list and len(m["files"]) == len(INVENTORY), "files"
    )
    names = set()
    for f in m["files"]:
        exact(f, "path sha256 bytes rows")
        require(type(f["path"]) == str and f["path"] in INVENTORY and f["path"] not in names, "path")
        names.add(f["path"])
        require(
            matches(HASH, f["sha256"])
            and type(f["bytes"]) == int
            and 0 < f["bytes"] <= LIMIT
            and type(f["rows"]) == int
            and f["rows"] == n,
            "file_metadata",
        )
    require([f["path"] for f in m["files"]] == INVENTORY, "file_order")
    return m


def verify_offer(o):
    extra = "" if o.get("kind") == "fixture" else " rights_sha256"
    exact(o, "batch_id sha256 kind producer_commit offer_commit contract_digest" + extra)
    if extra:
        require(matches(HASH, o["rights_sha256"]), "sidecar_pin")
    require(
        matches(BATCH, o["batch_id"])
        and matches(HASH, o["sha256"])
        and o["contract_digest"] == CONTRACT
        and matches(COMMIT, o["producer_commit"])
        and matches(COMMIT, o["offer_commit"])
        and o["kind"] in ("fixture", "pilot", "expansion"),
        "offer",
    )


def receive(path, offer):
    verify_offer(offer)
    private(path)
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        raw = read_at(fd, "manifest.json", 1 << 20)
        m = manifest(raw, offer)
        require(set(os.listdir(fd)) == set(INVENTORY) | {"manifest.json"}, "extra_file")
        data = {}
        for item in m["files"]:
            name = item["path"]
            content = read_at(fd, name, item["bytes"])
            require(len(content) == item["bytes"] and digest(content) == item["sha256"], "shard_digest")
            data[name] = content
        if m["kind"] != "fixture":
            sibling = os.open("..", os.O_DIRECTORY | os.O_RDONLY, dir_fd=fd)
            try:
                side = read_at(sibling, m["batch_id"] + ".rights.json", LIMIT)
                require(digest(side) == offer["rights_sha256"], "sidecar_digest")
                data["rights.json"] = side
            finally:
                os.close(sibling)
        return m, dict(data, **{"manifest.json": raw})
    finally:
        os.close(fd)


def rows(content, name, count):
    p = pq.ParquetFile(
        pa.BufferReader(content), thrift_string_size_limit=1 << 20, thrift_container_size_limit=10000
    )
    require(
        p.metadata.num_rows == count
        and p.num_row_groups <= 1024
        and sum(p.metadata.row_group(i).total_byte_size for i in range(p.num_row_groups)) <= 4 * LIMIT,
        "parquet_size",
    )
    schema = p.schema_arrow
    require(
        schema.names == FILES[name]
        and not schema.metadata
        and all(
            f.type == pa.string() and f.nullable == (f.name in NULLABLE) and not f.metadata
            for f in schema
        ),
        "columns",
    )
    result = {}
    total = 0
    for chunk in p.iter_batches(batch_size=256, use_threads=False):
        total += chunk.nbytes
        require(total <= 4 * LIMIT, "expanded_size")
        for r in chunk.to_pylist():
            require(
                all(
                    (v is None and k in NULLABLE)
                    or (isinstance(v, str) and 0 < len(v) <= 64000 and v.strip() and "\x00" not in v)
                    for k, v in r.items()
                ),
                "null_or_empty",
            )
            key = r["example_id"]
            require(key not in result, "duplicate_id")
            result[key] = r
    require(len(result) == count and list(result) == sorted(result), "row_count_or_order")
    return result
