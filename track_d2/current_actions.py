"""Extend verification-only observations to the syntax-corrected assigned source set."""

import asyncio
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

from . import action_v5, transitions
from .amended import load, R
from .corpus import sha
from .f2_scan import F, read
from .frontier import MANIFEST, inputs, digest
from .night import OUT, active
from .projection import traces, actions
from .release import stamp
from .release_audit import write
from .replay import runtime
from .value_pack import BOUNDS
from .value_verify import CURRENT, require_syntax
from .supply_joint import EXTRA


def source():
    active()
    runtime()
    p = OUT / "syntax_a"
    g = load(p / "lineage.json")
    m = load(p / "manifest.json")
    b = OUT / "bounds6"
    if (
        sha(p / "manifest.json") != CURRENT
        or sha(p / "lineage.json") != m["rights"]
        or sha(p / "direct.jsonl") != m["records"]
        or sha(b / "receipt.json") != BOUNDS
        or sha(b / "shifts.json") != load(b / "receipt.json")["shifts"]
        or sha(Path(transitions.__file__).with_name("Transitions.lean")) != transitions.SRC
    ):
        raise ValueError("source")
    require_syntax(g["lineage"], g["packs"]["sft.bin"])
    assigned = {}
    for label, pin, name in [
        ("v5b", action_v5.CURRENT, "direct-parents.json"),
        ("extra_pack_a", EXTRA, "parents.json"),
    ]:
        folder = OUT / label
        old = load(folder / "lineage.json")
        nodes = old["lineage"]
        root = nodes[nodes[old["direct"]]["parents"][0]]
        if (
            sha(folder / "manifest.json") != pin
            or sha(folder / "lineage.json") != load(folder / "manifest.json")["rights"]
            or sha(folder / name) != root["sha256"]
        ):
            raise ValueError("lineage")
        assigned.update(load(folder / name))
    with (p / "direct.jsonl").open() as f:
        texts = {u: (x, y) for k, u, x, y in map(json.loads, f) if k == "whole"}
    changed = {u for u, d in load(b / "shifts.json").items() if d and u in texts}
    changed.update(texts.keys() & load(OUT / "extra_pack_a/parents.json").keys())
    if len(changed) != 275 or len(texts) != 15074:
        raise ValueError("scope")
    return assigned, texts, changed


def jobs():
    assigned, texts, changed = source()
    files = {assigned[u]["path"] for u in changed}
    pins = inputs(MANIFEST)
    seen = set()
    for i, (path, oid, _) in enumerate(pins):
        if path not in files:
            continue
        d = read(F / "input" / f"{i:04}.json", pins)
        rows = []
        for r in d["decls"]:
            u = r["id"]
            if u not in changed:
                continue
            x, y = texts[u]
            if (
                u in seen
                or d["group"] != "sft"
                or assigned[u]["oid"] != oid
                or assigned[u]["path"] != path
                or x + y != r["head"] + r["body"]
                or digest(x + y) != u
            ):
                raise ValueError("membership")
            seen.add(u)
            rows.append(dict(r, head=x, body=y))
        yield i, d["raw"], rows
    if seen != changed:
        raise ValueError("missing")


def extract(label):
    if label not in ("syntax_trace_c", "syntax_trace_d"):
        raise ValueError("trial")
    tasks = list(jobs())
    folder = OUT / label
    folder.mkdir(mode=0o700)
    path = folder / "chains.jsonl"
    count = Counter()
    with ThreadPoolExecutor(6) as pool, path.open("x") as f:
        for i, s, counts, chains in pool.map(transitions.extract, tasks):
            if s not in ("ok", "empty"):
                raise ValueError("probe")
            count.update(counts)
            print(json.dumps(dict(index=i, chains=chains)), file=f)
    rec = dict(
        manifest=CURRENT,
        code=sha(Path(__file__)),
        probe=transitions.BUILD,
        modules=len(tasks),
        requested=275,
        rows=sha(path),
        counts=count,
        uses=[],
        training_authorization=False,
        release_approved=False,
    )
    write(folder / "receipt.json", rec)
    print(json.dumps(rec, indent=2))


def new():
    active()
    f = OUT / "syntax_trace_c"
    rec = load(f / "receipt.json")
    for p in [f, OUT / "syntax_trace_d"]:
        if (
            rec != load(p / "receipt.json")
            or sha(p / "chains.jsonl") != rec["rows"]
            or rec["code"] != sha(Path(__file__))
            or rec["manifest"] != CURRENT
            or rec["probe"] != transitions.BUILD
        ):
            raise ValueError("evidence")
    with (f / "chains.jsonl").open() as fp:
        chains = {c["parent"]: c for row in map(json.loads, fp) for c in row["chains"]}
    if len(chains) != rec["counts"]["chain"]:
        raise ValueError("collision")
    return chains


def extra_tasks(chains):
    tasks = []
    for _, raw, rows in jobs():
        text = raw.encode()
        for r in rows:
            u = r["id"]
            if u not in chains:
                continue
            c = chains[u]
            actions(r["head"], r["body"], c)
            if len(c["steps"]) <= 1:
                continue
            off = c["offset"]
            ends = [off + q["start"] for q in c["steps"]]
            if not text[off:].startswith((r["head"] + r["body"]).encode()):
                raise ValueError("span")
            expected = [
                [digest(text[:e].decode()), len(q["incoming"]), digest(q["before"])]
                for e, q in zip(ends, c["steps"], strict=True)
            ]
            tasks.append((u, r["name"], text, ends, expected))
    return tasks


async def replay():
    old = load(R / "night/actions5.json")
    if (
        old != load(OUT / "actions5.json")
        or old["code"] != sha(Path(action_v5.__file__))
        or old["cached"] != action_v5.cached.BUILD
        or old["cold"] != action_v5.boundary.BUILD
    ):
        raise ValueError("scope")
    link, prior = traces()
    chains = new()
    _, texts, changed = source()
    if link != old["chain"] or changed & prior.keys():
        raise ValueError("historical overlap")
    base = {u: c for u, c in prior.items() if u in texts and len(c["steps"]) > 1}
    if len(base) != old["parents"] or sum(len(c["steps"]) for c in base.values()) != old["events"]:
        raise ValueError("roster")
    for u, c in base.items():
        actions(*texts[u], c)
    tasks = extra_tasks(chains)
    for name, receipt in old["receipts"].items():
        if (
            sha(OUT / name / "receipt.json") != receipt
            or sha(OUT / name / "rows.jsonl") != load(OUT / name / "receipt.json")["rows"]
        ):
            raise ValueError("prior observations")
    tests = [action_v5.boundary.controls(), await action_v5.cached.controls()]
    limit = asyncio.Semaphore(6)
    with ThreadPoolExecutor(6) as pool:
        cold = [pool.submit(action_v5.cold, t) for t in tasks]
        hot = await asyncio.gather(*(action_v5.hot(limit, t) for t in tasks))
        for t, c, h in zip(tasks, cold, hot, strict=True):
            if c.result() != h or h != dict(parent=t[0], status="matched", events=t[-1]):
                raise ValueError("disagreement")
    rec = dict(
        base=sha(OUT / "actions5.json"),
        manifest=CURRENT,
        extra=sha(OUT / "syntax_trace_c/receipt.json"),
        source=sha(Path(__file__)),
        tests=tests,
        order=stamp([t[0] for t in tasks]),
        extra_parents=len(tasks),
        extra_actions=sum(len(t[-1]) for t in tasks),
        matched=write(OUT / "extension_actions.json", hot),
        uses=[],
        training_authorization=False,
        release_approved=False,
    )
    write(OUT / "replay6.json", rec)
    print(json.dumps(rec, indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "replay":
        asyncio.run(replay())
    else:
        extract(sys.argv[1])
