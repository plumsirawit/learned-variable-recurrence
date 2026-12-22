from collections import Counter
from unittest import TestCase

from .supply_live import reconcile_visible


class CrossOfferTests(TestCase):
    def test_distinct_roles(self):
        proof = dict(admitted=Counter(records=3, input=10, answer=8))
        source = dict(admitted=Counter(records=3, input=18, answer=0))
        packed = Counter(records=2, duplicates=1, content=13)
        reconcile_visible(proof, packed + Counter(labels=7), True)
        reconcile_visible(source, packed, False)
        self.assertEqual(proof["cross_offer_duplicate"], Counter(records=1, input=2, answer=3))
        self.assertEqual(source["cross_offer_duplicate"], Counter(records=1, input=5))
        self.assertEqual(proof["admitted"]["answer"], 5)

    def test_count_or_token_drift(self):
        for records, content, duplicates in [(2, 13, 0), (3, 17, 0), (2, 25, 1)]:
            with self.assertRaises(ValueError):
                reconcile_visible(
                    dict(admitted=Counter(records=3, input=18)),
                    Counter(records=records, content=content, duplicates=duplicates),
                    False,
                )


class DomainTests(TestCase):
    def test_pending_is_never_admitted(self):
        from .supply_live import pending_math, load, store

        reports = store.ROOT.parent / "lvr-track-e/reports/track_e"
        if not (reports / "screening5.json").exists():
            self.skipTest("requires companion E worktree")
        reg = load(reports / "screening5.json")
        review = load(reports / "lineage.json")["screening5"]
        vocab = review["vocab_measurement"]
        self.assertEqual(
            pending_math(reg, review, vocab), Counter(records=92, input=3274, answer=1911)
        )
        for change in (dict(admitted=1), dict(uses=["source_lm"]), dict(release=True)):
            with self.assertRaises(ValueError):
                pending_math(reg, dict(review, **change), vocab)
        reg["domainfinite"]["retained"] -= 1
        with self.assertRaises(ValueError):
            pending_math(reg, review, vocab)


class PublishedReceipts(TestCase):
    def test_current_census_and_production_are_pinned(self):
        from pathlib import Path
        from .supply_live import load, sha, SNAPSHOT, store
        from .shards import encode
        from hashlib import sha256

        root = Path(__file__).resolve().parents[1] / "reports/track_d2"
        lineage = load(root / "lineage.json")
        active = lineage["incremental_candidate"]
        production = lineage["production_21"]
        self.assertEqual(sha(root / production["receipt"]), production["sha256"])
        self.assertEqual(sha(root / "supply.json"), active["census"])
        self.assertEqual(sha(root / "study_views.json"), active["pre_holdout_views"])
        census = load(root / "supply.json")
        self.assertEqual(SNAPSHOT, active["snapshot"])
        self.assertEqual(SNAPSHOT, census["snapshot"])
        self.assertEqual(SNAPSHOT, load(root / "study_views.json")["root"])
        self.assertEqual(active["consumer"], store.E_REV)
        self.assertEqual(active["parents"], census["parents"])
        self.assertEqual(set(store.OFFERS), set(active["evidence"]))
        for label, offer in store.OFFERS.items():
            entry = active["evidence"][label]
            self.assertEqual(sha256(encode(entry)).hexdigest(), offer["commitment"])
            self.assertEqual(entry["manifest"], offer["pin"])


class WaveSupply(TestCase):
    def test_pending_does_not_modify_frozen_pack(self):
        from .supply_live import pending_math, load, store

        reports = store.ROOT.parent / "lvr-track-e/reports/track_e"
        if not (reports / "screening6.json").exists():
            self.skipTest("requires companion E worktree")
        reg = load(reports / "screening6.json")
        review = load(reports / "lineage.json")["screening6"]
        vocab = review["vocab_measurement"]
        self.assertEqual(
            pending_math(reg, review, vocab), Counter(records=144, input=5251, answer=2900)
        )
        review["post_replay"]["inventory"]["nestpilot"]["clean"]["answer"] += 1
        with self.assertRaises(ValueError):
            pending_math(reg, review, vocab)


class DualIntake(TestCase):
    def test_held_drafts_and_grants(self):
        from pathlib import Path
        from .supply_live import distribution_counts, load, pending_math, store

        reports = store.ROOT.parent / "lvr-track-e/reports/track_e"
        if not (reports / "screening10.json").exists():
            self.skipTest("requires companion E worktree")
        g = load(reports / "lineage.json")
        census = load(Path(__file__).resolve().parents[1] / "reports/track_d2/supply.json")
        front = load(reports / "screening9.json")
        extra = load(reports / "screening10.json")
        math = pending_math(front, g["screening9"], census["tokenizer"])
        lean, _ = distribution_counts(g["screening10"], extra)
        self.assertEqual(math + lean, Counter(records=23, input=995, answer=2895))
        self.assertEqual(
            {k for k in store.OFFERS if not k.startswith("source_")},
            {k.removeprefix("source_") for k in store.OFFERS if k.startswith("source_") and k not in store.DEFINITIONS},
        )
        self.assertNotIn("midpilot", store.OFFERS)
        self.assertNotIn("frontorder1", store.OFFERS)
        g["screening10"]["draft"]["extralane5"]["evidence"] = "changed"
        with self.assertRaises(ValueError):
            distribution_counts(g["screening10"], extra)


class QuarantineAudit(TestCase):
    def test_preserved_invalid_receipt_is_never_an_offer(self):
        from hashlib import sha256
        from pathlib import Path
        from .supply_live import load, store
        from .shards import encode

        reports = store.ROOT.parent / "lvr-track-e/reports/track_e"
        if not (reports / "lineage.json").exists():
            self.skipTest("requires companion E worktree")
        receipt = load(reports / "lineage.json")["quarantine18a"]
        local = Path(__file__).resolve().parents[1] / "reports/track_d2"
        record = load(local / "lineage.json")["quarantine18a"]
        self.assertEqual(sha256(encode(receipt)).hexdigest(), record["receipt"])
        self.assertEqual(len(receipt["files"]), 7)
        for entry in (record, receipt):
            self.assertEqual(entry["records"], 558)
            self.assertFalse(entry["screened"] or entry["admitted"] or entry["uses"])
            self.assertFalse(entry["training_authorization"] or entry["release"])
        original = {v["manifest"] for v in receipt["files"].values()}
        self.assertTrue(original.isdisjoint(load(Path(__file__).parent / "custody/offers.json")))
        self.assertTrue(original.isdisjoint(v["pin"] for v in store.OFFERS.values()))


class SyntheticSeparation(TestCase):
    def test_corrected_registry_and_external_views(self):
        from .supply_live import pending_math, store, load

        reports = store.ROOT.parent / "lvr-track-e/reports/track_e"
        if not (reports / "screening12.json").exists():
            self.skipTest("requires companion E worktree")
        graph = load(reports / "lineage.json")
        r = graph["screening12"]
        self.assertEqual(
            pending_math(load(reports / "screening12.json"), r, r["vocab_measurement"]),
            Counter(records=51, input=2378, answer=1286),
        )
        self.assertFalse(any("synthetic" in k for k in store.OFFERS))


class QualifiedIdentifierTests(TestCase):
    def test_modifier_still_excluded(self):
        from . import scale_store as s
        from hashlib import sha256

        i = list(s.OFFERS).index("jamespivotgray") + 1

        def check(label, idx=i):
            x = "theorem test : " + label + " :="
            y = " by rfl"
            s.valid(["whole", sha256((x + y).encode()).hexdigest(), x, y], idx)

        check("Example.Partial")
        for bad in ["Partial", "Example.partial", "Example.Partial -- text", "partial"]:
            with self.assertRaises(ValueError):
                check(bad)
        with self.assertRaises(ValueError):
            check("Example.Partial", 1)


class DetachedSourceTests(TestCase):
    def test_no_proof_role_or_scope_drift(self):
        from .supply_live import store, load
        from hashlib import sha256

        graph = load(store.ROOT.parent / "lvr-track-e/reports/track_e/lineage.json")
        for label in store.DEFINITIONS:
            key = {store.FOUNDATION_SOURCE: "source_verification_84", store.ALPHA_SOURCE: "release_verification_86"}
            review = graph[key.get(label, "source_verification_77")]
            self.assertNotIn(label.removeprefix("source_"), store.OFFERS)
            entry = graph[label]["decision"]
            store.definition_receipt(label, entry, review)
            with self.assertRaises(ValueError):
                wrong = "84" if label not in key else "77"
                store.definition_receipt(label, entry, graph["source_verification_" + wrong])
            for edit in (dict(proof_parent="x"), dict(uses=["proof_supervision"]),
                         dict(training=True), dict(release=True), dict(replay={}),
                         dict(kind="proof"), dict(teacher="x"), dict(admitted=0)):
                with self.assertRaises(ValueError):
                    store.definition_receipt(label, dict(entry, **edit), review)
            i = list(store.OFFERS).index(label) + 1
            for role, x, y in [("whole", "def x : Nat :=", " 1"),
                               ("source", "theorem x : True := by trivial", ""),
                               ("source", "def x : Nat := 1 -- note", "")]:
                with self.assertRaises(ValueError):
                    store.valid([role, sha256((x+y).encode()).hexdigest(), x, y], i)
