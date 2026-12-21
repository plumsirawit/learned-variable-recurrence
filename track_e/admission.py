"""Admission requires independent local decisions binding the complete example and evidence."""

from collections import Counter, defaultdict
import re
import unicodedata

from .wire import HASH, USES, canonical, exact, identity, matches, parse, require, rows
from . import synthetic

BAD = re.compile(
    r'--|/-|-/|["`#<>] *[|]|["`#]|[\x00-\x08\x0b-\x1f\x7f]|'
    r"\b(sorry|admit|sorryAx|unsafe|axiom|run_tac|native_decide|set_option|initialize|"
    r"elab|macro|panic|trace|putnambench|proofnet|sorryAx)\b|mini.?f2f|"
    r"unsolved goals|type mismatch|unexpected token|unknown (identifier|constant)|"
    r"\b(user|error|info|assistant|system|reasoning|solution|warning|instruction|diagnostic)\s*:|"
    r"<[ /]*(think|analysis|reasoning|assistant|system)\b|https?://|\|>|<\||…|⋯|\.\.\.",
    re.I,
)
HEADER = re.compile(r"^(?:lemma|theorem)\s+[\w₀-₉'.]+\s*")


def screened(s):
    if not s or BAD.search(s) or any(unicodedata.category(c) == "Cf" for c in s):
        return False
    plain = re.sub(r"«[\w'.₀-₉]+»", "", s)
    return "«" not in plain and "»" not in plain


def family_text(x):
    # A conservative cross-source alias detector, never written back to model text.
    text = HEADER.sub("", x)
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def example_id(e, a, render):
    fields = {k: v for k, v in e.items() if k != "example_id"}
    fields.update(context_sha256=a["context_sha256"], render_policy_id=render)
    return "example-v1-" + identity(fields)


def join(m, data):
    n = sum(m["counts"][k] for k in USES)
    examples, audits = [
        rows(data[name + ".parquet"], name + ".parquet", n) for name in ("examples", "audit")
    ]
    receipts = parse(data["evidence.json"])
    require(
        type(receipts) == list
        and len(receipts) == n
        and canonical(receipts) + b"\n" == data["evidence.json"],
        "evidence",
    )
    require(
        examples.keys() == audits.keys()
        and all(type(r) == dict and r.get("example_id") == eid for r, eid in zip(receipts, examples)),
        "audit_join",
    )
    counts = Counter(e["kind"] for e in examples.values())
    counts["families"] = len({e["family_id"] for e in examples.values()})
    require(counts == Counter(m["counts"]), "kind_counts")
    families = defaultdict(set)
    problems = {}
    proofs = {}
    joined = []
    for key, r in zip(examples, receipts):
        e, a = examples[key], audits[key]
        require(
            e["environment_id"] in m["environment_pins"]
            and m["source_revisions"].get(a["source_id"]) == a["source_revision"],
            "lineage",
        )
        require(
            all(
                matches(HASH, a[k])
                for k in ("original_sha256", "context_sha256", "rendered_sha256", "receipt_sha256")
            ),
            "hash",
        )
        require(key == example_id(e, a, m["render_policy_id"]), "example_identity")
        k = e["kind"]
        p, q = e["problem_id"], e["proof_id"]
        require(
            (p is not None or (k == "source" and a["location"]))
            and (
                (q is not None)
                == (k in ("proof", "segment", "transition"))
                == (e["target_lean"] is not None)
            ),
            "parent",
        )
        require(
            r.get("problem_id") == p and r.get("proof_id") == q and identity(r) == a["receipt_sha256"],
            "stale_receipt",
        )
        require(a["rendered_sha256"] == identity([e["input_lean"], e["target_lean"]]), "render_drift")
        if p:
            signature = (e["environment_id"], e["family_id"], a["context_sha256"])
            require(problems.setdefault(p, signature) == signature, "problem_join")
        if q:
            require(proofs.setdefault(q, p) == p, "proof_join")
        families[e["family_id"]].add(a["split"])
        joined.append((e, a, r))
    require(all(len(s) == 1 for s in families.values()), "family_split")
    return joined


def validate(m, data, offer, policy):
    joined = join(m, data)
    if m["kind"] == "fixture":
        exact(policy, "replay")
        require(policy["replay"] == identity(synthetic.expected_checks()), "independent_replay")
        require(
            m["split_policy_id"] == "fixture-only-v1"
            and m["render_policy_id"] == synthetic.RENDER
            and m["exclusion_digest"] == identity(["synthetic_only"])
            and m["environment_pins"] == {synthetic.ENV: synthetic.PINS}
            and len(m["source_revisions"]) == 1,
            "fixture_policy",
        )
        wanted = synthetic.expected(offer["producer_commit"])
        require(Counter(e["kind"] for e, a, r in joined) == Counter(wanted.keys()), "fixture_roles")
        for e, a, r in joined:
            require(
                screened(e["input_lean"]) and (e["target_lean"] is None or screened(e["target_lean"])),
                "formal_boundary",
            )
            require((e, a, r) == wanted[e["kind"]], "fixture_mismatch")
        return [(e, a, None) for e, a, r in joined]
    if m["kind"] == "pilot":
        from .logic import validate_pilot

        return validate_pilot(m, data, offer, policy, joined)
    # Every new profile must be reviewed before enabling it. No fixture fallthrough.
    require(False, "unreviewed_profile")
