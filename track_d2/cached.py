"""Sequential prefix observations from a private Lean worker per trusted declaration."""

import asyncio
from collections import Counter
import json
from pathlib import Path
import sys

from . import boundary, cached_build, initial
from .corpus import sha
from .f2_data import goal
from .frontier import digest
from .night import active, OUT
from .release import stamp
from .release_audit import write
from .replay import LEAN, LIBS, runtime

BIN = OUT / "cached1/cached"
BUILD = "0f0f462187ce8762a5f51f3c9927eea82f86a1404108dd58c3856efd97e32dd7"
SRC = "1c74ef6437f5eb09265eb133b0134568ac026bbb915af776d86bf4695cd06087"


async def talk(p, name, raw, ends):
    received = []
    begin = 0
    for stop in ends:
        active()
        if not begin < stop < len(raw):
            raise ValueError("bounds")
        delta = raw[begin:stop].decode()
        # Each input is withheld until the preceding reply. Stop before the final action.
        p.stdin.write((json.dumps(delta, ensure_ascii=False) + "\n").encode())
        await p.stdin.drain()
        events = []
        while True:
            line = await p.stdout.readline()
            if not line:
                return "incomplete", received
            if line == b"D2_UNSOLVED\n":
                break
            if line.startswith(b"D2_BOUNDARY "):
                events.append(json.loads(line.removeprefix(b"D2_BOUNDARY ")))
        if len(events) != 1:
            return "event", received
        e = events[0]
        if e["name"] != name and not e["name"].endswith("." + name):
            return "name", received
        display = e["before"].strip()
        if not goal(display) or not e["goals"]:
            return "filter", received
        received.append([digest(raw[:stop].decode()), e["goals"], digest(display)])
        begin = stop
    p.stdin.close()
    if await p.stdout.read() or await p.wait() != 0:
        return "unclean", received
    return "complete", received


async def run(name, raw, ends):
    active()
    if sha(BIN) != BUILD or not ends:
        raise ValueError("binary")
    pipe = asyncio.subprocess.PIPE
    p = await asyncio.create_subprocess_exec(
        "prlimit",
        "--as=34359738368",
        "--cpu=130",
        "--",
        str(BIN),
        cwd=OUT,
        stdin=pipe,
        stdout=pipe,
        stderr=pipe,
        limit=1 << 20,
        env=dict(
            LEAN_SYSROOT=str(LEAN.parent.parent),
            LEAN_PATH=LIBS,
            LEAN_NUM_THREADS="1",
            PATH=str(LEAN.parent) + ":/usr/bin:/bin",
        ),
    )
    err = asyncio.create_task(p.stderr.read())
    try:
        status, events = await asyncio.wait_for(talk(p, name, raw, ends), 150)
    except (BrokenPipeError, ConnectionResetError):
        status, events = "pipe", []
    except asyncio.TimeoutError:
        status, events = "timeout", []
    finally:
        if p.returncode is None:
            p.stdin.close()
            try:
                await asyncio.wait_for(p.wait(), 2)
            except asyncio.TimeoutError:
                p.kill()
                await p.wait()
        diagnostic = await err
    if diagnostic and status == "complete":
        return "stderr", []
    return status, events


async def controls():
    a = "import Init\nnamespace B\nvariable (x : Nat)\ntheorem t : True ∧ True := by\n  "
    b = a + "constructor\n  "
    c = b + "· trivial\n  "
    d = c + "trivial\n  "
    ends = [len(s.encode()) for s in (a, b, c)]
    data = (d + "?").encode()
    expected = [
        [digest(s), n, digest(g)]
        for s, n, g in [
            (a, 1, "⊢ True ∧ True"),
            (b, 2, "case left\n⊢ True\ncase right\n⊢ True"),
            (c, 1, "case right\n⊢ True"),
        ]
    ]
    if (
        await run("B.t", data, ends) != ("complete", expected)
        or await run("u", data, ends) != ("name", [])
        or await run("t", data, ends + [len(d.encode())]) != ("incomplete", expected)
    ):
        raise ValueError("controls")
    return 5


async def main(label):
    active()
    runtime()
    if label not in {"cache_pilot", "cache_rest"} or digest(cached_build.source()) != SRC:
        raise ValueError("scope")
    tests = await controls()
    link, items, chains, order = boundary.population()
    parents = sorted({u for u, _ in order}, key=lambda u: stamp(["cached", u]))
    pin = dict(
        boundary=stamp(boundary.spec(link)),
        tests=tests,
        code=sha(Path(__file__)),
        lean_source=SRC,
        probe=BUILD,
        uses=[],
        release_approved=False,
    )
    if label == "cache_rest":
        pilot = OUT / "cache_pilot"
        r = json.loads((pilot / "receipt.json").read_bytes())
        if (
            any(r[k] != v for k, v in pin.items())
            or r["order"] != stamp(parents[:32])
            or r["rows"] != sha(pilot / "rows.jsonl")
            or r["counts"].get("matched", 0) == 0
        ):
            raise ValueError("pilot")
        parents = parents[32:]
    else:
        parents = parents[:32]
    root = OUT / label
    root.mkdir(mode=0o700)
    pin.update(order=stamp(parents), requested=len(parents))
    write(root / "spec.json", pin)
    limit = asyncio.Semaphore(12)

    async def audit(task):
        u, name, raw, end, n, ref = task
        steps = chains[u]["steps"]
        ends = [items[u][0] + s["start"] for s in steps]
        if not end < ends[0] or len(ends) != n or len(ends) < 2:
            raise ValueError("steps")
        async with limit:
            status, obs = await run(name, raw, ends)
        expected = [
            [digest(raw[:p].decode()), len(s["incoming"]), digest(s["before"])]
            for p, s in zip(ends, steps, strict=True)
        ]
        if status == "complete":
            status = "matched" if expected == obs else "different"
        return dict(parent=u, status=status, requested=n, events=obs)

    jobs = [asyncio.create_task(audit(t)) for t in initial.prepare(items, parents)]
    counts = Counter()
    rows = root / "rows.jsonl"
    with rows.open("x") as f:
        for i, job in enumerate(jobs, 1):
            row = await job
            print(json.dumps(row), file=f, flush=True)
            counts[row["status"]] += 1
            if i % 100 == 0:
                print(i, counts, flush=True)
            if counts["timeout"] >= 6:
                raise ValueError("timeouts")
    result = dict(pin, counts=counts, rows=sha(rows))
    write(root / "receipt.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
