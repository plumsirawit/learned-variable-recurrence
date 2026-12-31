"""Supply only the intersection of the two verified Apache economics builds."""

from . import economics_verify as Batch, wave_export as base
from .economics_verify import LIB

GRANTS = "9ae7c5228e827e22e04f0de52dfbc5f7fb15628cd2ea35c570da842ca89b64c3"
CHECKS = [
    [
        "533cd1515d8f6484ea72fabf4355d5dc84ce97a3ad59c559e00e81e80b56276c",
        "019f7c51348551cb30a2789b39a101645462b8d2ef70fd020ff13980270c62f6",
    ],
    [
        "b21f1976944e47fab61121a2fe243d6a5d098542dddba5865c877ccc2732b421",
        "fd144dfbe45168e1b88740d55c30e5581535f24a9ff2e241f0c92d158827c1c4",
    ],
]


def verified(private):
    return base.verified(
        private, checks=CHECKS, library=LIB, grants=GRANTS, expected=280, counts={"ok": 29}
    )


def export(private, vocab, suffix, guard, formal):
    guard()
    return base.materialize(
        private, vocab, suffix, guard, formal, Batch, verified(private), GRANTS, CHECKS,
        license_id="Apache-2.0",
    )
