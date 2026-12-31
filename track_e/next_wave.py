"""Screening19 detached proof and source grants. The economics selection stays separate."""

from pathlib import Path
from . import nested_wave as prev, nested_export, replay_cache as cache
from . import release_wave, released_replay as rr, transport as t
from .digest_offer import pin, encode, check

GRANT_PACKET = "41e3ac4834bbcbeaaeee6622f834df8a3510e2ad84505a542214dcfac65507ed"
PRODUCER = "ed9a78ed1de93c8e2d9a7d4e4546ac7e3b5c2e98"
LIB = "1fcd84be7fcc943b4db056a37a2d4637ef68b5d3ed9c0904f3cfe60e034275b5"
PREBUILD = {
    "a": "4da96d76d483a59bb11f436c8e165c1c3c89c362be9b1f4015fb852d0b1e6e45",
    "b": "c96727cd31b7f453abbb402696939ebbb32e3b351404efa9e56fa5dfe7e09ece",
}
COHORTS = {
    "nested2" + label: (19, slot, "nested2" + group, *prev.COHORTS["nested" + label][3:])
    for slot, label, group in [
        (70, "taut", "taut"),
        (71, "jamesbhpt", "james"),
        (72, "jameserdosposa", "james"),
        (73, "jamespivotgray", "james"),
    ]
}


def linked(private, guard, label, settings):
    return release_wave.linked(
        private,
        guard,
        label,
        settings,
        packet_spec=(cache.PACKET, GRANT_PACKET, PRODUCER),
        register=cache.REGISTER,
        groups=COHORTS,
    )


def prepare(private, guard):
    prev.inventory(private, guard)
    pairs, entries = {}, []
    for label, settings in COHORTS.items():
        guard()
        rows, pairs[label] = linked(private, guard, label, settings)
        entries.extend(row[:4] for row in rows)
    ids = {q["example_id"] for q, *_ in entries}
    check(len(ids) == len(entries) == 865)
    check(ids.isdisjoint(nested_export.verified(private)))
    check(ids.isdisjoint(prev.wave_export.verified(private)))
    digest = t.put(private, "grants19-" + pin(encode(pairs)) + ".json", encode(pairs))
    modules, tasks = rr.closure(private, guard, inputs=entries)
    check(cache.plan(modules) == cache.PLAN)
    check(len(tasks) == 264 and sum(map(len, tasks.values())) == 860)
    print(digest, len(modules), len(tasks), flush=True)
    return digest, modules, tasks


def run(private, guard, lane):
    digest, modules, tasks = prepare(private, guard)
    root = cache.seed(private, guard, lane, modules)
    check(pin(t.read(root, "prebuild.json")) == PREBUILD[lane])
    checker = pin(
        encode(
            [pin(Path(f).read_bytes()) for f in (rr.__file__, cache.__file__, __file__)]
            + [lane]
        )
    )
    name, receipt = rr.check_modules(
        private, guard, modules, tasks, root, digest, checker, configured=True
    )
    check(receipt["library"] == LIB)
    return name, receipt
