"""Read-only reservation monitoring. No GPU contexts or process control."""

import datetime as dt
from email.message import EmailMessage
import os
from pathlib import Path
import pwd
import subprocess
import sys
import time
from .guard import check, ROOT, CUTOFF


def observed():
    check()
    if any(
        p.exists() for p in (ROOT / "REVOKED", Path("REVOKED"), ROOT / "gpu-watch.stop")
    ):
        raise RuntimeError("monitor stopped")

    def query(fields):
        return subprocess.check_output(
            [
                "/usr/bin/nvidia-smi",
                "--query-" + fields,
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=5,
        ).splitlines()

    cards = {}
    for line in query("gpu=uuid,index"):
        uuid, index = line.split(",")
        cards[uuid.strip()] = int(index)
    if set(cards.values()) != {0, 1, 2}:
        raise RuntimeError("card inventory changed")
    users = set()
    for line in query("compute-apps=gpu_uuid,pid"):
        uuid, pid = line.split(",")
        try:
            uid = os.stat("/proc/" + str(int(pid))).st_uid
        except FileNotFoundError:
            continue
        try:
            exempt = pwd.getpwuid(uid).pw_name == "dquell"
        except KeyError:
            exempt = False
        if uid != os.getuid() and not exempt:
            users.add((cards[uuid.strip()], uid))
    return users


def notify(new, recipient):
    check()
    indices = sorted({card for card, _ in new})
    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = "[LVR Codex zahedi] Unexpected GPU occupancy"
    message.set_content(
        f"At {dt.datetime.now(dt.timezone.utc).isoformat()}, a different account was using GPU indices {indices} on zahedi. No intervention was made. Occupied cards remain unavailable for our jobs."
    )
    subprocess.run(
        ["/usr/sbin/sendmail", "-oi", "-t"],
        input=message.as_bytes(),
        check=True,
        timeout=10,
    )


def run(recipient):
    previous = set()
    while time.time() < CUTOFF - 330:
        current = observed()
        new = current - previous
        if new:
            notify(new, recipient)
        if current != previous:
            print("unexpected", len(current), "new", len(new), flush=True)
        previous = current
        time.sleep(min(30, max(0, CUTOFF - 330 - time.time())))


if __name__ == "__main__":
    if sys.argv[1:] == ["--once"]:
        print("unexpected", len(observed()))
    elif sys.argv[1:] == ["--watch"]:
        run((ROOT / "gpu-alert-recipient").read_text().strip())
    else:
        raise SystemExit(2)
