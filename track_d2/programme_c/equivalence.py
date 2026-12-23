"""Portable synthetic controls for the reduction handover. No corpus or model access."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

REFERENCE = "2965027203c6d20565d4db689468aa33296b205e09ac79fe0e0fdbe75e5f83aa"
PINS = {
    "chain_batch.py": "b6929930494b056e8d7ab9f6e7d53b640b11a99fc9fc2ce9fca8422b1f53b10f",
    "control_sample.py": "09ea815e29ddaa76c62086e4dc85b61cd6340775777abd5d55641174c84821d3",
    "ChainReplay.lean": "0d003cb18642a7935d827390dbad69ed4a313b1d35eaaa646e02f110200a794b",
    "ChainBatchMain.lean.inc": "2dc9da00e96ccc77f1880939dc61e4c3e322d3ce05437a9c1bf161800980df1d",
    "DirectReplay.lean": "b57553ab6623b9711ad1a280d7fafb071e855434904872fa920bf40207ca389e",
}


def canonical(x):
    return json.dumps(
        x, separators=(",", ":"), sort_keys=True, allow_nan=False
    ).encode()


def inputs():
    for name, expected in PINS.items():
        if sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() != expected:
            raise ValueError("reference drift")
    src = "example : True → True := by\n  intro h\n  exact h\nexample : True := by trivial\n"

    def query(text, goal, tactic):
        pos = text.encode().index(tactic.encode())
        return [goal, [pos, pos + len(tactic.encode())]]

    a = query(src, "⊢ True → True", "intro h")
    b = query(src, "h : True\n⊢ True", "exact h")
    c = query(src, "⊢ True", "trivial")
    blocks = [[a, b], [a], [b, a], [a, ["⊢ False", b[1]]], [c]]
    requests = [["batch", [src, ["Sample.lean", blocks]]]]
    for inner in ("exact 0", "exact h"):
        step = f"first | ({inner}; fail) | exact h"
        text = f"example (h : True) : True := by {step}\n"
        goal = "h : True\n⊢ True"
        requests.append(
            ["container", [text, ["Sample.lean", [query(text, goal, step)]]]]
        )
        requests.append(["inner", [text, ["Sample.lean", query(text, goal, inner)]]])
    return requests


EXPECTED = [
    ["match", "recorded_open", "continuation", "trace", "match"],
    ["match"],
    ["error"],
    ["match"],
    ["match"],
]


def evidence(outcomes):
    rows = []
    for j, ((mode, (src, (_, payload))), replies) in enumerate(
        zip(inputs(), outcomes, strict=True)
    ):
        blocks = (
            payload
            if mode == "batch"
            else [payload] if mode == "container" else [[payload]]
        )
        for i, (steps, verdict) in enumerate(zip(blocks, replies, strict=True)):
            pairs = []
            for goal, (lo, hi) in steps:
                tactic = src.encode()[lo:hi].decode()
                pairs.append(
                    [goal, tactic, sha256(canonical([goal, tactic])).hexdigest()]
                )
            rows.append(
                dict(
                    case=[j, i],
                    mode=mode,
                    pairs=pairs,
                    result=verdict,
                    disposition=verdict if mode == "batch" else mode + "_hold",
                    split=None,
                    grants=0,
                )
            )
    return dict(reference=REFERENCE, cases=rows, training=False, release=False)


def compare(path):
    def unique(items):
        if len(dict(items)) != len(items):
            raise ValueError("duplicate field")
        return dict(items)

    with path.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536 or canonical(
        json.loads(raw, object_pairs_hook=unique)
    ) != canonical(evidence(EXPECTED)):
        raise ValueError("synthetic comparison mismatch")
    return "9 synthetic outcomes agree, 0 grants"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["inputs", "expected", "compare"])
    parser.add_argument("file", nargs="?", type=Path)
    cli = parser.parse_args()
    if (cli.file is not None) != (cli.mode == "compare"):
        parser.error("only compare requires an input file")
    if cli.mode == "compare":
        print(compare(cli.file))
    else:
        print(
            canonical(inputs() if cli.mode == "inputs" else evidence(EXPECTED)).decode()
        )
