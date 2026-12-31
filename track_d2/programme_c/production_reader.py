"""Production reader path (P0 f3730db as amended by f8df20e and 8a8e29f).

Separate from the draft reader (split_reader_v2_draft.py), which keeps
fixture-only rejection of live inputs. This path verifies a pinned admission
receipt binding the exact batch (manifest/pairs/evidence digests), target,
split, family decisions, hashes, counts and the shared train/search encoder
before loading anything. It returns only permitted decisions; where a decision
owner is missing it names the owner instead of deciding.

VERSIONED RECEIPT CONTRACT (agreed directly with Euler per f8df20e/8a8e29f;
Ribeiro audits asynchronously and never blocks admission):

- v1 (SCHEMA, "…-v1-draft", introduced in 72511fa): OLD SEMANTICS PRESERVED.
  Requires independent_verification=confirmed (owner Ribeiro) and granter in
  {director, owner}. Old receipts keep these rules.
- v2 (SCHEMA_V2, "…-v2-draft", contract_version "0.2-draft"): Euler owns
  private admission. Requires EXPLICIT, VALIDATED, SNAPSHOT-BOUND Euler
  production evidence (production_evidence{status=verified, verifier=Euler,
  evidence_digest, snapshot_bound==snapshot}). Independent audit status is
  kept DISTINCT (audit{status, coverage, receipt?}): it never blocks loading,
  is reported separately as audit coverage, and an audit receipt equal to the
  production evidence digest is refused (never fill an independent-audit field
  with a production result; never assume a missing check passed). Euler is an
  authorized private grantor under v2 (granted_by in {director, owner, Euler}).
  Material unresolved findings (>0) are a hard refuse.

Common required positives: source_rights=granted (owner Euler),
family_screening=confirmed with matching dispositions_digest (owner: the
authorized screening custodian — the zahedi operator per the owner's
21 December designation, CONTAMINATION.md), benchmark_exclusion=cleared
(custodian), withdrawal=active (else hard refuse). Eligibility marker must
equal ELIGIBILITY_MARKER with a permitted granter, else the batch is not
loaded and the missing owner is named. Fixture-only rejection of live inputs
in the draft reader is preserved.
"""
from hashlib import sha256
import json

from . import v2_fixture as F
from . import split_reader_v2_draft as R

SCHEMA = "formalmath-v0.1-admission-receipt-v1-draft"
SCHEMA_V2 = "formalmath-v0.1-admission-receipt-v2-draft"
CONTRACT_VERSION_V2 = "0.2-draft"
SPLIT = "v0.1-train-draft"
ELIGIBILITY_MARKER = "v0.1-train-admitted-draft"
PERMITTED_GRANTERS = ("director", "owner")               # v1 semantics
PERMITTED_GRANTERS_V2 = ("director", "owner", "Euler")   # v2: Euler may grant privately
RECEIPT_FIELDS = {"schema", "split", "target", "encoder", "snapshot", "rows",
                  "decisions", "eligibility"}
V2_RECEIPT_FIELDS = {"schema", "contract_version", "split", "target", "encoder",
                     "snapshot", "rows", "production_evidence", "decisions",
                     "audit", "eligibility"}
ROW_FIELDS = {"count", "occurrences", "classes", "pairs_digest", "evidence_digest"}
DECISION_FIELDS = {"independent_verification", "source_rights", "family_screening",
                   "benchmark_exclusion", "withdrawal"}
V2_DECISION_FIELDS = {"source_rights", "family_screening", "benchmark_exclusion",
                      "withdrawal", "unresolved_findings"}
PRODUCTION_EVIDENCE_FIELDS = {"status", "verifier", "evidence_digest", "snapshot_bound"}
AUDIT_FIELDS = {"status", "coverage", "receipt"}
TARGET_FIELDS = {"lean", "mathlib", "lock"}
ENCODER_FIELDS = {"controls", "goal_position_limit"}
HEX = set("0123456789abcdef")


def need(ok, stage):
    if not ok:
        raise ValueError("production reader mismatch: " + stage)


def digest(data):
    return sha256(data).hexdigest()


def is_hex64(value):
    return isinstance(value, str) and len(value) == 64 and set(value) <= HEX


def dispositions_digest(families):
    """Canonical digest over computed family dispositions (custodian binding)."""
    return digest(F.canon({"families": families}))


def _parse_receipt(receipt_bytes, pinned_digest):
    need(isinstance(receipt_bytes, bytes) and receipt_bytes.endswith(b"\n")
         and not receipt_bytes.endswith(b"\r\n"), "receipt framing")
    need(digest(receipt_bytes) == pinned_digest, "receipt pin (external)")
    try:
        obj = json.loads(receipt_bytes.decode("ascii"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("production reader mismatch: receipt parse")
    need(F.canon(obj) == receipt_bytes, "non-canonical receipt")
    need(isinstance(obj, dict), "receipt object")
    return obj


def _verify_common(obj, fields):
    need(set(obj) == fields, "receipt fields")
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
    need(isinstance(obj["eligibility"], dict)
         and set(obj["eligibility"]) == {"marker", "granted_by"}, "eligibility fields")


def verify_receipt(receipt_bytes, pinned_digest):
    """Verify pin, canonical form, schema and pinned constants; dispatch on version."""
    obj = _parse_receipt(receipt_bytes, pinned_digest)
    schema = obj.get("schema")
    if schema == SCHEMA:
        need(set(obj) == RECEIPT_FIELDS, "receipt fields")
        need(isinstance(obj["decisions"], dict)
             and set(obj["decisions"]) == DECISION_FIELDS, "decision fields")
        _verify_common(obj, RECEIPT_FIELDS)
    elif schema == SCHEMA_V2:
        need(set(obj) == V2_RECEIPT_FIELDS, "receipt fields (v2)")
        need(obj.get("contract_version") == CONTRACT_VERSION_V2, "contract version")
        _verify_common(obj, V2_RECEIPT_FIELDS)
        ev = obj["production_evidence"]
        need(isinstance(ev, dict) and set(ev) == PRODUCTION_EVIDENCE_FIELDS,
             "production evidence fields")
        need(ev["status"] == "verified" and ev["verifier"] == "Euler",
             "explicit verified Euler production evidence required")
        need(is_hex64(ev["evidence_digest"]), "production evidence digest")
        need(ev["snapshot_bound"] == obj["snapshot"],
             "production evidence must be snapshot-bound")
        need(isinstance(obj["decisions"], dict)
             and set(obj["decisions"]) == V2_DECISION_FIELDS, "decision fields (v2)")
        audit = obj["audit"]
        need(isinstance(audit, dict) and set(audit) == AUDIT_FIELDS, "audit fields")
        need(audit["status"] in ("pending", "in_progress", "confirmed", "discrepancies"),
             "audit status")
        if audit.get("receipt") is not None:
            need(is_hex64(audit["receipt"]), "audit receipt digest")
            need(audit["receipt"] != ev["evidence_digest"],
                 "independent-audit field filled with a production result")
    else:
        raise ValueError("production reader mismatch: unknown receipt schema")
    return obj


def _verify_batch(files, receipt, enforce_manifest_markers=False):
    """Shared batch verification: digests, wire contract, denominators, families.

    With enforce_manifest_markers (live v2 reload, Euler fd71495 invariant 3)
    the manifest split, schema and eligibility marker are enforced as well as
    the receipt's.
    """
    need(isinstance(files, dict) and set(files) == {F.MANIFEST, *F.FILES}, "inventory")
    need(digest(files[F.MANIFEST]) == receipt["snapshot"], "snapshot digest")
    need(digest(files[F.PAIRS]) == receipt["rows"]["pairs_digest"], "pairs digest")
    need(digest(files[F.EVIDENCE]) == receipt["rows"]["evidence_digest"], "evidence digest")
    manifest = R.parse_stream(files[F.MANIFEST], F.MANIFEST)
    need(len(manifest) == 1, "manifest single line")
    m = manifest[0]
    need(m.get("target") == receipt["target"], "manifest/receipt target consistency")
    if enforce_manifest_markers:
        need(m.get("split") == receipt["split"], "manifest split")
        need(m.get("schema") == F.SCHEMA, "manifest schema")
        need(m.get("eligibility") == ELIGIBILITY_MARKER, "manifest eligibility marker")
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
        R._check_pair(prow)
        need("id" not in erow, "id alias rejected; wire key is pair_id")
        need(set(erow) == R.EVIDENCE_FIELDS, "evidence fields")
        need(erow["pair_id"] == prow["pair_id"], "aligned evidence pair_id")
        need(prow["pair_id"] not in seen, "duplicate pair id")
        seen.add(prow["pair_id"])
        need(erow["class"] in R.CLASSES, "class")
        need(is_hex64(erow.get("family")), "family reference")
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
    return rows, occurrences, classes, families


def _screening_check(receipt, families):
    screening = receipt["decisions"]["family_screening"]
    need(screening.get("dispositions_digest") == dispositions_digest(families),
         "family screening digest (custodian decision binding)")
    return screening


def _eligibility_check(receipt, granters):
    el = receipt["eligibility"]
    if el["marker"] != ELIGIBILITY_MARKER or el["granted_by"] not in granters:
        return [{"decision": "eligibility", "owner": "director/owner"}]
    return []


def load_batch(files, receipt_bytes, pinned_digest):
    """Verify receipt + batch; return permitted decisions or raise on mismatch.

    v1 (old semantics preserved): independent_verification=confirmed required
    (owner Ribeiro); granters {director, owner}.
    v2: explicit verified snapshot-bound Euler production evidence required;
    audit status never blocks loading and is reported separately as audit
    coverage; granters {director, owner, Euler}; material unresolved findings
    are a hard refuse.
    """
    receipt = verify_receipt(receipt_bytes, pinned_digest)
    live_v2 = receipt["schema"] == SCHEMA_V2
    rows, occurrences, classes, families = _verify_batch(
        files, receipt, enforce_manifest_markers=live_v2)
    screening = _screening_check(receipt, families)
    d = receipt["decisions"]
    if receipt["schema"] == SCHEMA:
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
        awaiting += _eligibility_check(receipt, PERMITTED_GRANTERS)
        if awaiting:
            return {"loaded": False, "awaiting": awaiting, "families": families,
                    "rows": len(rows), "contract": "v1"}
        return {"loaded": True, "rows": rows, "count": len(rows),
                "occurrences": occurrences, "classes": classes, "families": families,
                "encoder": "science-handoff-8b shared train/search encoder ready",
                "contract": "v1"}
    # v2: Euler owns private admission; audit is asynchronous and separate.
    # Live-reload invariants (Euler fd71495):
    #  1. reject any family outside "continue" even if the digest matches;
    #  2. exactly zero material findings, negative counts rejected;
    #  3. manifest split/schema/eligibility enforced (in _verify_batch above);
    #  plus audit counts within the distinct denominator and independent
    #  evidence required for positive audit coverage.
    bad = sorted(f for f, disp in families.items() if disp != "continue")
    need(not bad, "family outside continue rejected on live v2 reload")
    awaiting = []
    if d["source_rights"].get("status") != "granted":
        awaiting.append({"decision": "source_rights", "owner": "Euler"})
    if screening.get("status") != "confirmed":
        awaiting.append({"decision": "family_screening", "owner": "screening custodian"})
    if d["benchmark_exclusion"].get("status") != "cleared":
        awaiting.append({"decision": "benchmark_exclusion", "owner": "screening custodian"})
    if d["withdrawal"].get("state") != "active":
        raise ValueError("production reader mismatch: withdrawal state not active")
    material = d["unresolved_findings"].get("material")
    need(type(material) is int and material == 0,
         "exactly zero material findings required (negative counts rejected)")
    audit = receipt["audit"]
    coverage = audit["coverage"]
    status = audit["status"]
    need(type(coverage) is int and 0 <= coverage <= len(rows),
         "audit coverage within the distinct denominator")
    need(len(rows) > 0, "empty selection produces no receipt")
    audit_receipt = audit.get("receipt")
    # Audit semantics mirrored from Euler 433fea6 / Ribeiro c216fdd (consumer
    # check): pending = zero coverage with null receipt; in_progress = positive
    # PARTIAL coverage with independent evidence; confirmed = FULL distinct
    # coverage with independent evidence; discrepancies block loading (named
    # owner) — an audit backlog alone never blocks, but findings do.
    if status == "pending":
        need(coverage == 0 and audit_receipt is None,
             "pending audit requires zero coverage and a null receipt")
    elif status == "in_progress":
        need(0 < coverage < len(rows) and is_hex64(audit_receipt),
             "in_progress audit requires positive partial coverage with independent evidence")
    elif status == "confirmed":
        need(coverage == len(rows) and is_hex64(audit_receipt),
             "confirmed audit requires full distinct coverage with independent evidence")
    elif status == "discrepancies":
        return {"loaded": False,
                "awaiting": [{"decision": "audit_discrepancies",
                              "owner": "Ribeiro (audit) / Euler (quarantine)"}],
                "families": families, "rows": len(rows), "contract": "v2",
                "audit_coverage": {"status": status, "coverage": coverage,
                                   "receipt": audit_receipt,
                                   "pending_rows": len(rows) - coverage}}
    awaiting += _eligibility_check(receipt, PERMITTED_GRANTERS_V2)
    audit_coverage = {"status": status, "coverage": coverage,
                      "receipt": audit_receipt,
                      "pending_rows": len(rows) - coverage}
    if awaiting:
        return {"loaded": False, "awaiting": awaiting, "families": families,
                "rows": len(rows), "contract": "v2", "audit_coverage": audit_coverage}
    return {"loaded": True, "rows": rows, "count": len(rows),
            "occurrences": occurrences, "classes": classes, "families": families,
            "encoder": "science-handoff-8b shared train/search encoder ready",
            "contract": "v2", "contract_version": receipt["contract_version"],
            "production_evidence": "verified Euler evidence "
                                   + receipt["production_evidence"]["evidence_digest"][:12],
            "audit_coverage": audit_coverage}
