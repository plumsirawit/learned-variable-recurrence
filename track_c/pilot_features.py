"""Isolated Lean sidecar. Check direct proof positions and measure C21 features."""
from collections import defaultdict
from pathlib import Path
import json
import os
import re
import subprocess
import time

from prefix import MODULE, ASSIGN, HEAD
from site_guard import patch_safe

HERE = Path(__file__).resolve().parent


class CompileError(RuntimeError):
    def __init__(self, log):
        self.log = log
        self.errors = [s[:320] for s in log.splitlines() if re.search(r"\.lean:\d+:\d+: error", s)]
        super().__init__(self.errors[:4] or log[-600:])


def run_lean(m4, tmp, args, euler, source=False):
    env = dict(m4.ENV, LEAN_PATH=os.pathsep.join(filter(None, [str(tmp), m4.ENV.get("LEAN_PATH")])))
    command = [] if euler else ["lake", "env"]
    cwd = tmp if euler else Path(m4.LEAN) / "prover"
    root = tmp / "source" if source else tmp
    proc = subprocess.run(command + ["lean", "-j1", f"--root={root}", *args],
                          cwd=cwd, env=env, capture_output=True, text=True, timeout=300)
    if proc.returncode:
        raise CompileError(proc.stdout + proc.stderr)
    return proc.stdout


def build(m4, tmp, euler):
    src = tmp / "TrackCProbe.lean"
    src.write_text((HERE / "ProofSpan.lean").read_text() + "\n" +
                   (HERE / "PilotFeature.lean.in").read_text())
    run_lean(m4, tmp, ["-o", str(src.with_suffix(".olean")), str(src)], euler)


def edits(text, selected):
    # Each insertion is before the first tactic. No line-number changes in the original file.
    patched, sites = patch_safe(text)
    insertions = [(MODULE.search(text).end(), "\npublic meta import TrackCProbe")]
    expected = {}
    for m in HEAD.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        if line not in sites:
            continue
        j = text.index(":=", m.end())
        by_end = ASSIGN.match(text, j).end()
        ws = re.match(r"\s*", text[by_end:])[0]
        token = (" " if "\n" not in ws else ws) + f"trackCProbe {line}"
        if "\n" not in ws:
            token += ";"
        shift = sum(len(s.encode()) for _, s in insertions)
        ident, assign, body = [len(text[:i].encode()) + shift for i in (m.start(1), j, by_end - 2)]
        insertions.append((by_end, token))
        if line in selected:
            expected[line] = (ident, assign, body, by_end + len(ws), shift + len(token.encode()))
    check = text
    for i, token in reversed(insertions):
        check = check[:i] + token + check[i:]
    if check != patched or expected.keys() != selected:
        raise ValueError("source patch mismatch")
    return patched, expected


def bounds(text, start, tail_byte):
    def point(i):
        return (1 + text.count("\n", 0, i), i - text.rfind("\n", 0, i) - 1)
    end = len(text.encode()[:tail_byte].decode())
    return point(start), point(end)


def observer_prefix(patched, expected, error):
    ident, assign, body, _, _ = expected[max(expected)]
    matches = [json.loads(s[5:]) for s in error.log.splitlines() if s.startswith("SPAN ")]
    matches = [s for s in matches if s["id"] == ident]
    if len(matches) != 1 or not error.errors:
        raise error
    row = matches[0]
    if not (row["direct"] and row["assign"] == assign and row["body"] == body
            and row["tail"] is not None and body < row["tail"] < len(patched.encode())):
        raise error
    prefix = patched.encode()[:row["tail"]].decode()
    first_error = min(int(re.search(r"\.lean:(\d+):", x)[1]) for x in error.errors)
    if first_error <= prefix.count("\n") + 1:
        raise error
    return prefix + "\n"


def extract(m4, tmp, rel, selected, euler):
    started = time.monotonic()
    text = (m4.MATHLIB / rel).read_text()
    patched, expected = edits(text, selected)
    src = tmp / "source" / rel
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text(patched)
    args = ["-DElab.async=false", str(src)]
    retry = None
    try:
        log = run_lean(m4, tmp, args, euler, source=True)
    except CompileError as err:
        # Never consume feature values from a failed elaboration. A later declaration
        # may fail in the instrumented copy. Recompile through the last selected proof.
        prefix = observer_prefix(patched, expected, err)
        src.write_text(prefix)
        retry = dict(through_line=max(selected), errors=err.errors)
        log = run_lean(m4, tmp, args, euler, source=True)
    spans, features = defaultdict(list), defaultdict(list)
    for line in log.splitlines():
        if line.startswith("SPAN "):
            row = json.loads(line[5:])
            spans[row["id"]].append(row)
        if line.startswith("FEATURE "):
            row = json.loads(line[8:])
            features[row["line"]].append(row)
    observed = {}
    for line, (ident, assign, body, start, shift) in expected.items():
        if len(spans[ident]) != 1 or len(features[line]) != 1:
            continue
        span = spans[ident][0]
        if not (span["direct"] and span["assign"] == assign and span["body"] == body
                and span["tail"] is not None):
            continue
        pos, end = bounds(text, start, span["tail"] - shift)
        observed[line] = dict(features[line][0], pos=pos, end=end, observer_retry=retry)
    return observed, time.monotonic() - started
