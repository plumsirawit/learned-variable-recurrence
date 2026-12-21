"""Receipt-only quarantine for pre-amendment assets. No old model construction or training."""

from pathlib import Path
import json
import sys

from .frontier import ROOT, W, check
from .corpus import sha
from .f2_scan import REPORT as F2_REPORT
from .release_audit import write


def inventory(path):
    check()
    index = {}
    # Bind pre-F2 batches to the original inventories. Never read payload records.
    for folder in ("evidence", "ready"):
        for p in sorted((F2_REPORT.parent / folder).glob("*.json*")):
            index[str(p.relative_to(F2_REPORT.parent))] = dict(
                receipt=sha(p), status="QUARANTINE", uses=[]
            )
    refs = {}
    for p in [ROOT / "sft.log", ROOT / "sft2.log", F2_REPORT.parent / "ready/restart.jsonl"]:
        for line in p.read_bytes().splitlines():
            if not line.startswith(b"{"):
                continue
            v = json.loads(line)
            if "sha" in v and "parent" in v:
                refs[v["sha"]] = v["parent"]
    images = []
    for folder in [*sorted(ROOT.glob("ticket-*")), ROOT / "sft", ROOT / "sft2"]:
        for image in sorted(folder.glob("*.pt")):
            check()
            h = image.with_suffix(".sha256").read_text().strip()
            if sha(image) != h:
                raise ValueError("old receipt drift")
            if h in refs:
                parent = refs[h]
            elif image.stem in ("resume", "restarted"):
                name = "split" if image.stem == "resume" else "boundary"
                parent = (folder / (name + ".sha256")).read_text().strip()
            elif image.stem.startswith(("single-", "independent-", "ddp-")) or image.stem in (
                "reference",
                "split",
                "boundary",
                "control",
            ):
                parent = None
            else:
                raise ValueError("unknown old stage")
            images.append(
                dict(
                    file=str(image.relative_to(ROOT)),
                    sha256=h,
                    parent_checkpoint=parent,
                    status="QUARANTINE",
                    uses=[],
                    inputs="legacy",
                    release_approved=False,
                )
            )
    hashes = {v["sha256"] for v in images}
    if any(i["parent_checkpoint"] and i["parent_checkpoint"] not in hashes for i in images):
        raise ValueError("missing legacy parent")
    # Names and file metadata only. Keep D0/D1 restores and active compiler dependencies closed.
    roots = [
        ROOT / k
        for k in (
            "formal",
            "library",
            "papers",
            "prose",
            "tok",
            "tok2",
            "screen",
            "screen2",
            "candidate-only.bin",
            "candidate-only.idx",
            "candidates.jsonl",
        )
    ]
    roots.extend(
        p
        for p in W.iterdir()
        if p.name not in ("runtime", "compiler", "cache", "bundles")
        and p.suffix not in (".log", ".time")
    )
    batches = [
        dict(
            path=str(p.relative_to(ROOT)),
            scope="recursive",
            status="QUARANTINE",
            uses=[],
            release_approved=False,
        )
        for p in sorted(roots)
    ]
    data = dict(
        version=1,
        legacy=dict(
            reason="retired before GREEN checks, possible informal or unreviewed ancestry",
            rights_status="QUARANTINE",
            uses=[],
            batches=batches,
            receipt_inventory=index,
        ),
        checkpoints=images,
    )
    return dict(
        registry=write(path, data),
        checkpoints=len(images),
        batches=len(batches),
        receipts=len(index),
        status="QUARANTINE",
        uses=[],
    )


if __name__ == "__main__":
    print(json.dumps(inventory(Path(sys.argv[1])), indent=2))
