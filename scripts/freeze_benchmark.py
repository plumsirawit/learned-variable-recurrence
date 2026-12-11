#!/usr/bin/env python3
"""Freeze LVR-Synth v1: generate all splits, write benchmarks/manifest.json (refuses overwrite).
Re-running when frozen only verifies/regenerates arrays: `--verify`."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr import bench  # noqa: E402

if __name__ == "__main__":
    if "--verify" in sys.argv:
        import os
        os.environ["LVR_OPEN_TEST"] = "0"
        for s in ("train", "dev_iid", "dev_ood"):
            bench.load(s)
        print("train/dev arrays verified against manifest (test splits not opened)")
    else:
        man = bench.freeze()
        print(json.dumps({k: v["sha256"][:12] for k, v in man["splits"].items()}, indent=1))
