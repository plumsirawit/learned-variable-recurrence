"""Aggregate parser census of ordinary post-pin Mathlib. No proof search or model."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import unicodedata
from .full_tree import BASE, WORK, git, modules
from .limits import check, room
from ..cpu_budget import require, reserve
from ..custody_return import immutable
from ..custody_run import private, Z
from ..isolated import BWRAP, PIN, LIBS, TOOLCHAIN
from ..replay import runtime
from ..corpus import sha
from ..custody.features import h, encode

LAST = "81afe3a0946c01d15986110352287a067ed4f2e4"
REPO = WORK / "same-lock-v2.git"
PARSER = "4d9018104d0e5026fafd73080804ec3f062daaf8dbee83bb96b4a2d7afafa735"


def command():
    check()
    runtime()
    exe = private(Z / "build/Surface")
    require(sha(exe) == PARSER and sha(BWRAP) == PIN and not (Z / "STOP").exists())
    cmd = [
        "/usr/bin/prlimit",
        "--core=0",
        "--as=34359738368",
        "--cpu=400",
        "--",
        str(BWRAP),
        "--die-with-parent",
        "--new-session",
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--cap-drop",
        "ALL",
        "--clearenv",
        "--tmpfs",
        "/tmp",
    ]
    for p in ["/usr", "/lib", "/lib64", *LIBS.split(":")]:
        if Path(p).is_dir() and Path(p).is_absolute():
            cmd.extend(["--ro-bind", p, p])
    return cmd + [
        "--ro-bind",
        str(exe),
        "/parser",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--chdir",
        "/tmp",
        "--remount-ro",
        "/",
        "--setenv",
        "LEAN_NUM_THREADS",
        "1",
        "--setenv",
        "LEAN_SYSROOT",
        str(TOOLCHAIN),
        "--setenv",
        "LEAN_PATH",
        LIBS,
        "--",
        "/parser",
    ]


def scan(cmd, oids):
    facts = {}
    with sp.Popen(
        ["git", "--no-replace-objects", "-C", str(REPO), "cat-file", "--batch"],
        stdin=sp.PIPE,
        stdout=sp.PIPE,
    ) as gitproc, sp.Popen(
        cmd, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.DEVNULL
    ) as parser:
        try:
            for i, oid in enumerate(oids):
                if i % 16 == 0:
                    check()
                    require(not (Z / "STOP").exists())
                gitproc.stdin.write(oid.encode() + b"\n")
                gitproc.stdin.flush()
                received, kind, size = gitproc.stdout.readline().decode().split()
                require(received == oid and kind == "blob" and 0 < int(size) < 32 << 20)
                raw = gitproc.stdout.read(int(size))
                require(len(raw) == int(size) and gitproc.stdout.read(1) == b"\n")
                parser.stdin.write(encode(raw.decode()) + b"\n")
                parser.stdin.flush()
                reply = parser.stdout.readline()
                require(reply)
                errors, rows = json.loads(reply)
                facts[oid] = (
                    errors,
                    [h([unicodedata.normalize("NFC", x) for x in row]) for row in rows],
                )
        finally:
            gitproc.stdin.close()
            parser.stdin.close()
        require(gitproc.wait() == 0 and parser.wait() == 0)
    return facts


def run(dest):
    check()
    room(256 << 20)
    commits = (
        git(REPO, "rev-list", "--first-parent", "--reverse", BASE + ".." + LAST)
        .decode()
        .split()
    )
    require(
        len(commits) == 135
        and git(REPO, "rev-parse", commits[0] + "^").decode().strip() == BASE
    )
    require(
        not git(
            REPO,
            "rev-list",
            BASE + ".." + LAST,
            "--",
            "lean-toolchain",
            "lake-manifest.json",
        )
    )
    base = modules(REPO, BASE)
    require(len(base) == 8743)
    blobs = set(base.values())
    changed = {}
    for rev in commits:
        check()
        raw = git(
            REPO,
            "diff-tree",
            "-r",
            "--no-renames",
            "--raw",
            "--no-abbrev",
            "-z",
            "--no-commit-id",
            rev + "^",
            rev,
            "--",
            "Mathlib/",
        )
        fields = raw.split(b"\0")[:-1]
        paths = {}
        for meta, path in zip(fields[::2], fields[1::2], strict=True):
            if path.endswith(b".lean"):
                _, mode, _, oid, op = meta.decode().split()
                if op != "D":
                    require(mode == "100644" and op in ("A", "M"))
                    paths[path.decode()] = oid
                    blobs.add(oid)
        changed[rev] = paths
    facts = {}
    cmd = command()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(lambda i: scan(cmd, sorted(blobs)[i::4]), range(4)):
            facts.update(result)
    require(set(facts) == blobs)
    old = {v for oid in base.values() for v in facts[oid][1]}
    introduced = {}
    for rev, paths in changed.items():
        for path, oid in sorted(paths.items()):
            for v in facts[oid][1]:
                if v not in old:
                    introduced.setdefault(v, [rev, path, oid])
    end = modules(REPO, LAST)
    final = Counter(v for oid in end.values() for v in facts[oid][1] if v not in old)
    require(set(final) <= introduced.keys())
    clean = set()
    for v, n in final.items():
        _, path, initial = introduced[v]
        if n == 1 and path in end and not facts[initial][0]:
            errors, signatures = facts[end[path]]
            if not errors and v in signatures:
                clean.add(v)
    data = dict(
        first_in_window=introduced,
        survivors=sorted(final),
        clean_singletons=sorted(clean),
        base=BASE,
        through=LAST,
        parser=PARSER,
        uses=[],
    )
    check()
    immutable(dest / "first.json", encode(data) + b"\n")
    counts = dict(
        base=BASE,
        through=LAST,
        commits=len(commits),
        source_blobs=len(blobs),
        base_files_with_parse_diagnostics=sum(bool(facts[o][0]) for o in base.values()),
        base_distinct_parsed_signatures=len(old),
        first_seen_since_base=len(introduced),
        present_at_end=len(final),
        single_occurrence_clean_same_path=len(clean),
        modules=len({introduced[v][1] for v in clean}),
        parser=PARSER,
        manifest=sha(dest / "first.json"),
        evaluation_grants=0,
        scoring=False,
    )
    immutable(
        dest / "aggregate.json",
        (json.dumps(counts, indent=2, sort_keys=True) + "\n").encode(),
    )
    print(counts)


if __name__ == "__main__":
    os.umask(0o077)
    (n,) = sys.argv[1:]
    require(n.isdigit())
    with reserve("pc_chronology" + n, 460, 8):
        check(460)
        dest = WORK / ("chrono-v2-" + n)
        dest.mkdir(mode=0o700)
        run(dest)
