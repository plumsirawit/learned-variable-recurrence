"""Recover exactly the clean dependency closure without re-triggering failed builds."""
from pathlib import Path
from . import release_wave as wave, released_replay as rr, wave_export, transport
from .digest_offer import check, pin, encode

ROOT_HOLD = "ff07dda930fd8fdeea99cb8994ad28ee55298fd396a830dd6c329d54ff08302e"
INVENTORY = "4d7aedcd1477e8bbf5850d2260a4caec52c5617388ce553f58b126a95d50056c"


def independent(modules, excluded):
    ready = {k for k in modules if pin(encode(k)) != excluded}
    check(len(ready) == len(modules) - 1)
    while True:
        smaller = {k for k in ready if set(modules[k][2]) <= ready}
        if smaller == ready:
            return ready
        ready = smaller


def recover(private, guard, lane):
    """Run inside the same outer reservation and timeout as the first pass."""
    check(lane in ("a", "b"))
    digest, modules, tasks = wave.prepare(private, guard)
    ready = independent(modules, ROOT_HOLD)
    check(len(ready) == 417 and pin(encode(sorted(ready))) == INVENTORY)
    check(sum(len(v) for k, v in tasks.items() if k in ready) == 1498)
    checker = pin(encode([pin(Path(rr.__file__).read_bytes()),
                          pin(Path(wave.__file__).read_bytes()), lane]))
    expected = dict(wave_export.CHECKS)[checker]
    build_id = pin(encode(["2af6ceac722f3842bd0a7df8c3cb9619610043d027a7aa4a89c28a8513984fbb",
                           "e883027763b5f59e7d316fc010dd0bf65e514c57d8df827524a7b2446e309e22", lane]))
    root = transport.directory(private, "wave-" + pin(encode([build_id, digest])))
    # Compile missing dependencies only. The original checker validates the complete
    # output inventory and every stored module hash before checking any proofs.
    if not all((root / (pin(encode(k)) + ".json")).exists() for k in ready):
        engines = rr.preflight(private, guard)
        rr.build(private, guard, engines, {k: modules[k] for k in ready}, root)
    result, receipt = wave.run(private, guard, lane)
    check(result == expected and receipt["library"] == wave_export.LIB)
    return result
