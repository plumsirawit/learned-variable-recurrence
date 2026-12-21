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


# Preserved attribution holds, superseded by the owner origin amendment.
HISTORICAL_HOLDS = frozenset(
    {
        # History review hold, 2026-12-21 04:18 UTC.
        "53226cef83b5fc97a65fbc7dd96301ea49c669339d9a25071096b1b2387356d3",
        "2ff3bb1e5a0d01bf1e959f6e7863826bd0f6f9063d6a994bfb14b21cd97e28aa",
        "243795e91180fcefa382da91968bedd2018998efecdcb29faa9ae515a72568dd",
        "4ee45a30553171191db8581dbf3237359f64bb9babd8b50cd33c3ed402992261",
        "03abf138e7637f28f6b03412239efef4ad88ca4091763537be9c143def0b97fe",
        "05ce03a43f2abed3a6bd6b3fb0c8e712bcea0b0c171a41baade5f11b1d65dccc",
        "abd0e6c1db4e9dfdfff2a7f374a1279caae5f6c77994334cedcce0f393984b52",
        "37d10eb11b2344bd40a7fff6a712dd449ea0ad9959f20e92af01e1ef6ef8a26c",
        "26ae098fdc39459754ca71829177ba5755db6fd3021c0a6c792e8b2c42b66e32",
        # Earlier fit and seed 29.
        "be7b07d16de527043e6392b1fcc5cbd94605cfd6edfa38fdfef4f1a848c90b50",
        "a3682b8ada564f1d06693863e9c71a6413b6b77eb6edf165fc2dd18fa350c3b4",
        "7ebc823efc4c024e34eecd347617f6b858c66f8d302398d98bed3a4b47ac55c0",
        "97dcd5ce6d265a68f504d5bbe4f2d08ad903f462be77d17016779840fc04267d",
        "fa13d75adb2d746440ee826c9286764e9b2859aec16a58a2aec0ee1b22f4a8b3",
        "fe6a7b2c68cd6b88f8881a202a69dbe529c44c5174d9901dbb9a6629fb9d0641",
        "eb22899462b22a658c83e8e2da177cf45fe8acb54c710b953ca92b39be8c78ee",
        "7cd2bf13949d04171388d246d1a7c6aaccdf014015eccde9184655416587f2b8",
        "d01d0172b985e813a6a7eb0dcf1935f675a551563f87d702e93a634510e3314b",
        "7e99f0a4a6fc5d82359d53152c32e5f666dbd184aefcc35ce2a30ffade108b4f",
        "3ca36396917e864de1cda8ce65e8b6cacb115eca9ec233aae9743e999d42b761",
        "e4ad0961024a6677702463be5b0b7f9ae004a1629c44de539bee7d9cf7a51c18",
        "100e3b4078009ce96cf7bcf785898b2b6c8c87e53b1a6b8689bf00a831a037a0",
        "2b8b1df9676148a7b413256323441a44fe8a72dbdae8cd36c80c92722b858899",
        "40a3a3a66c58f3d1837e72b3cbcbc07ade73f08a000bc3591bed5460be572eb6",
    }
)


# Rights review only. No implicit training, portable proof or publication decision.
WITHDRAWN = frozenset()
# Neither unfiltered historical SFT pack is a current portable-proof snapshot.
LEGACY_SFT = frozenset(
    {
        "c5a535b86a260cc6f241e1e191b0126a7ccffdea4a1e32bf58adb88badb70536",
        "a01a32dbcee8bb209faeeaeac06a893b789fd54ad435b5a21526de25f7d894ab",
    }
)


def portable_pack(graph, key):
    authorize(graph, key, "supervision")
    node = graph[key]
    if (
        node["kind"] != "pack"
        or key in LEGACY_SFT
        or node.get("objective") != "portable_whole_segment"
        or not node.get("proof_gate")
    ):
        raise ValueError("portable evidence required")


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
    revoked = WITHDRAWN.union(revoked)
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
    revoked = WITHDRAWN.union(revoked)
    seen = set()
    while key is not None:
        node = images.get(key)
        if (
            not node
            or key != stamp(node)
            or key in seen
            or key in revoked
            or node["sha256"] in revoked
        ):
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
