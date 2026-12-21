"""Formal-only front end for pinned, approved Mathlib source. No external inputs."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import re
import subprocess
import sys
import time

from .corpus import sha, HERE
from .frontier import ROOT, MANIFEST, inputs, check, digest, split
from .replay import runtime, validate, LIBS, LEAN

F = ROOT / "f2"
REPORT = HERE.parent / "reports/track_d2/f2"
BAD = re.compile(
    r"(?i)\b(?:sorry|admit|sorryAx|axiom|unsafe|native_decide|run_tac|set_option|implemented_by|initialize|elab|macro|syntax|partial|panic|trace|debug|error|warning|failed|timeout|diagnostic|putnam|proofnet)\b|mini.?f2f|\x00|\ufffd|[\u202a-\u202e\u2066-\u2069]|\x60|#|\.\.\.|⋯|…|⟪|https?://|\?m\."
)
QID = re.compile(r"«[^«»]*»")


def clean(text):
    """Preserve byte offsets and newlines. Reject literals and ambiguous quotations."""
    if not any(k in text for k in ("--", "/-", "-/", "«", "»", '"')):
        if BAD.search(text) or re.search(r"(?<![\w'])'(?:\\.|[^\n])'", text):
            return None
        return text
    out = bytearray(text.encode())
    i = 0
    while i < len(out):
        if out[i : i + 2] == b"--":
            end = out.find(b"\n", i)
            end = len(out) if end < 0 else end
        elif out[i : i + 2] == b"/-":
            j = i + 2
            depth = 1
            while depth and j < len(out):
                pair = out[j : j + 2]
                depth += (pair == b"/-") - (pair == b"-/")
                j += 2 if pair in (b"/-", b"-/") else 1
            if depth:
                return None
            end = j
        elif out[i : i + 2] == "«".encode():
            j = out.find("»".encode(), i + 2)
            if j < 0 or not re.fullmatch(r"[\w'.₀-₉]+", out[i + 2 : j].decode()):
                return None
            i = j + 2
            continue
        elif out[i] == 34 or out[i : i + 2] == "»".encode() or out[i : i + 2] == b"-/":
            return None
        else:
            i += 1
            continue
        for j in range(i, end):
            if out[j] not in (9, 10, 13):
                out[j] = 32
        i = end
    s = out.decode()
    if BAD.search(s) or re.search(r"(?<![\w'])'(?:\\.|[^\n])'", s):
        return None
    return s


def render(doc):
    raw = doc["raw"].encode()
    alt = bytearray(raw)
    offsets = [0]
    for line in doc["raw"].splitlines(True):
        offsets.append(offsets[-1] + len(line.encode()))
    kept = {}
    for r in doc["decls"]:
        s = r["head"] + r["body"]
        t = clean(s)
        if t is None:
            continue
        a = offsets[r["line"] - 1]
        b = a + len(s.encode())
        if raw[a:b] != s.encode():
            raise ValueError("boundary")
        alt[a:b] = t.encode()
        kept[r["id"]] = (a, b, t)
    return alt.decode(), kept


def read(path, pins):
    doc = json.loads(path.read_text())
    if doc["group"] != split(doc["path"]) or doc["group"] not in {"sft", "dense"}:
        raise ValueError("split")
    validate(doc, pins[int(path.stem)])
    return doc


def parse(source, alt):
    if "\0" in source + alt:
        raise ValueError("NUL")
    lib = LEAN.parent.parent
    env = dict(
        LEAN_SYSROOT=str(lib),
        LEAN_PATH=LIBS,
        LEAN_NUM_THREADS="1",
        PATH=str(LEAN.parent) + ":/usr/bin:/bin",
    )
    try:
        p = subprocess.run(
            ["prlimit", "--as=34359738368", "--", str(F / "parse")],
            cwd=F,
            env=env,
            input=source + "\0" + alt,
            text=True,
            capture_output=True,
            timeout=100,
        )
    except subprocess.TimeoutExpired:
        return "timeout", []
    if p.returncode or not re.search(r"^F2_CHECKED \d+\s*$", p.stdout, re.M):
        return "failure", []
    return "ok", [
        (int(a), int(b), k) for a, b, k in re.findall(r"^F2_RANGE (\d+) (\d+) (\S+)$", p.stdout, re.M)
    ]


def scan(item):
    path, pins, dest = item
    check()
    doc = read(path, pins)
    alt, kept = render(doc)
    status, ranges = parse(doc["raw"], alt)
    allowed = []
    definitions = []
    body = alt.encode()
    counts = Counter({status: 1})
    if status == "ok":
        intervals = {b: a for a, b, k in ranges if k in ("lemma", "Lean.Parser.Command.theorem")}
        for uid, (a, b, t) in kept.items():
            if intervals.get(b, a + 1) <= a:
                allowed.append(uid)
                counts["removed_comments"] += int(t != doc["raw"].encode()[a:b].decode())
            else:
                counts["unmatched"] += 1
        if doc["group"] == "dense":
            for a, b, k in ranges:
                if k not in (
                    "Lean.Parser.Command.definition",
                    "Lean.Parser.Command.abbrev",
                    "Lean.Parser.Command.structure",
                    "Lean.Parser.Command.inductive",
                ):
                    continue
                s = body[a:b].decode()
                if clean(s) == s and s.startswith(("def ", "abbrev ", "structure ", "inductive ")):
                    definitions.append([a, b])
    counts.update(eligible=len(allowed), definitions=len(definitions), decls=len(doc["decls"]))
    rec = dict(oid=doc["oid"], alt=digest(alt), status=status, allowed=allowed, defs=definitions)
    with (dest / path.name).open("x") as f:
        json.dump(rec, f)
    return counts


def main(sample):
    check()
    runtime()
    pins = inputs(MANIFEST)
    paths = sorted((F / "input").glob("*.json"))
    if len(paths) != 3547:
        raise ValueError("partition incomplete")
    if sample:
        paths = paths[:16]
    dest = F / ("canary" if sample else "parsed")
    dest.mkdir(mode=0o700)
    start = time.monotonic()
    counts = Counter()
    with ThreadPoolExecutor(32) as pool:
        for i, c in enumerate(pool.map(scan, ((path, pins, dest) for path in paths))):
            counts.update(c)
            if i % 250 == 249:
                print(i + 1, counts, flush=True)
    print(
        json.dumps(
            dict(
                counts,
                seconds=time.monotonic() - start,
                parser=sha(F / "parse"),
                source=sha(HERE / "F2.lean"),
            )
        )
    )


if __name__ == "__main__":
    main(sys.argv[1:] == ["sample"])
