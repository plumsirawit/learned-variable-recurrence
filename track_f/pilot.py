"""Private, bounded synthetic pilot. There is no path from custody decisions to generation."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import fcntl
import json
import os
from pathlib import Path
import subprocess
import time

from track_d2.guard import check, ROOT, CUTOFF
from track_d2.replay import accepted, LEAN, runtime, sha
from track_d2.isolated import BWRAP, PIN
from track_d2.frozen import guard as frozen_guard
from . import construct as gen

WORK = ROOT / "synthetic22"
VOCAB = ROOT / "night21/screened_a/tokenizer.json"
TOKENIZER = "ba0fff413f070dc7dcc10d9cd7b2b9b29881234e78c9708ca9045403ca7d8a66"
CONTROLS = {"simp": " by simp_all", "grind": " by grind"}
LEDGER = Path(__file__).resolve().parents[1] / "reports/track_d2/ledger.tsv"


def require(value):
    if not value:
        raise ValueError("synthetic preflight")


def guard():
    check()
    frozen_guard()
    require(time.time() < CUTOFF - 320)
    for p in (WORK, Path(__file__).parent, ROOT.parent / "lvr-e-private"):
        require(not any((p / x).exists() for x in ("STOP", "REVOKED")))


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def pin(data):
    return sha256(data).hexdigest()


def write(path, data):
    raw = encode(data)
    if not path.exists():
        with path.open("xb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
    require(path.read_bytes() == raw)
    return pin(raw)


def command():
    # Init alone. No mathlib, shared storage, data files or external executables.
    args = [
        "/usr/bin/prlimit",
        "--cpu=6",
        "--as=8589934592",
        "--fsize=0",
        "--core=0",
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
    ]
    for path in ("/lib", "/lib64", LEAN, LEAN.parent.parent / "lib/lean"):
        args += ["--ro-bind", str(path), str(path)]
    return args + [
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--remount-ro",
        "/",
        "--setenv",
        "LEAN_NUM_THREADS",
        "1",
        "--setenv",
        "LEAN_SYSROOT",
        str(LEAN.parent.parent),
        "--",
        str(LEAN),
        "-j1",
        "--stdin",
    ]


def replay(head, proof):
    guard()
    source = (
        "import Init\nset_option maxHeartbeats 80000\nset_option autoImplicit false\n"
        "theorem candidate " + head + proof + "\n#print axioms candidate\n"
    )
    try:
        p = subprocess.run(
            command(),
            input=source,
            text=True,
            capture_output=True,
            env={},
            cwd=WORK,
            timeout=10,
        )
    except subprocess.TimeoutExpired:
        return "timeout"
    if (
        p.returncode == 0
        and accepted(p.stdout, "candidate")
        and not p.stderr
        and "sorry" not in p.stdout
    ):
        return "ok"
    if "error:" in p.stdout:
        return "rejected"
    raise RuntimeError("environment failure")


def evaluate(job):
    folder, idx, key = job
    guard()
    path = folder / f"row{idx}.json"
    head, proof = gen.render(key)
    require(
        all(
            s not in head + proof
            for s in ('"', "#", "--", "/-", "sorry", "admit", "unsafe")
        )
    )
    identity = dict(key=key, head=head, proof=proof, split=gen.split(key))
    if path.exists():
        row = json.loads(path.read_bytes())
        require(all(row[k] == v for k, v in identity.items()))
        return row
    outcomes = {}
    for tag, text in dict(reference=proof, **CONTROLS).items():
        status = replay(head, text)
        if status == "ok":
            require(replay(head, text) == "ok")
        outcomes[tag] = status
    row = dict(**identity, outcomes=outcomes)
    guard()
    write(path, row)
    return row


def summary(rows, tok):
    ok = [r for r in rows if r["outcomes"]["reference"] == "ok"]
    hard = [r for r in ok if "ok" not in (r["outcomes"][c] for c in CONTROLS)]
    size = lambda text: len(tok.encode(text, add_special_tokens=False).ids)
    return dict(
        families=len(rows),
        verified=len(ok),
        distinct_answers=len({r["proof"] for r in ok}),
        beyond_controls=len(hard),
        answer=sum(size(r["proof"]) for r in ok),
        beyond_answer=sum(size(r["proof"]) for r in hard),
        input=sum(size("theorem candidate " + r["head"]) for r in ok),
        outcomes={
            k: dict(Counter(r["outcomes"][k] for r in rows))
            for k in ("reference", *CONTROLS)
        },
    )


def main():
    from tokenizers import Tokenizer

    os.umask(0o077)
    guard()
    runtime()
    require(
        sha(BWRAP) == PIN
        and sha(VOCAB) == TOKENIZER
        and len(os.sched_getaffinity(0)) <= 4
    )
    WORK.mkdir(exist_ok=True)
    require(
        WORK.resolve() == WORK
        and WORK.stat().st_uid == os.getuid()
        and not WORK.stat().st_mode & 0o077
    )
    lock = (WORK / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    lines = [line.split("\t") for line in LEDGER.read_text().splitlines()[1:]]
    require(sum(float(r[3]) for r in lines) + 720 < 90 * 3600)
    require(sum(float(r[3]) for r in lines if r[1].startswith("track-f")) + 720 <= 3600)
    keys = [*gen.diagrams(4), *gen.folds(3)]
    require(len(keys) == len(set(keys)) == 48)
    split = {k: gen.split(k) for k in keys}
    design = dict(
        generator=sha(Path(gen.__file__)),
        runner=sha(Path(__file__)),
        families=split,
        lean=sha(LEAN),
        tokenizer=TOKENIZER,
        controls=CONTROLS,
        origin="Codex original synthetic",
        teacher=None,
        uses=[],
        rights="pending internal review",
        training_authorization=False,
        release=False,
    )
    folder = WORK / pin(encode(design))
    folder.mkdir(exist_ok=True)
    require(folder.resolve() == folder and not folder.stat().st_mode & 0o077)
    spec = write(folder / "plan.json", design)
    jobs = [(folder, i, k) for i, k in enumerate(keys) if split[k] == "train"]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(evaluate, jobs))
    require(len({r["head"] for r in rows}) == len(jobs))
    tok = Tokenizer.from_file(str(VOCAB))
    result = dict(
        plan=spec,
        rows=pin(encode(rows)),
        reserved=len(keys) - len(jobs),
        uses=[],
        admitted=0,
        metrics={
            d: summary([r for r in rows if r["key"].startswith(d + "/")], tok)
            for d in ["adj", "fold"]
        },
    )
    guard()
    write(folder / "receipt.json", result)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
