"""Private immutable admissions. A snapshot is a pinned chain, never a mutable 'latest'."""

from collections import Counter, defaultdict
import fcntl
import os
from pathlib import Path
import tempfile

from .logic import require_current
from .admission import family_text, validate
from .wire import (
    USES,
    HASH,
    canonical,
    digest,
    identity,
    matches,
    parse,
    private,
    receive,
    require,
    verify_offer,
)


def publish(root, name, data):
    # Called with an exclusive store lock. Interrupted temporary files are inert.
    target = root / name
    if target.exists():
        require(not target.is_symlink() and target.read_bytes() == data, "immutable_conflict")
        return
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.rename(tmp.name, target)
    fd = os.open(root, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def chain(root, head):
    private(root)
    found = set()
    history = []
    while head is not None:
        require(matches(HASH, head) and head not in found, "head")
        path = root / (head + ".json")
        require(path.is_file() and not path.is_symlink(), "unavailable_parent")
        data = path.read_bytes()
        require(digest(data) == head, "snapshot_digest")
        link = parse(data)
        require(link["status"] in ("accepted", "partial") and link["records"], "unaccepted")
        if not link["fixture"]:
            require_current(link["rights"]["d2_parent"])
        history.append(link)
        found.add(head)
        head = link["parent"]
    return list(reversed(history))


def fingerprint(e):
    return identity([e["kind"], family_text(e["input_lean"]), e["target_lean"]])


def integrate(root, incoming, offer, policy, loader, parent=None):
    root = Path(root)
    private(root)
    verify_offer(offer)
    require(matches(HASH, loader), "loader_revision")
    batch = offer["batch_id"]
    with (root / ".lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        publish(root, "id-" + batch, offer["sha256"].encode())
        if not Path(incoming).exists():
            return dict(status="unavailable", head=parent)
        m, raw = receive(incoming, offer)
        previous = chain(root, parent)
        fixture = m["kind"] == "fixture"
        policy_id = identity(policy)
        seen = set()
        aliases = {}
        proofs = {}
        problems = {}
        for link in previous:
            require(link["fixture"] == fixture, "fixture_mixing")
            if not fixture:
                require_current(link["rights"]["d2_parent"])
            require(link["offer"]["batch_id"] != m["supersedes"], "rollback_before_replacement")
            if link["offer"]["batch_id"] == batch:
                require(
                    link["offer"] == offer and link["policy"] == policy_id and link["loader"] == loader,
                    "pin_drift",
                )
                return dict(status="already_recorded", head=parent)
            for r in link["records"]:
                seen.add(r["fingerprint"])
                aliases[r["alias"]] = r["family_id"]
                if r["problem_id"]:
                    problems[r["problem_id"]] = r["lineage"]
                if r["proof_id"]:
                    proofs[r["proof_id"]] = r["problem_id"]
        results = validate(m, raw, offer, policy)
        accepted = Counter()
        rejected = defaultdict(Counter)
        records = []
        blocked = set()
        for e, a, reason in results:
            alias = identity(family_text(e["input_lean"]))
            if reason == "excluded":
                blocked.add(alias)
            if e["kind"] in ("statement", "proof"):
                require(aliases.setdefault(alias, e["family_id"]) == e["family_id"], "family_alias")
            lineage = identity([e["family_id"], e["environment_id"], a["context_sha256"]])
            p, q = e["problem_id"], e["proof_id"]
            if p:
                require(problems.setdefault(p, lineage) == lineage, "problem_drift")
            if q:
                require(proofs.setdefault(q, p) == p, "proof_drift")
        for e, a, why in results:
            use = USES[e["kind"]]
            alias = identity(family_text(e["input_lean"]))
            fp = fingerprint(e)
            if alias in blocked:
                why = "excluded"
            if not why and fp in seen:
                why = "duplicate_render"
            if why:
                rejected[use][why] += 1
                continue
            seen.add(fp)
            accepted[use] += 1
            records.append(
                dict(
                    e,
                    alias=alias,
                    fingerprint=fp,
                    origin="synthetic" if fixture else a["teacher"],
                    lineage=problems.get(e["problem_id"]),
                    evidence=identity([e, a]),
                )
            )
        status = "quarantined" if not records else "partial" if rejected else "accepted"
        rights = dict(
            schema="lvr-rights/1",
            batch=offer["sha256"],
            policy=policy_id,
            status="EXCLUDED_FIXTURE" if fixture else "GREEN",
            source_revisions=m["source_revisions"],
            evidence_sha256=digest(raw["evidence.json"]),
            audit_sha256=digest(raw["audit.parquet"]),
            uses=[] if fixture else ["proof_supervision"],
            upstream_rights=offer.get("rights_sha256"),
            local_review=policy_id,
            d2_parent=policy.get("local_parent"),
            release_approved=False,
        )
        snapshot = dict(
            rights=rights,
            format="lvr-e/1",
            offer=offer,
            loader=loader,
            policy=policy_id,
            fixture=fixture,
            parent=parent,
            records=records,
            accepted=accepted,
            rejected=rejected,
            status=status,
            supersedes=m["supersedes"],
        )
        encoded = canonical(snapshot)
        key = digest(encoded)
        # Preserve exact inputs and independent review bytes for a clean rebuild.
        for payload in [*raw.values(), canonical(policy), canonical(offer)]:
            publish(root, digest(payload) + ".blob", payload)
        publish(root, key + ".json", encoded)
        return dict(
            status=status,
            receipt=key,
            head=key if records else parent,
            accepted=accepted,
            rejected=rejected,
            fixture=fixture,
            eligible_for_review=0 if fixture else len(records),
        )
