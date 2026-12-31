"""Pack the existing synthetic witness only. No access to any corpus."""

import json
from hashlib import sha256
from pathlib import Path
from . import equivalence as eq


def digest(data):
    return sha256(data).hexdigest()


def context(requests):
    occurrences = []
    for j, (mode, (src, (name, payload))) in enumerate(requests):
        blocks = (
            payload
            if mode == "batch"
            else [payload] if mode == "container" else [[payload]]
        )
        for i, block in enumerate(blocks):
            for k, (g, (lo, hi)) in enumerate(block):
                raw = src.encode()
                t = raw[lo:hi].decode()
                if mode == "batch":
                    cls = {b"intro h": "C", b"exact h": "B", b"trivial": "A"}[
                        raw[lo:hi]
                    ]
                else:
                    cls = "A" if mode == "container" else "B"
                occurrences.append(
                    dict(
                        case=[j, i],
                        step=k,
                        source=digest(raw),
                        file=name,
                        declaration=raw[:lo].count(b"example ") - 1,
                        span=[lo, hi],
                        goal_key=digest(eq.canonical(g)),
                        literal=digest(eq.canonical([g, t])),
                        rendered=digest(eq.canonical([g, t.strip()])),
                        requested_class=cls,
                        family=None,
                        split=None,
                    )
                )
    return dict(
        occurrences=occurrences,
        goal_sep="\n",
        assignment="diagnostic-only",
        scope="synthetic controls only, all requests and repeated queries included",
        unavailable=[
            "real source ancestry",
            "theorem families",
            "contest",
            "chrono",
            "eligible splits",
        ],
        science="7aa5954",
        grants=0,
        training=False,
        release=False,
    )


def packet():
    receipt = (
        Path(__file__).resolve().parents[2]
        / "reports/track_d2/programme_c/equivalence_check1.json"
    ).read_bytes()
    proof = json.loads(receipt)
    queries = eq.inputs()
    data = {
        "requests": eq.canonical(queries),
        "outcomes": eq.canonical(eq.evidence(eq.EXPECTED)),
    }
    if (
        any(proof[k] != digest(v) for k, v in data.items())
        or proof["reference"] != eq.REFERENCE
        or proof["implementation"] != digest(Path(eq.__file__).read_bytes())
        or proof["grants"]
        or proof["training"]
        or proof["release"]
    ):
        raise ValueError("receipt drift")
    data.update(context=eq.canonical(context(queries)), receipt=receipt)
    return data
