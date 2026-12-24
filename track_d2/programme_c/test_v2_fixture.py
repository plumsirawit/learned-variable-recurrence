"""Tests for the DRAFT v2 fixture generator and reader. Synthetic data only."""
import unittest

from . import v2_fixture as F
from . import split_reader_v2_draft as R


def manifest_pin(files):
    return F.digest(files[F.MANIFEST])


def make_vocab(*strings):
    chars = sorted(set("".join(strings)))
    return {c: i + len(F.CONTROLS) for i, c in enumerate(chars)}


class ValidFixtureTest(unittest.TestCase):
    def setUp(self):
        self.files = F.fixture()
        self.pin = manifest_pin(self.files)

    def test_valid_fixture_passes_with_zero_held(self):
        result = R.read_v2(self.files, self.pin)
        self.assertEqual(result["count"], 5)
        self.assertEqual(result["occurrences"], 7)
        self.assertEqual(result["classes"], {"A": 2, "B": 2, "C": 1})
        self.assertEqual(result["held_origins"], 0)
        self.assertEqual(result["dispositions"]["continue"], 7)

    def test_external_pin_required(self):
        with self.assertRaises(ValueError):
            R.read_v2(self.files, "0" * 64)

    def test_stream_digest_tamper_rejected(self):
        files = dict(self.files)
        files[F.PAIRS] = files[F.PAIRS].replace(b"trivial", b"triviaX", 1)
        with self.assertRaises(ValueError):
            R.read_v2(files, self.pin)

    def test_v1_reader_untouched(self):
        import hashlib
        from pathlib import Path
        path = Path(__file__).resolve().parent / "split_reader.py"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "3ee4278c687479eaac4206e56911dcd881dae14ebbe99e40aeaa7fbe7a7dff57")

    def test_v1_id_matches_v1_algorithm(self):
        try:
            from . import split_reader as v1
        except Exception:
            self.skipTest("v1 import chain unavailable in this environment")
        files = F.fixture()
        result = R.read_v2(files, manifest_pin(files))
        for row in result["rows"]:
            if len(row["goals"]) == 1:
                self.assertEqual(F.v1_id(row["goals"][0], row["tactic"]),
                                 v1.identity(row["goals"][0], row["tactic"]))


class HeldCasesTest(unittest.TestCase):
    def test_all_held_cases_refused_or_held(self):
        cases = F.held_cases()
        self.assertGreaterEqual(len(cases), 20)
        for name, files in cases.items():
            with self.subTest(case=name):
                pin = manifest_pin(files)
                try:
                    result = R.read_v2(files, pin)
                except ValueError:
                    continue  # hard rejection is an acceptable disposition
                # If it parsed, the defect must surface as at least one held origin;
                # unmutated rows may legitimately continue.
                self.assertGreater(result["held_origins"], 0, name)

    def test_specific_dispositions(self):
        cases = F.held_cases()
        bench = R.read_v2(cases["benchmark_family_match"],
                          manifest_pin(cases["benchmark_family_match"]))
        self.assertEqual(bench["dispositions"]["excluded"], 1)
        chrono = R.read_v2(cases["chrono_family_match"],
                           manifest_pin(cases["chrono_family_match"]))
        self.assertEqual(chrono["dispositions"]["pending-outside-v0.1"], 1)
        unresolved = R.read_v2(cases["unresolved_family_match"],
                               manifest_pin(cases["unresolved_family_match"]))
        self.assertEqual(unresolved["dispositions"]["pending"], 1)
        after = R.read_v2(cases["after_pin_date"], manifest_pin(cases["after_pin_date"]))
        self.assertEqual(after["dispositions"]["date-held-conservative"], 1)

    def test_family_conflicts_rejected(self):
        cases = F.held_cases()
        for name in ("family_conflict_declaration", "family_conflict_same_goal"):
            with self.subTest(case=name), self.assertRaises(ValueError):
                R.read_v2(cases[name], manifest_pin(cases[name]))


class EncodingTest(unittest.TestCase):
    def test_e3_e4_flat_joins_collide_v2_distinct(self):
        e3, e4, col_dl, col_sl, distinct = F.e3_e4_collision_demo()
        self.assertTrue(col_dl)
        self.assertTrue(distinct)
        e3b = ["⊢ a\n⊢ b"]  # one goal containing a single LF
        self.assertEqual(F.flat_join(e3b, "\n"), F.flat_join(["⊢ a", "⊢ b"], "\n"))
        self.assertNotEqual(F.pair_id(e3b, "t"), F.pair_id(["⊢ a", "⊢ b"], "t"))

    def test_gsep_encoding_positions(self):
        goals = ["⊢ True", "⊢ True"]
        tactic = "exact h"
        vocab = make_vocab("".join(goals) + tactic)
        ids = R.encode_model_input(goals, tactic, vocab)
        self.assertEqual(sum(1 for x in ids if x == F.GSEP), 1)  # one boundary, one position
        self.assertEqual(ids[-1], F.CONTROLS.index("EOS"))
        self.assertEqual(ids[-2 - len(tactic)], F.CONTROLS.index("SEP"))
        self.assertEqual(len(F.CONTROLS), 5)  # reserved controls 4 -> 5 with GSEP

    def test_goal_containing_separator_text_stays_unambiguous(self):
        goals = ["GSEP"]
        tactic = "rfl"
        vocab = make_vocab("".join(goals) + tactic)
        ids = R.encode_model_input(goals, tactic, vocab)
        self.assertNotIn(F.GSEP, ids[:-3])  # no control token inside the goal text


class ProjectionTest(unittest.TestCase):
    def _rows(self, goal_lists, tactic="rfl"):
        return [dict(id=F.pair_id(g, tactic), goals=g, tactic=tactic) for g in goal_lists]

    def test_no_truncation_below_limit(self):
        rows = self._rows([["⊢ True"], ["⊢ True", "⊢ True"]])
        rep = R.projection_report(rows, limit=1200)
        self.assertEqual(rep["collision_groups"], [])
        self.assertTrue(all(not r["leading_goals_lost"] for r in rep["rows"]))

    def test_collision_group_detected(self):
        shared = "z" * 1200
        rows = self._rows([["prefix-a", shared], ["prefix-b-longer", shared]])
        rep = R.projection_report(rows, limit=1200)
        self.assertEqual(len(rep["collision_groups"]), 1)
        self.assertEqual(rep["distinct_full_arrays"], 2)
        self.assertEqual(rep["distinct_projections"], 1)

    def test_leading_goal_loss_and_main_goal_classification(self):
        goals = ["g" * 700, "h" * 700, "i" * 700]  # 2102 tokens with GSEPs > 1200
        rep = R.projection_report(self._rows([goals]), limit=1200)
        r = rep["rows"][0]
        self.assertEqual(r["leading_goals_lost"], 1)  # first goal entirely before window
        self.assertTrue(r["main_goal_lost"])
        self.assertFalse(r["main_goal_cut_in_part"])
        rep2 = R.projection_report(self._rows([["g" * 1300]]), limit=1200)
        self.assertTrue(rep2["rows"][0]["main_goal_cut_in_part"])
        self.assertFalse(rep2["rows"][0]["main_goal_lost"])

    def test_tactic_disambiguates_suffix_collisions(self):
        shared = "z" * 1200
        rows = [dict(id=F.pair_id(["a", shared], "t1"), goals=["a", shared], tactic="t1"),
                dict(id=F.pair_id(["b", shared], "t2"), goals=["b", shared], tactic="t2")]
        rep = R.projection_report(rows, limit=1200)
        self.assertEqual(rep["collision_groups"], [])
        self.assertEqual(rep["distinct_projections"], 2)

    def test_fixture_truncation_probe_helper(self):
        total, lost, cut, main_lost = F.truncation_probe(["g" * 700, "h" * 700, "i" * 700])
        self.assertEqual(total, 1200)
        self.assertEqual(lost, 1)
        self.assertFalse(cut)
        self.assertTrue(main_lost)


if __name__ == "__main__":
    unittest.main()
