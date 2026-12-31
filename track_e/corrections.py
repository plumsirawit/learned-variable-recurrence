"""Reconcile producer-supplied corrected metadata against immutable quarantine evidence."""

import os
from . import digest_offer as digest, transport as t
from .digest_offer import check


def compare(original, replacement, batch, commitment, published):
    """The producer must supply the replacement. Never repair a header locally."""
    check(t.sha(original) == commitment["manifest"])
    check(digest.digest(published) and t.sha(replacement) == published)
    old = digest.parse(original.removesuffix(b"\n"))
    new = digest.parse(replacement.removesuffix(b"\n"))
    check(old["batch_id"] == new["batch_id"] == batch)
    check(old.get("training_autparation") is False and "training_authorization" not in old)
    check(new.get("training_authorization") is False and "training_autparation" not in new)
    check(old["uses"] == new["uses"] == [])
    # Compare canonical bytes, since JSON false and zero compare equal in Python.
    check(
        digest.encode({k: v for k, v in old.items() if k != "training_autparation"})
        == digest.encode({k: v for k, v in new.items() if k != "training_authorization"})
    )
    (part,) = new["files"]
    check(part["sha256"] == commitment["file"])
    check(part["bytes"] + len(original) == commitment["bytes"])
    if new["schema"] == "zahedi-screen/2":
        check(new["screening_only"] is True and part["path"] == "screen.jsonl.gz")
    else:
        check(new["schema"] == "track-e/evidence-1" and part["path"] == "crosswalk18.json.xz")
    return part


def recover(originals, staged, destination, prior, pins, guard):
    """New private layout for normal schema checks. No scoring, admission or model input."""
    guard()
    for folder in (originals, staged, destination):
        t.private(folder)
    check(not prior["admitted"] and not prior["screened"] and not prior["uses"])
    check(prior["training_authorization"] is False and prior["release"] is False)
    check(prior["files"].keys() == pins.keys() and len(pins) == 7)
    plan = []
    for batch, old in prior["files"].items():
        guard()
        t.component(batch)
        source = t.private(originals / batch)
        new_dir = t.private(staged / batch)
        old_raw = t.read(source, "manifest.json", 1 << 20)
        new_raw = t.read(new_dir, "manifest.json", 1 << 20)
        part = compare(old_raw, new_raw, batch, old, pins[batch])
        data = t.read(source, part["path"])
        check(len(data) == part["bytes"] and t.sha(data) == old["file"])
        plan.append((batch, source, new_dir, part))
    for batch, source, new_dir, part in plan:
        guard()
        target = t.directory(destination, batch)
        for parent, key, expected in [
            (source, part["path"], part["sha256"]),
            (new_dir, "manifest.json", pins[batch]),
        ]:
            if not (target / key).exists():
                os.link(parent / key, target / key, follow_symlinks=False)
            check(t.sha(t.read(target, key)) == expected)
        check({p.name for p in target.iterdir()} == {part["path"], "manifest.json"})
    guard()
    return dict(
        replacements=pins,
        previous=t.sha(digest.encode(prior)),
        uses=[],
        admitted=0,
        screened=0,
        training_authorization=False,
        release=False,
    )
