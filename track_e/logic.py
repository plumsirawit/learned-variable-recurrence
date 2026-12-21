"""The reviewed positive-logic-v1 pilot. No implicit acceptance of a new offer or family."""

import re
import unicodedata

from .wire import digest, identity, parse, require, canonical, HASH, matches
from .synthetic import ENV, PINS, RENDER

OFFER = "7a3c1524a35f6582409188dff6692a2fd17bf5b3"
PRODUCER = "58ca48f983365b46a0910f6a07149b2fbf33d162"
MANIFEST = "d686d10f47741e2db36015b70af31f8c4a029e02a1bb4def8d9e7761e1560b56"
RIGHTS = "e1dd129810f63df8a6105d6cd297fb9874b0de9d5a5f20abfed90790cb499952"
REVIEW = "37d10eb11b2344bd40a7fff6a712dd449ea0ad9959f20e92af01e1ef6ef8a26c"
D2_PARENT = "53226cef83b5fc97a65fbc7dd96301ea49c669339d9a25071096b1b2387356d3"
WITHDRAWN = frozenset({"53226cef83b5fc97a65fbc7dd96301ea49c669339d9a25071096b1b2387356d3"})


def require_current(parent):
    require(parent == D2_PARENT and parent not in WITHDRAWN, "withdrawn_parent")


CREDIT = re.compile(
    r"(?<![^\W_])(?:ai|claude|openai|anthropic|gpt[.-]?\d*|chat[ -]?gpt|codex|"
    r"copilot|gemini|aristotle|harmonic|llms?|deepseek|qwen|grok|mistral|kimina|"
    r"language model|machine[ _-]generated)(?![^\W_])",
    re.I,
)


def screen_notice(text):
    # A second defense for this fixed pilot only. The full-file decision is
    # independently pinned by REVIEW and D2_PARENT, never inferred from a header.
    require(
        isinstance(text, str) and text and not CREDIT.search(unicodedata.normalize("NFKC", text)),
        "credit_review",
    )


USE = "proof_supervision"
SPLIT = "d2-positive-v1"


def check_rights(side, local, joined, offer):
    require(
        side["schema"] == "track-e/rights-v1" and side["artifact_sha256"] == offer["sha256"],
        "rights_binding",
    )
    nodes = side["nodes"]
    root = nodes[side["root"]]
    require(
        root["sha256"] == offer["sha256"]
        and root["role"] == "batch"
        and root["evidence"]["batch_id"] == offer["batch_id"]
        and root["evidence"]["publication"] is False
        and root["evidence"]["producer_commit"] == PRODUCER,
        "rights_root",
    )
    for key, n in nodes.items():
        require(
            identity(n) == key
            and n["uses"] == [USE]
            and n["license"] == "Apache-2.0"
            and n["review"] == "GREEN"
            and n["objections"] is False
            and n["unauthorized"] is False,
            "not_green",
        )
    require(len(nodes) == 5 and len(root["parents"]) == 3, "rights_topology")
    children = {nodes[k]["sha256"]: nodes[k] for k in root["parents"]}
    sources = set()
    for e, a, r in joined:
        node = children[identity(r)]
        ev = node["evidence"]
        require(
            node["role"] == "supervision"
            and node["method"] == "symbolic"
            and len(node["parents"]) == 1
            and ev["teacher"] is None
            and ev["teacher_terms"]
            and ev["modification"]
            and ev["generation"]
            == dict(producer_commit=PRODUCER, term=e["target_lean"], toolchain=PINS)
            and ev["origin"] == r["parent"]
            and ev["proof_id"] == e["proof_id"]
            and ev["original_proof_id"] == r["original_proof_id"]
            and ev["example_id"] == e["example_id"],
            "supervision_rights",
        )
        sources.update(node["parents"])
    require(
        len(sources) == 1 and sources | set(root["parents"]) | {side["root"]} == nodes.keys(),
        "rights_ancestry",
    )
    source = nodes[next(iter(sources))]
    evidence = source["evidence"]
    d = evidence["decision"]
    screen_notice(d["notice"])
    require(
        source["role"] == "source"
        and not source["parents"]
        and source["sha256"] == d["file"] == local["file_sha256"]
        and evidence["license_sha256"]
        == digest(evidence["license_text"].encode())
        == local["grant"]
        and evidence["modification"]
        and d["membership"] == local["membership"]
        and d["notice"] == local["notice"]
        and d["author"]
        and d["author"] in d["notice"]
        and d["scope"] == USE
        and d["rights"] == "GREEN"
        and d["objections"] is False
        and d["license"] == "Apache-2.0"
        and d["review"],
        "source_rights",
    )
    return evidence["source"]


def validate_pilot(m, raw, offer, review, joined):
    require(offer["offer_commit"] == OFFER, "unreviewed_pilot")
    require_current(D2_PARENT)
    require(
        offer["producer_commit"] == PRODUCER
        and offer["sha256"] == MANIFEST
        and offer["rights_sha256"] == RIGHTS
        and digest(raw["rights.json"]) == RIGHTS
        and digest(canonical(review) + b"\n") == REVIEW
        and review["local_parent"] == D2_PARENT,
        "unreviewed_pilot",
    )
    src = check_rights(parse(raw["rights.json"]), review, joined, offer)
    sid = "source-v1-" + identity(src)
    require(
        m["source_revisions"] == {sid: review["revision"]}
        and src["revision"] == review["revision"]
        and src["selection"] == m["exclusion_digest"] == review["membership"]
        and src["license_sha256"] == review["grant"]
        and src["sha256"] == review["file_sha256"]
        and m["split_policy_id"] == SPLIT
        and m["render_policy_id"] == RENDER,
        "origin",
    )
    require(
        len(joined) == 3 and {a["original_sha256"] for e, a, r in joined} == review["items"].keys(),
        "positive_coverage",
    )
    for e, a, r in joined:
        item = review["items"][a["original_sha256"]]
        original = r["original_environment"]
        original_env = "environment-v1-" + identity(original)
        require(
            m["environment_pins"] == {ENV: PINS, original_env: original}
            and original["dependencies"] == review["dependencies"]
            and original["mathlib"] == review["revision"]
            and original["lock_sha256"] == review["lock"]
            and original["lean"] == PINS["lean"]
            and matches(HASH, original["library_sha256"]),
            "environment",
        )
        require(
            e["kind"] == "proof"
            and e["environment_id"] == a["checker_environment"] == ENV
            and e["family_id"] == "family-v1-" + identity([SPLIT, review["membership"]])
            and e["input_lean"] == item["prompt"]
            and e["target_lean"] == r["term"] == item["target"],
            "projection",
        )
        require(
            a["location"] == src["file"] + "#" + str(item["parent"]["line"])
            and a["rights"] == "Apache-2.0"
            and a["permitted_use"] == USE
            and a["teacher"] == "lean_symbolic"
            and a["semantic_review"] == "formal_origin"
            and a["split"] == "supervision"
            and a["exclusion"] == "d2_positive"
            and a["result"] == "valid"
            and a["context_sha256"] == digest(b"")
            and parse(a["axioms"].encode()) == ["propext", "Classical.choice", "Quot.sound"],
            "eligibility",
        )
        require(
            r["parent"] == item["parent"]
            and digest(item["prefix"].encode()) == r["prefix_sha256"]
            and identity(r["checks"]) == item["checks"],
            "replay_drift",
        )
        for prefix, env, term, pid, qid in [
            ("", ENV, item["target"], e["problem_id"], e["proof_id"]),
            (
                item["prefix"],
                original_env,
                "by tauto",
                r["original_problem_id"],
                r["original_proof_id"],
            ),
        ]:
            problem = dict(
                source=prefix + item["prompt"] + "by sorry", target=item["name"], environment=env
            )
            require(
                pid == "problem-v1-" + identity(problem)
                and qid == "proof-v1-" + identity(dict(problem=pid, term=term)),
                "parent_identity",
            )
    return [(e, a, None) for e, a, r in joined]
