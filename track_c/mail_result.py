"""Optional host-mail notification. Only numeric aggregate results leave Euler."""
from email.message import EmailMessage
import json
import os
from pathlib import Path
import subprocess
import sys


def render(path):
    result = json.loads(path.read_text())
    t = result["grid"]["100000-128"]["12-16"]
    body = ["The three-seed braid study finished. The predeclared size-12, distance-16 "
            "comparison uses 500 pairs, 100,000 training pairs and width 128.", ""]
    labels = {"high": "Higher confidence", "union": "Two independent directions",
              "beam": "Width-two forward beam", "alternate": "Alternating sides",
              "random": "Random side", "low": "Lower confidence", "left": "Forward",
              "right": "Reverse", "hamming": "Hamming heuristic"}
    for arm, name in labels.items():
        body.append(f"{name} solved {t[arm]['pct']:.2f}% optimally.")
    for baseline in ("union", "beam"):
        d = result["primary"][baseline]
        lo, hi = d["ci95"]
        body.append(f"Compared with {labels[baseline].lower()}, the difference was "
                    f"{d['pp']:+.2f} points (paired interval {lo:+.2f} to {hi:+.2f}). "
                    f"The model scored {d['row_ratio']:.2f} times as many candidates.")
    body.extend(["", "The study met its promotion criteria." if result["passed"] else
                 "The study did not meet all promotion criteria.",
                 "This is a synthetic optimal-rewriting result. Transfer to Lean remains untested.",
                 f"Euler job {path.parent.name}. Aggregate data saved in {path}.", "", "Codex"])
    return "\n".join(body)


if __name__ == "__main__":
    msg = EmailMessage()
    msg["To"] = os.environ["TRACK_C_RECIPIENT"]
    msg["Subject"] = "[LVR-Euler-Codex] Two-ended rewriting results"
    msg.set_content(render(Path(sys.argv[1])))
    subprocess.run(["/usr/sbin/sendmail", "-i", "-t"], input=msg.as_bytes(), check=True, timeout=60)
