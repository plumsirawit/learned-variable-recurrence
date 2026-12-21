"""Content-bound release policy. Only explicitly reviewed use scopes can cross the boundary."""

import hashlib
import json
import re

GREEN = {
    "CC0-1.0",
    "verified-public-domain",
    "MIT",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "Apache-2.0",
    "CC-BY-4.0",
    "CC-BY-3.0",
    "compatible-permission",
}
HASH = re.compile("[a-f0-9]{64}")


def encode(obj):
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def stamp(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def classify(license_id, *, reviewed=False, objection=False):
    if (
        not license_id
        or objection
        or license_id in {"NONE", "NOASSERTION", "proprietary-unauthorized", "no-AI"}
        or re.search(r"(?:^|[- ])(?:NC|ND)(?:[- ]|$)", license_id, re.I)
    ):
        return "RED"
    return "GREEN" if license_id in GREEN and reviewed else "YELLOW"


def authorize(graph, root, use, revoked=()):
    """Validate the entire reachable hash graph, including tokenizer and earlier images."""
    seen = set()

    def visit(key):
        if key in seen:
            return
        node = graph.get(key)
        if (
            not node
            or key in revoked
            or node.get("sha256") in revoked
            or key != stamp(node)
            or node.get("status") != "GREEN"
        ):
            raise ValueError("blocked or unresolved ancestry")
        if use not in node["uses"] or not HASH.fullmatch(node["sha256"]):
            raise ValueError("use unavailable")
        if node["kind"] == "source":
            if classify(
                node["license"], reviewed=node["reviewed"], objection=node["objection"]
            ) != "GREEN" or not all(
                node.get(k) for k in ("revision", "notice", "attribution", "modifications")
            ):
                raise ValueError("missing upstream evidence")
        elif not node["parents"]:
            raise ValueError("missing lineage")
        if node.get("teacher") and not all(
            node.get(k) for k in ("teacher_terms", "teacher_revision", "generation")
        ):
            raise ValueError("teacher terms")
        for p in node["parents"]:
            visit(p)
        seen.add(key)

    visit(root)
    return seen


def verify_checkpoint(images, key, data, revoked=()):
    """Audit a proposed data lineage, never authorize a launch or weight release."""
    seen = set()
    while key is not None:
        node = images.get(key)
        if not node or key != stamp(node) or key in seen or key in revoked or node["sha256"] in revoked:
            raise ValueError("missing, revoked or altered checkpoint")
        if (
            node["kind"] != "checkpoint"
            or node["release_approved"] is not False
            or node["weight_rights"] != "PENDING"
            or node["data_review"] != "GREEN"
            or not all(
                HASH.fullmatch(node[k])
                for k in ("sha256", "training_software", "processing_software", "tokenizer")
            )
        ):
            raise ValueError("unreviewed image")
        seen.add(key)
        tok = node["tokenizer"]
        authorize(data, tok, "tokenizer", revoked)
        if data[tok]["kind"] != "tokenizer" or not node["inputs"]:
            raise ValueError("missing training evidence")
        for e in node["inputs"]:
            use = e["use"]
            if use not in ("pretraining", "supervision", "retrieval", "distillation"):
                raise ValueError("unknown purpose")
            visited = authorize(data, e["root"], use, revoked)
            if data[e["root"]]["kind"] != "pack" or tok not in visited:
                raise ValueError("unlinked tokenizer")
        parent = node["parent"]
        if parent is None:
            if node["initialization"] != "random":
                raise ValueError("initialization")
        elif node["initialization"] != "resume" or images.get(parent, {}).get("tokenizer") != tok:
            raise ValueError("checkpoint or tokenizer mismatch")
        key = parent
    if not seen:
        raise ValueError("empty lineage")
    return seen
