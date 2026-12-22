"""Join only the exact screening19 proof checks, with separate source and proof exports."""

from . import next_wave as Batch, wave_export as base
from .next_wave import LIB

GRANTS = "91d0bcc7440b4c3ac6014abfc9ccd6c5a4707e272908b9319ee4d4123aa5e3a6"
CHECKS = [
    [
        "6d5f641a1267f0a3095489b53ff3b403fa73b472c1e210ba61956b55967e7d35",
        "55fcad96cbe08095cbb027c2bc0fd4172ecab71260a68b1f83ba54070590b335",
    ],
    [
        "4e576203a30df006be7794fb9902fbe7a1faa6a887614aee971a072f9717f8c1",
        "15b72ad0e2c438862535b25805c9579aee41b9615cf4bc6af732ec9ed9d31a0b",
    ],
]


def verified(private):
    return base.verified(
        private, checks=CHECKS, library=LIB, grants=GRANTS, expected=860, counts={"ok": 264}
    )


def export(private, vocab, suffix, guard, formal):
    guard()
    return base.materialize(
        private, vocab, suffix, guard, formal, Batch, verified(private), GRANTS, CHECKS
    )
