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
        self.assertEqual(result["held_families"], 0)
        # dispositions now count families, not origins: 3 families, all continue
        self.assertEqual(result["dispositions"]["continue"], 3)
        self.assertEqual(len(result["families"]), 3)
        self.assertTrue(all(r["family_disposition"] == "continue"
                            for r in result["rows"]))
        self.assertEqual(result["after_pin_origins"], 0)
        self.assertEqual(result["extra_conservative_date_loss"], 0)
        self.assertEqual(result["pending_reasons"], {})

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
                self.assertGreater(result["held_families"], 0, name)

    def test_specific_dispositions(self):
        cases = F.held_cases()
        fam_a = F.ref("fam-a")
        bench = R.read_v2(cases["benchmark_family_match"],
                          manifest_pin(cases["benchmark_family_match"]))
        self.assertEqual(bench["families"][fam_a], "excluded")
        chrono = R.read_v2(cases["chrono_family_match"],
                           manifest_pin(cases["chrono_family_match"]))
        self.assertEqual(chrono["families"][fam_a], "pending")
        self.assertIn("chrono-match", chrono["pending_reasons"][fam_a])
        unresolved = R.read_v2(cases["unresolved_family_match"],
                               manifest_pin(cases["unresolved_family_match"]))
        self.assertEqual(unresolved["families"][fam_a], "pending")
        self.assertIn("unresolved-match", unresolved["pending_reasons"][fam_a])

    def test_family_conflicts_rejected(self):
        cases = F.held_cases()
        for name in ("family_conflict_declaration", "family_conflict_same_goal"):
            with self.subTest(case=name), self.assertRaises(ValueError):
                R.read_v2(cases[name], manifest_pin(cases[name]))

    def test_surrogate_tactic_rejected_explicitly(self):
        # The ASCII JSON frame and digest agree for this row; only the explicit
        # unpaired-surrogate check rejects it (Ribeiro f1a60be issue 3).
        cases = F.held_cases()
        with self.assertRaises(ValueError) as ctx:
            R.read_v2(cases["surrogate_in_tactic"],
                      manifest_pin(cases["surrogate_in_tactic"]))
        self.assertIn("surrogate", str(ctx.exception))


class DispositionCasesTest(unittest.TestCase):
    """Owner-flagged reconciliation cases (handoff 7a9b0ae) under Euler's rule."""

    def setUp(self):
        self.cases = F.disposition_cases()
        self.fam_a = F.ref("fam-a")

    def _read(self, name):
        files = self.cases[name]
        return R.read_v2(files, manifest_pin(files))

    def test_unresolved_date_with_dev_match_is_pending(self):
        result = self._read("unresolved_date_with_dev_match")
        self.assertEqual(result["families"][self.fam_a], "pending")
        reasons = result["pending_reasons"][self.fam_a]
        self.assertIn("unresolved-date", reasons)
        self.assertIn("mixed-matches", reasons)
        self.assertGreaterEqual(result["held_families"], 1)

    def test_later_unrelated_origin_continues(self):
        # after-pin date + none match: provenance only, never gates.
        result = self._read("after_pin_date")
        self.assertEqual(result["families"][self.fam_a], "continue")
        self.assertEqual(result["held_families"], 0)
        self.assertEqual(result["after_pin_origins"], 1)
        self.assertEqual(result["extra_conservative_date_loss"], 0)

    def test_dev_label_is_separate_from_a_hold(self):
        result = self._read("uniform_dev_family")
        self.assertEqual(result["families"][self.fam_a], "dev-label")
        self.assertEqual(result["held_families"], 0)
        for row in result["rows"]:
            if row["family"] == self.fam_a:
                self.assertEqual(row["family_disposition"], "dev-label")

    def test_mixed_matches_pending(self):
        result = self._read("mixed_matches")
        self.assertEqual(result["families"][self.fam_a], "pending")
        self.assertEqual(result["pending_reasons"][self.fam_a], ["mixed-matches"])

    def test_benchmark_dominates_unresolved_date(self):
        result = self._read("benchmark_dominates_unresolved_date")
        self.assertEqual(result["families"][self.fam_a], "excluded")
        self.assertNotIn(self.fam_a, result["pending_reasons"])


class ReconstructionParityTest(unittest.TestCase):
    """Independent reconstruction must match Ribeiro's published fixture digest
    (6,942 bytes, sha256 c7a35b6d…aefe9) before any parity claim."""

    def test_digest_matches_published_target(self):
        from . import goal_fixture_reconstruction as G
        raw, summary = G.parity_report()
        self.assertEqual(summary["valid"], 9)
        self.assertEqual(summary["rejected"], 12)
        self.assertEqual(summary["bytes"], 6942, "byte count mismatch")
        self.assertEqual(
            summary["sha256"],
            "c7a35b6d07a15b89620b8093796eecb4d6354398a4fcb9e41937f795693aefe9",
            "sha256 mismatch",
        )
        self.assertTrue(summary["parity"])
        self.assertEqual(len(raw), 6942)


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

    def test_control_id_convention_matches_science_handoff_8b(self):
        # Science handoff §8b (main 59ef6db): historical trainer PAD, SEP, EOS,
        # UNK = 0..3, plus GSEP; five controls, no BOS.
        self.assertEqual(F.CONTROLS, ("PAD", "SEP", "EOS", "UNK", "GSEP"))
        self.assertEqual([F.CONTROLS.index(c) for c in F.CONTROLS], [0, 1, 2, 3, 4])

    def test_goal_part_left_truncated_to_limit_with_gsep_counted(self):
        # §8b: the goal part is left-truncated to the last `limit` positions,
        # GSEP counted as one position; SEP/tactic/EOS are appended after.
        vocab = make_vocab("g" * 1400 + "t")
        goals = ["g" * 700, "g" * 700]
        full = R.encode_model_input(goals, "t", vocab, limit=10 ** 9)
        trunc = R.encode_model_input(goals, "t", vocab, limit=1200)
        full_goal_part = full[:-3]  # exclude SEP, the tactic id, EOS
        self.assertEqual(len(full_goal_part), 1401)  # 700 + GSEP + 700
        self.assertEqual(len(trunc[:-3]), 1200)
        self.assertEqual(trunc[:-3], full_goal_part[-1200:])
        self.assertEqual(trunc[-3], F.CONTROLS.index("SEP"))
        self.assertEqual(trunc[-1], F.CONTROLS.index("EOS"))

    def test_unknown_characters_map_to_unk(self):
        vocab = make_vocab("ab")  # 'z' is unknown
        ids = R.encode_model_input(["az"], "b", vocab)
        unk = F.CONTROLS.index("UNK")
        self.assertEqual(ids[0], vocab["a"])
        self.assertEqual(ids[1], unk)

    def test_single_goal_row_produces_no_gsep(self):
        vocab = make_vocab("⊢ Truetrifl")
        ids = R.encode_model_input(["⊢ True"], "rfl", vocab)
        self.assertNotIn(F.GSEP, ids)

    def test_prejoined_string_goal_argument_rejected(self):
        # §8b: the search harness passes the REPL's ordered goal list to the same
        # encoder, never a pre-joined string.
        vocab = make_vocab("ab")
        with self.assertRaises(ValueError):
            R.encode_model_input("ab", "a", vocab)

    def test_training_and_search_encoder_parity(self):
        # §8b parity test before freeze: one encoder function, so training and
        # search produce identical id sequences for the same ordered rows.
        vocab = make_vocab("⊢ True⊢ Falsetrivial")
        for goals, tactic in ((["⊢ True"], "trivial"),
                              (["⊢ True", "⊢ False"], "trivial")):
            training_ids = R.encode_model_input(goals, tactic, vocab)
            search_ids = R.encode_model_input(list(goals), tactic, vocab)
            self.assertEqual(training_ids, search_ids)


class KeyContractTest(unittest.TestCase):
    """Exact wire-key contract on invented inputs (Euler 47446d4 request on
    c62e2ec): the key is `pair_id` in BOTH pairs and evidence; `id` aliases and
    mixed keys are hard rejections; v1 stays untouched."""

    def test_pair_id_wire_passes(self):
        files = F.fixture()
        result = R.read_v2(files, manifest_pin(files))
        self.assertEqual(result["count"], 5)
        self.assertTrue(all("pair_id" in r and "id" not in r for r in result["rows"]))

    def test_id_alias_in_pair_rejected(self):
        cases = F.held_cases()
        with self.assertRaises(ValueError) as ctx:
            R.read_v2(cases["id_alias_in_pair"], manifest_pin(cases["id_alias_in_pair"]))
        self.assertIn("pair_id", str(ctx.exception))

    def test_id_alias_in_evidence_rejected(self):
        cases = F.held_cases()
        with self.assertRaises(ValueError) as ctx:
            R.read_v2(cases["id_alias_in_evidence"],
                      manifest_pin(cases["id_alias_in_evidence"]))
        self.assertIn("pair_id", str(ctx.exception))

    def test_mixed_keys_rejected(self):
        cases = F.held_cases()
        with self.assertRaises(ValueError) as ctx:
            R.read_v2(cases["mixed_keys_in_pair"],
                      manifest_pin(cases["mixed_keys_in_pair"]))
        self.assertIn("pair_id", str(ctx.exception))

    def test_live_eligibility_marker_rejected(self):
        cases = F.held_cases()
        with self.assertRaises(ValueError) as ctx:
            R.read_v2(cases["live_eligibility_marker"],
                      manifest_pin(cases["live_eligibility_marker"]))
        self.assertIn("eligibility", str(ctx.exception))


class IntactOrderedAlternativeTest(unittest.TestCase):
    """Owner handoff 15dff95 + Euler b5298c7: distinguish suffix projection,
    intact rows fitting the cap, and uncapped inputs; count linked groups
    separately (invented data only; Science projection unchanged)."""

    def test_alternative_demo_metrics(self):
        demo = F.intact_ordered_alternative_demo()
        self.assertEqual(demo["batch_size"], 7)
        # 1. suffix projection view (agreed v1 last-1200, lossy)
        proj = demo["suffix_projection"]
        self.assertEqual(proj["main_goal_lost"], 4)
        self.assertEqual(proj["main_goal_cut_in_part"], 1)
        self.assertEqual(proj["collision_groups"], 1)
        self.assertEqual(proj["goal_only_collision_groups"], 1)
        self.assertEqual(proj["merged_identities"], 1)
        self.assertEqual(proj["distinct_projections"], 5)
        self.assertEqual(proj["retained_intact"], 2)
        # 2. intact rows fitting the cap (goal positions incl GSEP <= 1200):
        #    two of seven on this invented example, per the owner handoff
        cap = demo["intact_within_cap"]
        self.assertEqual(cap["retained"], 2)
        self.assertEqual(cap["merges"], 0)
        self.assertEqual(cap["main_goal_lost"], 0)
        self.assertEqual(cap["over_cap_rows"], 5)
        # 3. uncapped inputs: all retained, zero merges/losses, position cost
        unc = demo["uncapped"]
        self.assertEqual(unc["retained"], 7)
        self.assertEqual(unc["merges"], 0)
        self.assertEqual(unc["main_goal_lost"], 0)
        self.assertEqual(unc["max_goal_context"], 2102)
        self.assertEqual(unc["over_limit_rows"], 5)
        # linked groups counted separately (whole group qualifies only if
        # every member passes the condition)
        lg = demo["linked_groups"]
        self.assertEqual(lg["total"], 6)
        self.assertEqual(lg["suffix_projection_whole_groups"], 2)
        self.assertEqual(lg["suffix_projection_pairs"], 2)
        self.assertEqual(lg["intact_within_cap_whole_groups"], 2)
        self.assertEqual(lg["intact_within_cap_pairs"], 2)
        self.assertEqual(lg["uncapped_whole_groups"], 6)
        self.assertEqual(lg["uncapped_pairs"], 7)


class DiagnosticShapeDemoTest(unittest.TestCase):
    """Check-in 21 request: suffix-collision / leading-goal-loss comparison on an
    invented diagnostic-shaped batch (synthetic; measures the machinery only)."""

    def test_demo_metrics(self):
        demo = F.diagnostic_shape_demo()
        rep = demo["report"]
        self.assertEqual(len(rep["rows"]), 7)
        # suffix-collision triple: one goal-and-tactic group, one goal-only group
        self.assertEqual(len(rep["collision_groups"]), 1)
        self.assertEqual(len(rep["goal_only_collision_groups"]), 1)
        self.assertEqual(rep["distinct_full_arrays"], 6)
        self.assertEqual(rep["distinct_projections"], 5)
        self.assertEqual(rep["distinct_projection_tactic_pairs"], 6)
        # long three-goal sequence: leading goal lost, main goal lost entirely
        long_row = rep["rows"][2]
        self.assertEqual(long_row["leading_goals_lost"], 1)
        self.assertTrue(long_row["main_goal_lost"])
        self.assertFalse(long_row["main_goal_cut_in_part"])
        # single over-long goal: main goal cut in part, nothing lost entirely
        cut_row = rep["rows"][6]
        self.assertEqual(cut_row["leading_goals_lost"], 0)
        self.assertTrue(cut_row["main_goal_cut_in_part"])
        self.assertFalse(cut_row["main_goal_lost"])
        # short rows unaffected
        for idx in (0, 1):
            self.assertEqual(rep["rows"][idx]["leading_goals_lost"], 0)
            self.assertFalse(rep["rows"][idx]["main_goal_lost"])
            self.assertFalse(rep["rows"][idx]["main_goal_cut_in_part"])
        # the suffix-collision triple is itself truncated: the whole prefix
        # (main) goal falls before the window — precisely the collision mechanism
        for idx in (3, 4, 5):
            self.assertEqual(rep["rows"][idx]["leading_goals_lost"], 1)
            self.assertTrue(rep["rows"][idx]["main_goal_lost"])
        # truncation_probe cross-checks agree with the reader's classification
        batch_ids = [r["pair_id"] for r in rep["rows"]]
        self.assertEqual(demo["probes"][batch_ids[2]], (1200, 1, False, True))
        self.assertEqual(demo["probes"][batch_ids[6]], (1200, 0, True, False))


class ProjectionTest(unittest.TestCase):
    def _rows(self, goal_lists, tactic="rfl"):
        return [dict(pair_id=F.pair_id(g, tactic), goals=g, tactic=tactic) for g in goal_lists]

    def test_no_truncation_below_limit(self):
        rows = self._rows([["⊢ True"], ["⊢ True", "⊢ True"]])
        rep = R.projection_report(rows, limit=1200)
        self.assertEqual(rep["collision_groups"], [])
        self.assertEqual(rep["goal_only_collision_groups"], [])
        self.assertTrue(all(not r["leading_goals_lost"] for r in rep["rows"]))

    def test_collision_group_detected(self):
        shared = "z" * 1200
        rows = self._rows([["prefix-a", shared], ["prefix-b-longer", shared]])
        rep = R.projection_report(rows, limit=1200)
        self.assertEqual(len(rep["collision_groups"]), 1)
        self.assertEqual(len(rep["goal_only_collision_groups"]), 1)
        self.assertEqual(rep["distinct_full_arrays"], 2)
        self.assertEqual(rep["distinct_projections"], 1)
        self.assertEqual(rep["distinct_projection_tactic_pairs"], 1)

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
        rows = [dict(pair_id=F.pair_id(["a", shared], "t1"), goals=["a", shared], tactic="t1"),
                dict(pair_id=F.pair_id(["b", shared], "t2"), goals=["b", shared], tactic="t2")]
        rep = R.projection_report(rows, limit=1200)
        # goal-and-tactic collisions: none (the tactic disambiguates)
        self.assertEqual(rep["collision_groups"], [])
        self.assertEqual(rep["distinct_projection_tactic_pairs"], 2)
        # goal-only collisions: one (same projection, tactic ignored) — reported
        # separately per the f1a60be static review.
        self.assertEqual(len(rep["goal_only_collision_groups"]), 1)
        self.assertEqual(rep["distinct_projections"], 1)

    def test_fixture_truncation_probe_helper(self):
        total, lost, cut, main_lost = F.truncation_probe(["g" * 700, "h" * 700, "i" * 700])
        self.assertEqual(total, 1200)
        self.assertEqual(lost, 1)
        self.assertFalse(cut)
        self.assertTrue(main_lost)


if __name__ == "__main__":
    unittest.main()
