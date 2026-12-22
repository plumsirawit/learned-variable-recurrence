"""Detached Foundation grant. Receipt checks alone give no training credit."""

import json

from . import definition_grant as grant, foundation_definitions as f
from . import transport as t, release_wave as w
from .digest_offer import check, encode, pin

PACKET = "83d63a7223971818e1f945f139c084e198863cf5da107acfe79a74737032b3d5"
RETURN = "f402e83b9a1734d1791545016add1e84f4d5a153702161a033a27208a5ee4fab"
MANIFEST = "69fc0375b5f21c2762e00905a25df9bca72c64e7f03281e8fbe53933c08719ad"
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
    return report
