"""Private, positive-only bridge for the ribeiro v1 pilot. Exact known training parents."""

import json
from pathlib import Path
import sys

from .f2_bpe import records
from .f2_scan import F, read
from .frontier import MANIFEST, inputs, check, digest
from .f2_data import evidence
from .corpus import sha
from .replay import prefix, run, accepted


def build():
    check()
    parents = F / "formal/parents.jsonl"
    if sha(parents) != evidence("records")["parents"]:
        raise ValueError("parent drift")
    selected = {
        u: (x, y)
        for k, u, x, y in records()
        if k == "whole" and x.startswith("theorem ") and "{a b c : Prop}" in x and x.count("↔") == 5
    }
    refs = {
        uid: (path, oid, family)
        for uid, role, path, oid, family in map(json.loads, parents.open())
        if role == "sft" and uid in selected
    }
    if len(refs) != 3:
        raise ValueError("selection")
    pins = inputs(MANIFEST)
    rows = []
    for i, (path, oid, _) in enumerate(pins):
        if path not in {v[0] for v in refs.values()}:
            continue
        doc = read(F / "input" / f"{i:04}.json", pins)
        for r in doc["decls"]:
            uid = r["id"]
            if uid not in refs:
                continue
            x, y = selected[uid]
            if (x, y) != (r["head"], r["body"]) or refs[uid][:2] != (path, oid) or digest(x + y) != uid:
                raise ValueError("unaligned")
            lines = doc["raw"].splitlines(True)
            receipts = []
            for core, act in ((False, None), (False, "grind"), (True, "grind")):
                for new in (False, True):
                    src, name = prefix(lines, r, act, new, True)
                    if core:
                        src = "import Init\n" + src[len("".join(lines[: r["line"] - 1])) :]
                    info, log = run(src)
                    if info["status"] != "clean" or not accepted(log, name):
                        raise ValueError("replay")
                    receipts.append(
                        dict(
                            core=core,
                            alternative=act is not None,
                            fresh=new,
                            source=info["source"],
                            log=info["log"],
                        )
                    )
            rows.append(
                dict(
                    file=path,
                    blob=oid,
                    line=r["line"],
                    prefix_sha256=digest("".join(lines[: r["line"] - 1])),
                    declaration_sha256=uid,
                    header=x,
                    original_body=y,
                    core_prefix="import Init\n",
                    alternative_body=" by grind",
                    statement_key=refs[uid][2],
                    receipts=receipts,
                )
            )
    if len(rows) != 3:
        raise ValueError("coverage")
    return dict(
        schema="d2-core/1",
        role="existing_d2_supervised_only",
        lean="4.37.0-rc2",
        mathlib="0c200c9b54fe785fbaeea52be8f47c60245788bc",
        license="Apache-2.0",
        notices="retain pinned project LICENSE, attribution and transformations, no public release",
        positive_register_sha256=sha(parents),
        rows=rows,
    )


if __name__ == "__main__":
    output = Path(sys.argv[1])
    data = build()
    with output.open("x") as f:
        json.dump(data, f, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    print(json.dumps(dict(rows=len(data["rows"]), digest=sha(output), bytes=output.stat().st_size)))
