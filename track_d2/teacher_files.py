"""Pinned public model files, no executable downloads. Private evaluation only."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import subprocess
import sys
from .custody_run import ROOT, active, private
from .corpus import sha
from .shards import require

WORK = ROOT / "teacher21"
MODEL = WORK / "model"
REPO = "Goedel-LM/Goedel-Prover-V2-8B"
REV = "dfd02e6271a58375dfbf3ece0175277cf6b6a89a"
META = "7e8b4af190422c27887013428c2cf96cb4bf25ba7245ae2cfa0c154115640d73"


def verify(path, r):
    require(private(path).stat().st_size == r["size"])
    if "lfs" in r:
        require(sha(path) == r["lfs"]["sha256"])
    else:
        require(
            hashlib.sha1(b"blob %d\0" % r["size"] + path.read_bytes()).hexdigest() == r["blobId"]
        )


def files():
    active()
    private(WORK)
    require(not (WORK / "STOP").exists() and sha(WORK / "model.json") == META)
    x = json.loads((WORK / "model.json").read_bytes())
    require(
        x["sha"] == REV
        and x["id"] == REPO
        and not x["gated"]
        and x["cardData"]["license"] == "apache-2.0"
    )
    wanted = [
        r
        for r in x["siblings"]
        if r["rfilename"].endswith((".json", ".safetensors", ".txt", ".md"))
    ]
    require(len(wanted) == 14 and all("/" not in r["rfilename"] for r in wanted))
    return wanted


def get(r):
    active()
    path = MODEL / r["rfilename"]
    if not path.exists():
        part = path.with_suffix(path.suffix + ".partial")
        if not part.exists() or part.stat().st_size < r["size"]:
            subprocess.run(
                [
                    "curl",
                    "-q",
                    "--proto",
                    "=https",
                    "--max-time",
                    "1000",
                    "-fsL",
                    "--retry",
                    "2",
                    "-C",
                    "-",
                    "-o",
                    str(part),
                    f"https://huggingface.co/{REPO}/resolve/{REV}/{path.name}",
                ],
                check=True,
            )
        verify(part, r)
        part.rename(path)
    verify(path, r)
    return path.name


def confirm():
    records = files()
    require({r["rfilename"] for r in records} == {p.name for p in private(MODEL).iterdir()})
    for r in records:
        verify(MODEL / r["rfilename"], r)
    return sum(r["size"] for r in records)


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["get"]:
        MODEL.mkdir(mode=0o700, exist_ok=True)
        with ThreadPoolExecutor(4) as pool:
            print(list(pool.map(get, files())))
    print(confirm())
