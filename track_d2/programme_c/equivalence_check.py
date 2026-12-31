"""Check only the public synthetic handoff cases against the existing local Lean adapter."""

from hashlib import sha256
from pathlib import Path
from . import equivalence as eq, chain_batch as batch
from .span_census import check, immutable, reserve, require


def run():
    check(115)
    requests = eq.inputs()
    replies = []
    for mode, request in requests:
        check(29)
        if mode == "batch":
            result = batch.invoke(batch.command(), request)
        elif mode == "container":
            result = [batch.chain.invoke(batch.pilot.command(mode), request)]
        else:
            src, (path, (goal, (lo, hi))) = request
            result = [
                batch.pilot.single.invoke(
                    batch.pilot.command(mode), src, path, goal, lo, hi
                )
            ]
        replies.append(result)
    check()
    if replies != eq.EXPECTED:
        raise ValueError(f"synthetic outcomes {replies!r}")
    return dict(
        reference=eq.REFERENCE,
        implementation=sha256(Path(eq.__file__).read_bytes()).hexdigest(),
        requests=sha256(eq.canonical(requests)).hexdigest(),
        outcomes=sha256(eq.canonical(eq.evidence(replies))).hexdigest(),
        lean=batch.s.f.sha(batch.s.a.LEAN),
        batch_matches=2,
        batch_holds=3,
        branch_holds=4,
        training=False,
        release=False,
        grants=0,
    )


if __name__ == "__main__":
    path = batch.OUT / "equivalence_check1.json"
    require(not path.exists())
    with reserve("pc_equivalence", 120, 1):
        immutable(path, eq.canonical(run()) + b"\n")
