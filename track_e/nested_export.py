"""Pair two nested-proof replays, retaining the original recovery cohort's grant."""

from . import nested_wave as nested, wave_export as base
from .digest_offer import check

GRANTS = "472ae0bc66c43062215f8aed6c529c47cff1494c003925d78be535ad00a47e6e"
LIB = "36d5b63a046caebf62c17056f0b09b32c8949f5c7001274648f2234d20f2508a"
CHECKS = [
    [
        "9fdacd0d7ad91de7b8cc0c3bf797ae5397302a69a3de7d0fc726c53fb832121d",
        "fd75749515c71ab39f276c1117e691f15440514ddf29865cb18204bd4c6ef502",
    ],
    [
        "71131719fdcfa09bd8a487427eaf08058b91f43d2de0f0cdd1c45107fde33983",
        "0843239867fe2ecf05b2e940c1ae5b3ffec1bf90c4b996fda7e7b36240b5bf37",
    ],
]
COUNTS = {"ok": 298}
VERIFIED = 1812


class Batch:
    COHORTS = dict(nested.COHORTS, bhptrecovery=nested.prev.COHORTS["bhptscalebhpt"])

    @staticmethod
    def linked(private, guard, label, settings):
        if label != "bhptrecovery":
            return nested.linked(private, guard, label, settings)
        rows, pair = nested.prev.linked(private, guard, "bhptscalebhpt", settings)
        prior = base.verified(private)
        eligible = [row for row in rows if row[0]["example_id"] not in prior]
        check(len(eligible) == 29 and len(rows) == 61)
        return eligible, pair


def verified(private):
    ids = base.verified(
        private, checks=CHECKS, library=LIB, grants=GRANTS, expected=VERIFIED, counts=COUNTS
    )
    check(ids.isdisjoint(base.verified(private)))
    return ids


def export(private, vocab, suffix, guard, formal):
    guard()
    return base.materialize(
        private, vocab, suffix, guard, formal, Batch, verified(private), GRANTS, CHECKS
    )
