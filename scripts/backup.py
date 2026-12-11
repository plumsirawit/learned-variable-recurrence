#!/usr/bin/env python3
"""Pack non-regenerable results into $LVR_STORE/backups/<name>.tar.gz and print the sha256
plus laptop sync commands.  Excludes the venv, benchmark arrays (regenerable) and
optimizer-bearing checkpoints; final/best/milestone checkpoints are stored weights-only (+state).
    python scripts/backup.py --name work1-p0
Restore: tar -xzf <archive> -C /tmp/lvr-spongn   (weights-only ckpts suffice for eval/warm start)"""
import argparse
import hashlib
import io
import json
import sys
import tarfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import torch  # noqa: E402

from lvr.resources import ROOT  # noqa: E402

SMALL = ("status.json", "metrics.jsonl", "eval_dev.json", "per_example_dev.npz", "config.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    a = ap.parse_args()
    out = ROOT / "backups" / f"{a.name}.tar.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out, "w:gz") as tar:
        for rdir in sorted((ROOT / "runs").glob("*")):
            if rdir.name.startswith("smoke-"):
                continue
            for f in SMALL:
                if (rdir / f).exists():
                    tar.add(rdir / f, arcname=f"runs/{rdir.name}/{f}")
            for ck in sorted((rdir / "checkpoints").glob("*.pt")):
                if ck.name == "latest.pt" and (rdir / "checkpoints" / "final.pt").exists():
                    continue
                d = torch.load(ck, map_location="cpu", weights_only=False)
                slim = {"model": d["model"], "state": d["state"], "cfg": d["cfg"], "cursor": d["cursor"],
                        "weights_only_backup": True}
                if ck.name.startswith("milestone"):   # warm-start parents need optimizer moments
                    slim["opt"] = d["opt"]
                buf = io.BytesIO(); torch.save(slim, buf); buf.seek(0)
                ti = tarfile.TarInfo(f"runs/{rdir.name}/checkpoints/{ck.name}")
                ti.size, ti.mtime = len(buf.getvalue()), int(time.time())
                tar.addfile(ti, buf)
        for f in ("orchestrator.log", "guard.log"):
            if (ROOT / f).exists():
                tar.add(ROOT / f, arcname=f)
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    (out.with_suffix(".sha256")).write_text(f"{sha}  {out.name}\n")
    info = {"archive": str(out), "bytes": out.stat().st_size, "sha256": sha,
            "scp": f"scp ribeiro:{out} ~/Documents/lvr-run/{out.name}",
            "verify": f"echo '{sha}  {out.name}' | (cd ~/Documents/lvr-run && sha256sum -c -)"}
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
