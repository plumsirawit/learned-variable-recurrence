"""No network, repository fetch, producer execution or automatic admission."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from .store import integrate
from .synthetic import replay
from .wire import parse, Reject, require


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser()
    for name in ("store", "batch", "offer"):
        p.add_argument(name, type=Path)
    p.add_argument("--parent")
    p.add_argument("--lean", type=Path, required=True)
    p.add_argument("--review", type=Path)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]

    def git(*argv):
        return subprocess.check_output(["git", "-C", str(root), *argv], text=True).strip()

    try:
        require(
            git("branch", "--show-current") == "track-e-formal-data"
            and not git("status", "--porcelain", "--", "track_e"),
            "loader_checkout",
        )
        require(
            args.store.resolve().is_relative_to(root) == False
            and all(
                not p.resolve().is_relative_to(args.batch.resolve())
                for p in (args.offer, args.store, args.review)
                if p is not None
            ),
            "separation",
        )
        offer = parse(args.offer.read_bytes())
        if offer["kind"] == "fixture":
            policy = {"replay": replay(args.lean)}
        else:
            require(args.review is not None, "review_required")
            policy = parse(args.review.read_bytes())
        result = integrate(
            args.store,
            args.batch,
            offer,
            policy,
            git("rev-parse", "HEAD"),
            args.parent,
        )
        print(json.dumps(result, sort_keys=True))
    except Exception as e:
        reason = str(e) if isinstance(e, Reject) else "infrastructure_or_encoding"
        print(json.dumps(dict(status="quarantined", reason=reason)), file=sys.stderr)
        return 1
    return 0 if result["status"] in ("accepted", "partial", "already_recorded") else 1


if __name__ == "__main__":
    sys.exit(main())
