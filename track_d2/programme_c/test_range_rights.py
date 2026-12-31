"""Synthetic fixtures for the direct source check. No corpus access."""

import unittest
from .range_rights import restricted, policy

HEADER = """/-
Copyright (c) 2026 Example. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Example
-/"""


class RightsTest(unittest.TestCase):
    def test_explicit_grant(self):
        assert policy.assessment(HEADER)[0] == "GREEN"
        assert not restricted("  " + HEADER, HEADER)

    def test_other_terms_survive(self):
        for clause in ["All rights reserved.", "no AI", "non-commercial", "CC BY-ND"]:
            assert restricted(HEADER + "\n" + clause, HEADER)
        unusual = HEADER.replace("Example.", "Example. No AI.")
        assert restricted(unusual, unusual)
        altered = HEADER.replace("Apache 2.0", "custom terms")
        assert restricted(altered, altered)
        assert restricted("outside\n" + HEADER, HEADER)
