"""Progress email to the owner (short text only; never data or weights)."""
import subprocess

TO = "work@sirawit.space"


def send(subject: str, body: str) -> bool:
    try:
        subprocess.run(["mail", "-s", f"[LVR] {subject}", TO], input=body, text=True,
                       timeout=60, check=True)
        return True
    except Exception:  # noqa: BLE001
        return False
