"""Cold prefix calibration and two-pass certification of exact trusted training source."""

import argparse
import concurrent.futures
from collections import Counter
from functools import lru_cache
from hashlib import sha1
import json
import re
import subprocess
import time

from .corpus import sha
from .frontier import A, W, ROOT, NAME, MANIFEST, inputs, digest, check

LEAN = ROOT / "lean-4.37.0-rc2-linux/bin/lean"
LIBS = (W / "lean.path").read_text().strip() if (W / "lean.path").exists() else ""
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}
AX = re.compile(
    r"^'([^'\n]+(?:'[^\n]*)?)' (?:does not depend on any axioms|depends on axioms: \[([^\]]*)\])[ \t]*$",
    re.M,
)
SAFE = ("rfl", "simp", "aesop", "grind", "omega", "assumption", "trivial", "ring")


def validate(doc, pin):
    raw = doc["raw"].encode()
    if (doc["path"], doc["oid"]) != tuple(pin[:2]) or sha1(
        f"blob {len(raw)}\0".encode() + raw
    ).hexdigest() != doc["oid"]:
        raise ValueError("source mismatch")
    lines = doc["raw"].splitlines(True)
    for r in doc["decls"]:
        text = r["head"] + r["body"]
        n = r["line"] - 1
        if (
            digest(text) != r["id"]
            or NAME.match(text)[1] != r["name"]
            or "".join(lines[n : n + len(text.splitlines())]).rstrip() != text
        ):
            raise ValueError("span drift")
    return lines


def accepted(log, name):
    rows = [ax for n, ax in AX.findall(log) if n == name or n.endswith("." + name)]
    return len(rows) == 1 and (not rows[0] or {a.strip() for a in rows[0].split(",")} <= ALLOWED)


@lru_cache(maxsize=1)
def runtime():
    root = W / "runtime"
    pins = {
        LEAN: "d42bdbe506509e88ecadfef183c0df6f55ddb4dd0c7a9933cb224000c0688490",
        root / "lake-manifest.json": "1248d33d3a6dcea8891d2144373c3b22d608df2f414a1efac9eb9050a8aa5b65",
        root
        / ".lake/build/lib/lean/Mathlib.olean": "acd329c483c336eb1b309e66cd39d0625426fe1d629f9b5091cffe6d431cc275",
        A.parent
        / "meta/lake-manifest.json": "04fc3dc6cfdc6478ce64e185511c0fbfea45b83c55338234e9e8c39c744357aa",
        W / "lean.path": "049288d1f56dff3dca57f1c3e59037aebc2c9b87b3f36d9bfbe07c72c9f395ec",
    }
    if any(sha(p) != h for p, h in pins.items()) or LIBS != (W / "lean.path").read_text().strip():
        raise ValueError("compiler mismatch")
    packages = json.loads((A.parent / "meta/lake-manifest.json").read_text())["packages"]
    for package in packages:
        folder = root if package["name"] == "mathlib" else root / ".lake/packages" / package["name"]
        if (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=folder, text=True).strip()
            != package["rev"]
        ):
            raise ValueError("dependency drift")
    return len(packages)


def run(text):
    check()
    runtime()
    start = time.monotonic()
    try:
        p = subprocess.run(
            ["prlimit", "--as=34359738368", "--", str(LEAN), "-j1", "--stdin"],
            input=text,
            text=True,
            cwd=W,
            env=dict(LEAN_PATH=LIBS, PATH=str(LEAN.parent) + ":/usr/bin:/bin"),
            capture_output=True,
            timeout=90,
        )
        log = p.stdout + p.stderr
        status = "error" if p.returncode else ("admission" if "sorry" in log else "clean")
    except subprocess.TimeoutExpired:
        status, log = "timeout", ""
    return (
        dict(status=status, seconds=time.monotonic() - start, source=digest(text), log=digest(log)),
        log,
    )


def fresh(r):
    return "dTwo_" + r["id"][:20]


def rename(r):
    m = NAME.match(r["head"])
    return r["head"][: m.start(1)] + fresh(r) + r["head"][m.end(1) :]


def prefix(lines, r, action=None, new=False, preserve=False):
    if action is not None and action not in SAFE:
        raise ValueError("outside symbolic grammar")
    name = fresh(r) if new else r["name"]
    head = rename(r) if new else r["head"]
    if new and preserve:
        name = r["name"] + "_" + fresh(r)
        m = NAME.match(r["head"])
        head = r["head"][: m.start(1)] + name + r["head"][m.end(1) :]
    body = " by " + action if action else r["body"]
    return "".join(lines[: r["line"] - 1]) + head + body + "\n#print axioms " + name + "\n", name


def instrument(lines, rows, new):
    src = list(lines)
    rows = sorted(rows, key=lambda r: r["line"])
    for r in reversed(rows):
        i = r["line"] - 1
        if new:
            # Keep the original declaration's docstrings, attributes and local
            # variable scopes attached to it. Duplicate only simple scoped commands.
            at = i
            scopes = []
            while at:
                prev = lines[at - 1].strip()
                if prev.endswith("-/"):
                    at -= 1
                    while at and "/-" not in lines[at]:
                        at -= 1
                elif prev.startswith("@[") or prev.startswith("--"):
                    at -= 1
                elif prev.endswith(" in"):
                    at -= 1
                    scopes.insert(0, lines[at])
                else:
                    break
            src[at] = (
                "".join(scopes) + rename(r) + r["body"] + "\n#print axioms " + fresh(r) + "\n" + src[at]
            )
        else:
            j = i + len((r["head"] + r["body"]).splitlines()) - 1
            src[j] = src[j].rstrip() + "\n#print axioms " + r["name"] + "\n"
    return "".join(src)


def module(item):
    path, pin, dest = item
    doc = json.loads(path.read_text())
    rows = doc["decls"]
    lines = validate(doc, pin)
    results = []
    good = {r["id"] for r in rows}
    for new in (False, True):
        record, log = run(instrument(lines, rows, new))
        results.append(record)
        if record["status"] != "clean":
            good.clear()
            break
        good.intersection_update(
            [r["id"] for r in rows if accepted(log, fresh(r) if new else r["name"])]
        )
    row = dict(oid=doc["oid"], checks=results, passed=sorted(good), count=len(rows))
    with (dest / path.name).open("x") as f:
        json.dump(row, f)
    return row


def challenge(item):
    lines, r = item
    source, name = prefix(lines, r)
    results = []
    for text, who in [(source, name), prefix(lines, r, new=True)]:
        row, log = run(text)
        results.append(row["status"] == "clean" and accepted(log, who))
    return results


def calibration(items):
    challenges = []
    for path, pin, _ in items[:24]:
        doc = json.loads(path.read_text())
        challenges.append((validate(doc, pin), doc["decls"][0]))
    lines, r = challenges[0]
    for bad in ("sorry", "exact " + r["name"], "exact False.elim True.intro"):
        name = r["name"]
        text = (
            "".join(lines[: r["line"] - 1]) + r["head"] + " by " + bad + "\n#print axioms " + name + "\n"
        )
        row, log = run(text)
        if row["status"] == "clean" and accepted(log, name):
            raise RuntimeError("false positive")
        print(json.dumps(dict(negative=row["status"])), flush=True)
    prior = None
    for workers in (1, 8, 24):
        start = time.monotonic()
        with concurrent.futures.ThreadPoolExecutor(workers) as pool:
            verdicts = list(pool.map(challenge, challenges))
        seconds = time.monotonic() - start
        print(
            json.dumps(
                dict(
                    workers=workers,
                    seconds=seconds,
                    per_s=48 / seconds,
                    pairs=Counter(str(x) for x in verdicts),
                )
            ),
            flush=True,
        )
        if (prior and prior != verdicts) or sum(all(x) for x in verdicts) < 20:
            raise ValueError("replay mismatch")
        prior = verdicts


def main(dest, mode):
    check()
    pins = inputs(MANIFEST)
    items = []
    for p in sorted((W / "modules").glob("*.json")):
        d = json.loads(p.read_text())
        if d["group"] == "sft" and d["decls"]:
            items.append((p, pins[int(p.stem)], dest))
    if mode == "calibrate":
        return calibration(items)
    dest.mkdir(mode=0o700)
    if mode == "canary":
        items = items[:12]
    counts = Counter()
    start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(32) as pool:
        for i, rec in enumerate(pool.map(module, items)):
            counts.update(attempts=len(rec["checks"]), proofs=rec["count"], verified=len(rec["passed"]))
            counts.update(c["status"] for c in rec["checks"])
            if i % 100 == 99:
                print(i + 1, counts, flush=True)
    print(json.dumps(dict(counts, files=len(items), seconds=time.monotonic() - start)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["canary", "full", "calibrate"])
    a = parser.parse_args()
    main(W / (a.mode + "-v3"), a.mode)
