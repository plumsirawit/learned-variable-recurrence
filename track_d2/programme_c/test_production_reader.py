"""Tests for the production reader path (P0 f3730db). Synthetic receipts only."""
import json
import unittest

from . import v2_fixture as F
from . import split_reader_v2_draft as R
from . import production_reader as P


def make_receipt(files, **overrides):
    """Canonical receipt over the given files with all-positive decisions.

    Top-level dict overrides deep-merge one level (e.g. decisions={...} replaces
    the named sub-decisions); other values replace the key outright.
    """
    manifest = json.loads(files[F.MANIFEST].decode("ascii"))
    evs = [json.loads(l) for l in files[F.EVIDENCE].splitlines()]
    family_origins = {}
    for ev in evs:
        family_origins.setdefault(ev["family"], []).extend(ev["origins"])
    families = {fam: R.family_disposition(o) for fam, o in family_origins.items()}
    receipt = {
        "schema": P.SCHEMA,
        "split": P.SPLIT,
        "target": {"lean": F.LEAN, "mathlib": F.MATHLIB, "lock": F.LOCK},
        "encoder": {"controls": list(F.CONTROLS), "goal_position_limit": F.GOAL_LIMIT},
        "snapshot": P.digest(files[F.MANIFEST]),
        "rows": {
            "count": manifest["count"],
            "occurrences": manifest["occurrences"],
            "classes": manifest["classes"],
            "pairs_digest": P.digest(files[F.PAIRS]),
            "evidence_digest": P.digest(files[F.EVIDENCE]),
        },
        "decisions": {
            "independent_verification": {"status": "confirmed"},
            "source_rights": {"status": "granted"},
            "family_screening": {"status": "confirmed",
                                 "dispositions_digest": P.dispositions_digest(families)},
            "benchmark_exclusion": {"status": "cleared"},
            "withdrawal": {"state": "active"},
        },
        "eligibility": {"marker": P.ELIGIBILITY_MARKER, "granted_by": "director"},
    }
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(receipt.get(key), dict):
            receipt[key] = {**receipt[key], **value}
        else:
            receipt[key] = value
    raw = F.canon(receipt)
    return raw, P.digest(raw)


class ProductionReaderTest(unittest.TestCase):
    def setUp(self):
        self.files = F.fixture()

    def test_positive_receipt_loads(self):
        raw, pin = make_receipt(self.files)
        result = P.load_batch(self.files, raw, pin)
        self.assertTrue(result["loaded"])
        self.assertEqual(result["count"], 5)
        self.assertEqual(result["occurrences"], 7)
        self.assertEqual(result["classes"], {"A": 2, "B": 2, "C": 1})
        self.assertEqual(set(result["families"].values()), {"continue"})
        self.assertIn("encoder", result)

    def test_stale_pin_rejected(self):
        raw, _ = make_receipt(self.files)
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, "0" * 64)

    def test_missing_receipt_field_rejected(self):
        raw, _ = make_receipt(self.files)
        obj = json.loads(raw.decode("ascii"))
        del obj["snapshot"]
        raw2 = F.canon(obj)
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw2, P.digest(raw2))

    def test_snapshot_mismatch_rejected(self):
        raw, pin = make_receipt(self.files)
        other = F.held_cases()["benchmark_family_match"]
        with self.assertRaises(ValueError):
            P.load_batch(other, raw, pin)

    def test_tampered_batch_rejected(self):
        raw, pin = make_receipt(self.files)
        tampered = dict(self.files)
        tampered[F.PAIRS] = self.files[F.PAIRS] + b"\n"
        with self.assertRaises(ValueError):
            P.load_batch(tampered, raw, pin)

    def test_pending_decisions_name_owners(self):
        raw, pin = make_receipt(self.files, decisions={
            "independent_verification": {"status": "pending"},
            "source_rights": {"status": "pending"},
            "benchmark_exclusion": {"status": "pending"},
        })
        result = P.load_batch(self.files, raw, pin)
        self.assertFalse(result["loaded"])
        owners = {a["owner"] for a in result["awaiting"]}
        self.assertEqual(owners, {"Ribeiro", "Euler", "screening custodian"})

    def test_family_screening_digest_mismatch_rejected(self):
        raw, pin = make_receipt(self.files, decisions={
            "family_screening": {"status": "confirmed", "dispositions_digest": "0" * 64}})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_withdrawn_state_refused(self):
        raw, pin = make_receipt(self.files, decisions={"withdrawal": {"state": "withdrawn"}})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_wrong_eligibility_marker_names_owner(self):
        raw, pin = make_receipt(self.files, eligibility={
            "marker": "something-else", "granted_by": "director"})
        result = P.load_batch(self.files, raw, pin)
        self.assertFalse(result["loaded"])
        self.assertEqual(result["awaiting"],
                         [{"decision": "eligibility", "owner": "director/owner"}])

    def test_unpermitted_granter_names_owner(self):
        raw, pin = make_receipt(self.files, eligibility={
            "marker": P.ELIGIBILITY_MARKER, "granted_by": "stranger"})
        result = P.load_batch(self.files, raw, pin)
        self.assertFalse(result["loaded"])
        self.assertEqual(result["awaiting"],
                         [{"decision": "eligibility", "owner": "director/owner"}])

    def test_wrong_target_rejected(self):
        raw, pin = make_receipt(self.files, target={
            "lean": "v0.0", "mathlib": F.MATHLIB, "lock": F.LOCK})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_wrong_encoder_schema_rejected(self):
        raw, pin = make_receipt(self.files, encoder={
            "controls": ["PAD", "SEP", "EOS", "UNK"], "goal_position_limit": 1200})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_draft_reader_still_refuses_live_inputs(self):
        # P0: preserve fixture-only rejection of live inputs in the draft reader.
        cases = F.held_cases()
        files = cases["live_eligibility_marker"]
        with self.assertRaises(ValueError):
            R.read_v2(files, P.digest(files[F.MANIFEST]))


def live_files(files):
    """Rewrite a synthetic manifest to live v2 style (split/schema/eligibility
    marker), per Euler fd71495 invariant 3. Idempotent."""
    m = json.loads(files[F.MANIFEST].decode("ascii"))
    m["split"] = P.SPLIT
    m["schema"] = F.SCHEMA
    m["eligibility"] = P.ELIGIBILITY_MARKER
    out = dict(files)
    out[F.MANIFEST] = F.canon(m)
    return out


def make_receipt_v2(files, **overrides):
    """Canonical v2 receipt (f8df20e/8a8e29f): explicit snapshot-bound Euler
    production evidence, distinct asynchronous audit, Euler permitted grantor.
    Callers pass live-style files (see live_files) so the manifest
    split/schema/eligibility invariant holds for both receipt and batch."""
    manifest = json.loads(files[F.MANIFEST].decode("ascii"))
    evs = [json.loads(l) for l in files[F.EVIDENCE].splitlines()]
    family_origins = {}
    for ev in evs:
        family_origins.setdefault(ev["family"], []).extend(ev["origins"])
    families = {fam: R.family_disposition(o) for fam, o in family_origins.items()}
    receipt = {
        "schema": P.SCHEMA_V2,
        "contract_version": P.CONTRACT_VERSION_V2,
        "split": P.SPLIT,
        "target": {"lean": F.LEAN, "mathlib": F.MATHLIB, "lock": F.LOCK},
        "encoder": {"controls": list(F.CONTROLS), "goal_position_limit": F.GOAL_LIMIT},
        "snapshot": P.digest(files[F.MANIFEST]),
        "rows": {
            "count": manifest["count"],
            "occurrences": manifest["occurrences"],
            "classes": manifest["classes"],
            "pairs_digest": P.digest(files[F.PAIRS]),
            "evidence_digest": P.digest(files[F.EVIDENCE]),
        },
        "production_evidence": {
            "status": "verified",
            "verifier": "Euler",
            "evidence_digest": P.digest(b"euler-production-evidence/" + files[F.PAIRS]),
            "snapshot_bound": P.digest(files[F.MANIFEST]),
        },
        "decisions": {
            "source_rights": {"status": "granted"},
            "family_screening": {"status": "confirmed",
                                 "dispositions_digest": P.dispositions_digest(families)},
            "benchmark_exclusion": {"status": "cleared"},
            "withdrawal": {"state": "active"},
            "unresolved_findings": {"material": 0},
        },
        "audit": {"status": "pending", "coverage": 0, "receipt": None},
        "eligibility": {"marker": P.ELIGIBILITY_MARKER, "granted_by": "Euler"},
    }
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(receipt.get(key), dict):
            receipt[key] = {**receipt[key], **value}
        else:
            receipt[key] = value
    raw = F.canon(receipt)
    return raw, P.digest(raw)


class ProductionReaderV2Test(unittest.TestCase):
    """Versioned contract v2 (owner 8a8e29f first implementation task)."""

    def setUp(self):
        self.files = live_files(F.fixture())

    def test_euler_receipt_loads_with_audit_pending(self):
        # Owner task: demonstrate a valid Euler receipt loading with audit pending.
        raw, pin = make_receipt_v2(self.files)
        result = P.load_batch(self.files, raw, pin)
        self.assertTrue(result["loaded"])
        self.assertEqual(result["contract"], "v2")
        self.assertEqual(result["count"], 5)
        # audit coverage recorded separately; audit backlog does not block
        self.assertEqual(result["audit_coverage"]["status"], "pending")
        self.assertIn("production_evidence", result)

    def test_absent_production_evidence_rejected(self):
        raw, _ = make_receipt_v2(self.files)
        obj = json.loads(raw.decode("ascii"))
        del obj["production_evidence"]
        raw2 = F.canon(obj)
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw2, P.digest(raw2))

    def test_unverified_production_evidence_rejected(self):
        raw, pin = make_receipt_v2(self.files, production_evidence={
            "status": "pending", "verifier": "Euler",
            "evidence_digest": "a" * 64, "snapshot_bound": P.digest(self.files[F.MANIFEST])})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_non_euler_verifier_rejected(self):
        raw, pin = make_receipt_v2(self.files, production_evidence={
            "status": "verified", "verifier": "Ribeiro",
            "evidence_digest": "a" * 64, "snapshot_bound": P.digest(self.files[F.MANIFEST])})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_unsnapshot_bound_evidence_rejected(self):
        raw, pin = make_receipt_v2(self.files, production_evidence={
            "status": "verified", "verifier": "Euler",
            "evidence_digest": "a" * 64, "snapshot_bound": "0" * 64})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_audit_field_filled_with_production_result_rejected(self):
        # Never fill an independent-audit field with a production result.
        raw, _ = make_receipt_v2(self.files)
        obj = json.loads(raw.decode("ascii"))
        obj["audit"]["receipt"] = obj["production_evidence"]["evidence_digest"]
        obj["audit"]["status"] = "confirmed"
        raw2 = F.canon(obj)
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw2, P.digest(raw2))

    def test_audit_confirmed_with_distinct_receipt_loads(self):
        raw, pin = make_receipt_v2(self.files, audit={
            "status": "confirmed", "coverage": 5, "receipt": "b" * 64})
        result = P.load_batch(self.files, raw, pin)
        self.assertTrue(result["loaded"])
        self.assertEqual(result["audit_coverage"]["status"], "confirmed")
        self.assertEqual(result["audit_coverage"]["coverage"], 5)

    def test_euler_grantor_permitted_under_v2(self):
        raw, pin = make_receipt_v2(self.files, eligibility={
            "marker": P.ELIGIBILITY_MARKER, "granted_by": "Euler"})
        self.assertTrue(P.load_batch(self.files, raw, pin)["loaded"])

    def test_unapproved_grantor_rejected_v2(self):
        raw, pin = make_receipt_v2(self.files, eligibility={
            "marker": P.ELIGIBILITY_MARKER, "granted_by": "Ribeiro"})
        result = P.load_batch(self.files, raw, pin)
        self.assertFalse(result["loaded"])
        self.assertEqual(result["awaiting"],
                         [{"decision": "eligibility", "owner": "director/owner"}])

    def test_invalid_rights_names_euler_v2(self):
        raw, pin = make_receipt_v2(self.files, decisions={
            "source_rights": {"status": "pending"}})
        result = P.load_batch(self.files, raw, pin)
        self.assertFalse(result["loaded"])
        self.assertIn({"decision": "source_rights", "owner": "Euler"}, result["awaiting"])

    def test_invalid_screening_v2(self):
        raw, pin = make_receipt_v2(self.files, decisions={
            "family_screening": {"status": "pending",
                                 "dispositions_digest": "0" * 64}})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_withdrawal_refused_v2(self):
        raw, pin = make_receipt_v2(self.files, decisions={"withdrawal": {"state": "withdrawn"}})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_material_unresolved_findings_refused(self):
        raw, pin = make_receipt_v2(self.files, decisions={
            "unresolved_findings": {"material": 3}})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_old_v1_semantics_preserved(self):
        # Old receipts keep old rules: Ribeiro confirmation required and only
        # director/owner may grant — Euler is NOT a permitted v1 granter.
        raw, pin = make_receipt(self.files, eligibility={
            "marker": P.ELIGIBILITY_MARKER, "granted_by": "Euler"})
        result = P.load_batch(self.files, raw, pin)
        self.assertFalse(result["loaded"])
        self.assertEqual(result["contract"], "v1")
        raw2, pin2 = make_receipt(self.files, decisions={
            "independent_verification": {"status": "pending"}})
        result2 = P.load_batch(self.files, raw2, pin2)
        self.assertFalse(result2["loaded"])
        self.assertIn({"decision": "independent_verification", "owner": "Ribeiro"},
                      result2["awaiting"])

    def test_non_continue_family_rejected_on_live_reload(self):
        # Euler fd71495 invariant 1: reject any family outside continue even
        # when the disposition digest matches.
        files = live_files(F.held_cases()["benchmark_family_match"])  # fam-a excluded
        raw, pin = make_receipt_v2(files)
        with self.assertRaises(ValueError):
            P.load_batch(files, raw, pin)

    def test_negative_material_findings_rejected(self):
        # Euler fd71495 invariant 2: exactly zero, negative counts rejected.
        raw, pin = make_receipt_v2(self.files, decisions={
            "unresolved_findings": {"material": -1}})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_manifest_markers_enforced_on_live_reload(self):
        # Euler fd71495 invariant 3: manifest split/schema/eligibility marker
        # enforced as well as the receipt's (fixture-style manifest refused).
        files = F.fixture()  # fixture-style manifest (split "fixture")
        raw, pin = make_receipt_v2(files)
        with self.assertRaises(ValueError):
            P.load_batch(files, raw, pin)

    def test_audit_coverage_within_distinct_denominator(self):
        raw, pin = make_receipt_v2(self.files, audit={
            "status": "confirmed", "coverage": 99, "receipt": "b" * 64})
        with self.assertRaises(ValueError):
            P.load_batch(self.files, raw, pin)

    def test_positive_audit_coverage_requires_independent_evidence(self):
        for audit in ({"status": "confirmed", "coverage": 5, "receipt": None},
                      {"status": "in_progress", "coverage": 2, "receipt": None}):
            raw, pin = make_receipt_v2(self.files, audit=audit)
            with self.assertRaises(ValueError):
                P.load_batch(self.files, raw, pin)

    def test_audit_pending_null_receipt_loads(self):
        # Euler fd71495: v0.2-draft accepted with the audit receipt field
        # explicitly null while pending.
        raw, pin = make_receipt_v2(self.files, audit={
            "status": "pending", "coverage": 0, "receipt": None})
        result = P.load_batch(self.files, raw, pin)
        self.assertTrue(result["loaded"])
        self.assertIsNone(result["audit_coverage"]["receipt"])

    def test_audit_status_coverage_matrix(self):
        # Mirror of Euler 433fea6 / Ribeiro c216fdd on the consumer: pending =
        # zero coverage + null receipt; in_progress = positive PARTIAL coverage
        # + independent evidence; confirmed = FULL distinct coverage + evidence;
        # pending rows reported as distinct minus verified coverage.
        count = 5
        cases = [
            ("pending", 0, None, True),
            ("pending", 1, "c" * 64, False),
            ("pending", 0, "c" * 64, False),
            ("in_progress", 2, "c" * 64, True),
            ("in_progress", 0, "c" * 64, False),
            ("in_progress", 5, "c" * 64, False),
            ("confirmed", 5, "c" * 64, True),
            ("confirmed", 4, "c" * 64, False),
            ("confirmed", 0, "c" * 64, False),
        ]
        for status, cov, receipt, should_load in cases:
            with self.subTest(status=status, coverage=cov, receipt=bool(receipt)):
                raw, pin = make_receipt_v2(self.files, audit={
                    "status": status, "coverage": cov, "receipt": receipt})
                if should_load:
                    result = P.load_batch(self.files, raw, pin)
                    self.assertTrue(result["loaded"])
                    self.assertEqual(result["audit_coverage"]["pending_rows"],
                                     count - cov)
                else:
                    with self.assertRaises(ValueError):
                        P.load_batch(self.files, raw, pin)

    def test_audit_discrepancies_block_with_named_owner(self):
        raw, pin = make_receipt_v2(self.files, audit={
            "status": "discrepancies", "coverage": 1, "receipt": "c" * 64})
        result = P.load_batch(self.files, raw, pin)
        self.assertFalse(result["loaded"])
        self.assertEqual(result["awaiting"][0]["decision"], "audit_discrepancies")


if __name__ == "__main__":
    unittest.main()
