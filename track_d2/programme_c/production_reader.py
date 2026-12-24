"""Production reader path (P0 directive f3730db, Zahedi/Vibe assignment).

Separate from the draft reader (split_reader_v2_draft.py), which keeps
fixture-only rejection of live inputs. This path verifies a pinned admission
receipt binding the exact batch (manifest/pairs/evidence digests), target,
split, family decisions, hashes, counts and the shared train/search encoder
before loading anything. It returns only permitted decisions; where a decision
owner is missing it names the owner instead of deciding.

Receipt contract v0.1-draft — proposed by Zahedi for Euler/Ribeiro confirmation
(Ribeiro 58a20cf: "Agree v2 receipts and independent reload with Zahedi";
posted in reports/track_d2/STATUS.md check-in 35). One canonical JSON line,
externally digest-pinned, fields:
  schema, split, target{lean,mathlib,lock},
  encoder{controls, goal_position_limit}   (shared train/search encoder, §8b)
  snapshot          (manifest digest of the exact batch)
  rows{count, occurrences, classes, pairs_digest, evidence_digest}
  decisions{independent_verification{status}, source_rights{status},
            family_screening{status, dispositions_digest},
            benchmark_exclusion{status}, withdrawal{state}}
  eligibility{marker, granted_by}
Required positive statuses: independent_verification=confirmed (owner
Ribeiro), source_rights=granted (owner Euler), family_screening=confirmed with
matching dispositions_digest (owner screening custodian), benchmark_exclusion=
cleared (owner screening custodian), withdrawal=active (else hard refuse).
Eligibility marker must equal ELIGIBILITY_MARKER with a permitted granter,
else the batch is not loaded and the missing owner is named.
"""
from hashlib import sha256
import json

from . import v2_fixture as F
from . import split_reader_v2_draft as R

SCHEMA = "formalmath-v0.1-admission-receipt-v1-draft"
SPLIT = "v0.1-train-draft"
ELIGIBILITY_MARKER = "v0.1-train-admitted-draft"
PERMITTED_GRANTERS = ("director", "owner")
RECEIPT_FIELDS = {"schema", "split", "target", "encoder", "snapshot", "rows",
                  "decisions", "eligibility"}
ROW_FIELDS = {"count", "occurrences", "classes", "pairs_digest", "evidence_digest"}
DECISION_FIELDS = {"independent_verification", "source_rights", "family_screening",
                   "benchmark_exclusion", "withdrawal"}
TARGET_FIELDS = {"lean", "mathlib", "lock"}
ENCODER_FIELDS = {"controls", "goal_position_limit"}


def need(ok, stage):
    if not ok:
        raise ValueError("production reader mismatch: " + stage)


def digest(data):
    return sha256(data).hexdigest()


def dispositions_digest(families):
    """Canonical digest over computed family dispositions (custodian binding)."""
    return digest(F.canon({"families": families}))


def verify_receipt(receipt_bytes, pinned_digest):
    """Verify the external pin, canonical form, schema and pinned constants."""
    need(isinstance(receipt_bytes, bytes) and receipt_bytes.endswith(b"\n")
         and not receipt_bytes.endswith(b"\r\n"), "receipt framing")
    need(digest(receipt_bytes) == pinned_digest, "receipt pin (external)")
    try:
        obj = json.loads(receipt_bytes.decode("ascii"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("production reader mismatch: receipt parse")
    need(F.canon(obj) == receipt_bytes, "non-canonical receipt")
    need(isinstance(obj, dict) and set(obj) == RECEIPT_FIELDS, "receipt fields")
    need(obj["schema"] == SCHEMA, "receipt schema")
    need(obj["split"] == SPLIT, "split")
    target = obj["target"]
    need(isinstance(target, dict) and set(target) == TARGET_FIELDS
         and target["lean"] == F.LEAN and target["mathlib"] == F.MATHLIB
         and target["lock"] == F.LOCK, "target constants")
    enc = obj["encoder"]
    need(isinstance(enc, dict) and set(enc) == ENCODER_FIELDS
         and enc["controls"] == list(F.CONTROLS)
         and enc["goal_position_limit"] == F.GOAL_LIMIT,
         "encoder schema (shared train/search encoder)")
    need(isinstance(obj["rows"], dict) and set(obj["rows"]) == ROW_FIELDS, "rows fields")
    need(isinstance(obj["decisions"], dict) and set(obj["decisions"]) == DECISION_FIELDS,
         "decision fields")
    need(isinstance(obj["eligibility"], dict)
         and set(obj["eligibility"]) == {"marker", "granted_by"}, "eligibility fields")
    return obj


def load_batch(files, receipt_bytes, pinned_digest):
    """Verify receipt + batch; return permitted decisions or raise on mismatch.

    Returns {"loaded": True, ...} only when every decision status is positive,
    the family-screening digest matches the computed dispositions, withdrawal is
    active and the eligibility marker/granter are permitted. Otherwise returns
    {"loaded": False, "awaiting": [{decision, owner}, ...]} naming the owner.
    Hard mismatches (digests, fields, constants, withdrawal) raise.
    """
    receipt = verify_receipt(receipt_bytes, pinned_digest)
    need(isinstance(files, dict) and set(files) == {F.MANIFEST, *F.FILES}, "inventory")
    need(digest(files[F.MANIFEST]) == receipt["snapshot"], "snapshot digest")
    need(digest(files[F.PAIRS]) == receipt["rows"]["pairs_digest"], "pairs digest")
    need(digest(files[F.EVIDENCE]) == receipt["rows"]["evidence_digest"], "evidence digest")
    manifest = R.parse_stream(files[F.MANIFEST], F.MANIFEST)
    need(len(manifest) == 1, "manifest single line")
    m = manifest[0]
    need(m.get("target") == receipt["target"], "manifest/receipt target consistency")
    pairs = R.parse_stream(files[F.PAIRS], F.PAIRS)
    evs = R.parse_stream(files[F.EVIDENCE], F.EVIDENCE)
    need(len(pairs) == len(evs) == m["count"] == receipt["rows"]["count"],
         "count denominator")
    seen = set()
    classes = {c: 0 for c in R.CLASSES}
    occurrences = 0
    family_origins = {}
    rows = []
    for prow, erow in zip(pairs, evs):
        goals, tactic = R._check_pair(prow)
        need("id" not in erow, "id alias rejected; wire key is pair_id")
        need(set(erow) == R.EVIDENCE_FIELDS, "evidence fields")
        need(erow["pair_id"] == prow["pair_id"], "aligned evidence pair_id")
        need(prow["pair_id"] not in seen, "duplicate pair id")
        seen.add(prow["pair_id"])
        need(erow["class"] in R.CLASSES, "class")
        need(is_hex_family(erow), "family reference")
        origins = erow["origins"]
        need(isinstance(origins, list) and origins, "origins nonempty")
        checked = [R._check_origin(o) for o in origins]
        classes[erow["class"]] += 1
        occurrences += len(checked)
        family_origins.setdefault(erow["family"], []).extend(checked)
        rows.append(prow["pair_id"])
    need(classes == m["classes"] == receipt["rows"]["classes"], "class denominator")
    need(occurrences == m["occurrences"] == receipt["rows"]["occurrences"],
         "occurrences denominator")
    families = {fam: R.family_disposition(origins)
                for fam, origins in family_origins.items()}
    screening = receipt["decisions"]["family_screening"]
    need(screening.get("dispositions_digest") == dispositions_digest(families),
         "family screening digest (custodian decision binding)")
    d = receipt["decisions"]
    awaiting = []
    if d["independent_verification"].get("status") != "confirmed":
        awaiting.append({"decision": "independent_verification", "owner": "Ribeiro"})
    if d["source_rights"].get("status") != "granted":
        awaiting.append({"decision": "source_rights", "owner": "Euler"})
    if screening.get("status") != "confirmed":
        awaiting.append({"decision": "family_screening", "owner": "screening custodian"})
    if d["benchmark_exclusion"].get("status") != "cleared":
        awaiting.append({"decision": "benchmark_exclusion", "owner": "screening custodian"})
    if d["withdrawal"].get("state") != "active":
        raise ValueError("production reader mismatch: withdrawal state not active")
    if awaiting:
        return {"loaded": False, "awaiting": awaiting, "families": families,
                "rows": len(rows)}
    el = receipt["eligibility"]
    if el["marker"] != ELIGIBILITY_MARKER or el["granted_by"] not in PERMITTED_GRANTERS:
        return {"loaded": False,
                "awaiting": [{"decision": "eligibility", "owner": "director/owner"}],
                "families": families, "rows": len(rows)}
    return {"loaded": True, "rows": rows, "count": len(rows),
            "occurrences": occurrences, "classes": classes, "families": families,
            "encoder": "science-handoff-8b shared train/search encoder ready"}


def is_hex_family(erow):
    fam = erow.get("family")
    return isinstance(fam, str) and len(fam) == 64 and R.is_hex(fam)
