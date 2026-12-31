"""Detached Foundation grant. Receipt checks alone give no training credit."""

import json

from . import definition_grant as grant, foundation_definitions as f
from . import transport as t, release_wave as w
from .digest_offer import check, encode, pin

PACKET = "74461511520adb13f0e900ab6c9aaf606229654ec38b6598117eb85527800104"
RETURN = "f402e83b9a1734d1791545016add1e84f4d5a153702161a033a27208a5ee4fab"
MANIFEST = "171f6bffc6129f4fb11d5695220c667971219d23479fa9b061578c1d6e020c44"
GRANT = "280ecb24923368f2cfb9e1f5ee7f61e762d343de8dfcdf6c7043e2a7c6ac5586"


def inputs(private, guard):
    bound = f.bind(private, guard)
    check(len(bound) == 232)
    folder, _ = w.packet(private, PACKET, guard)
    batch = f.BATCH.replace("e-screen-", "e-source-")
    data = t.read(folder / batch, "grant.json")
    orig, _ = w.packet(private, f.PACKET, guard)
    base = orig / f.BATCH
    main, supplement = f.offer()
    evidence = t.read(base, "evidence.json.xz")
    surface = t.read(orig / f.EXTRA, "surface.json")
    report = grant.detached(
        guard, bound, t.read(folder / batch, "manifest.json"), data, base,
        t.read(base, "rights.json"), evidence, surface,
        packet=PACKET, manifest=MANIFEST, grant=GRANT, returned=RETURN,
        batch=batch, source=f.BATCH, main=main, supplement=supplement,
        license_id="Apache-2.0", count=117,
    )
    from . import definitions83 as old
    prior, _ = w.packet(private, old.PACKET, guard)
    previous = t.read(prior / batch, "manifest.json")
    check(pin(previous) == old.MANIFEST and t.read(prior / batch, "grant.json") == data)
    before = json.loads(previous)
    check(before["file"]["rows"] == before["counts"]["source"] == 48)
    before["file"]["rows"] = before["counts"]["source"] = 117
    check(before == json.loads(t.read(folder / batch, "manifest.json")))
    return report
