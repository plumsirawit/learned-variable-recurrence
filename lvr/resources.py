"""Resource profiles, presence detection and the shared-machine guard.

Stdlib only, so the guard can run before (or without) the project venv.

Profiles (owner-decided, see reports/preregistration.md "Resource amendments"):
  low       until 2026-12-12 00:00 Europe/Zurich: shared caps, nice 19.
  shared    weekend, someone else present: spec section 2 conservative caps, nice 15.
  open      weekend, nobody else present for >= HYSTERESIS_S: 75% of the machine.
  reserved  2026-12-14 00:00 .. 2026-12-31 18:00: approved reservation, 75% default.
  ended     after 2026-12-31 18:00: no new work.
Any failure of detection falls back to `shared` (or `low` before the weekend).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pwd
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(os.environ.get("LVR_STORE", "/tmp/lvr-spongn"))
PROFILE_PATH = ROOT / "profile.json"
STATE_PATH = ROOT / "guard_state.json"
LOG_PATH = ROOT / "guard.log"
REPO = Path(__file__).resolve().parent.parent

TZ = dt.timezone(dt.timedelta(hours=1))  # CET (no DST change in December)
WEEKEND_START = dt.datetime(2026, 12, 12, 0, 0, tzinfo=TZ)
RESERVED_START = dt.datetime(2026, 12, 14, 0, 0, tzinfo=TZ)
END = dt.datetime(2026, 12, 31, 18, 0, tzinfo=TZ)
HYSTERESIS_S = 30 * 60          # must see nobody for 30 min before opening up
CPU_ACTIVE_PCT = 100.0          # another user using > 1 core => present
RSS_ACTIVE_GIB = 4.0            # or holding > 4 GiB RAM in running processes
GIB = 1024 ** 3


@dataclass
class Caps:
    profile: str
    nice: int
    threads: int
    vram_gib: float
    ram_gib: float
    gpu_allowed: bool
    reason: str
    updated: str


def now() -> dt.datetime:
    return dt.datetime.now(TZ)


def _run(cmd: list[str], timeout: float = 20) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=True).stdout


def ncpus() -> int:
    return len(os.sched_getaffinity(0))


def mem_total_gib() -> float:
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) * 1024 / GIB
    raise RuntimeError("no MemTotal")


def gpu_status() -> dict:
    """Total/used MiB, util and list of (pid, MiB) of compute apps."""
    q = _run(["nvidia-smi", "--query-gpu=memory.total,memory.used,utilization.gpu",
              "--format=csv,noheader,nounits"]).strip().splitlines()[0]
    total, used, util = (float(x) for x in q.split(","))
    apps = []
    for line in _run(["nvidia-smi", "--query-compute-apps=pid,used_memory",
                      "--format=csv,noheader,nounits"]).strip().splitlines():
        if line.strip():
            pid, mem = line.split(",")
            apps.append((int(pid), float(mem)))
    return {"total_mib": total, "used_mib": used, "util": util, "apps": apps}


def _pid_user(pid: int) -> str | None:
    try:
        return pwd.getpwuid(os.stat(f"/proc/{pid}").st_uid).pw_name
    except (FileNotFoundError, KeyError):
        return None


def presence(me: str | None = None) -> dict:
    """Detect other human users. Returns counts only (no identities are stored).

    'present' if any other non-system user has an active/online login session,
    a GPU compute process, or a running workload (> 1 core or > 4 GiB RSS).
    Lingering 'closing' sessions without real resource use do not count.
    Our own user's processes (incl. the parallel toroidal-ablation session) are
    never 'others' but are reported as own_cpu_pct for capacity accounting.
    """
    me = me or pwd.getpwuid(os.getuid()).pw_name
    human = {p.pw_name for p in pwd.getpwall() if p.pw_uid >= 1000 and p.pw_name != "nobody"}
    sessions, sids = 0, []
    for line in _run(["loginctl", "list-sessions", "--no-legend"]).splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        sid, user = parts[0], parts[2]
        if user == me or user not in human:
            continue
        state = _run(["loginctl", "show-session", sid, "-p", "State", "--value"]).strip()
        if state in ("active", "online"):
            sessions += 1
            sids.append(sid)
    gpu = gpu_status()
    other_apps = [(pid, mem) for pid, mem in gpu["apps"] if _pid_user(pid) not in (me, None)]
    other_gpu = len(other_apps)
    other_gpu_mib = sum(mem for _, mem in other_apps)
    other_cpu = own_cpu = other_rss = 0.0
    for line in _run(["ps", "-eo", "user:32=,pcpu=,rss=,stat="]).splitlines():
        u, pcpu, rss, stat = line.split()[:4]
        if u not in human:
            continue
        if u == me:
            own_cpu += float(pcpu)
        elif not stat.startswith(("S", "I", "Z", "T")) or float(pcpu) > 5:
            other_cpu += float(pcpu)
            other_rss += int(rss) * 1024 / GIB
    busy = other_cpu > CPU_ACTIVE_PCT or other_rss > RSS_ACTIVE_GIB
    return {
        "other_sessions": sessions,
        "other_session_ids": sids,     # opaque login-session ids (no identities), for new-login detection
        "other_gpu_procs": other_gpu,
        "other_gpu_mib": other_gpu_mib,
        "other_cpu_pct": round(other_cpu, 1),
        "other_busy": busy,
        "own_cpu_pct": round(own_cpu, 1),
        "present": bool(sessions or other_gpu or busy),
        "gpu": {k: gpu[k] for k in ("total_mib", "used_mib", "util")},
    }


def shared_caps(profile: str, nice: int, reason: str) -> Caps:
    threads = min(8, max(1, ncpus() // 4))
    ram = min(16.0, 0.25 * mem_total_gib())
    return Caps(profile, nice, threads, 2.5, ram, True, reason, now().isoformat())  # below spec 12 GiB: measured peak <= 2 GiB


def open_caps(profile: str, reason: str, frac: float = 0.75) -> Caps:
    threads = max(1, int(frac * ncpus()))
    ram = frac * mem_total_gib()
    try:
        vram = frac * gpu_status()["total_mib"] / 1024
    except Exception:
        vram = 32.0
    return Caps(profile, 0, threads, round(vram, 1), round(ram, 1), True, reason, now().isoformat())


def decide(t: dt.datetime, pres: dict | None, last_other: float | None) -> Caps:
    if t >= END:
        c = shared_caps("ended", 19, "authorized window ended 2026-12-31 18:00")
        c.gpu_allowed = False
        return c
    if t >= RESERVED_START:
        return open_caps("reserved", "approved reservation 14-31 Dec")
    if t < WEEKEND_START:
        return shared_caps("low", 19, "Friday: deprioritized until midnight")
    if pres is None:
        return shared_caps("shared", 15, "presence detection failed: fail safe")
    if pres["present"]:
        return shared_caps("shared", 15, "other users present")
    quiet = time.time() - (last_other or 0)
    if last_other is None or quiet >= HYSTERESIS_S:
        return open_caps("open", f"nobody else present for >= {HYSTERESIS_S // 60} min")
    return shared_caps("shared", 15, f"nobody else present for {int(quiet // 60)} min (< 30, hysteresis)")


def _atomic_write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def guard_tick() -> Caps:
    ROOT.mkdir(parents=True, exist_ok=True)
    state = json.loads(STATE_PATH.read_text()) if STATE_PATH.exists() else {}
    # On first start assume someone was just seen: opening up needs a full quiet window.
    last_other = state.get("last_other_seen", time.time())
    try:
        pres = presence()
    except Exception as e:  # noqa: BLE001
        pres = None
        state["last_error"] = repr(e)
    if pres is None or pres["present"]:
        last_other = time.time()
    if pres is not None:            # history of other users' GPU memory (for the stability rule)
        hist = [h for h in state.get("gpu_hist", []) if time.time() - h[0] <= GPU_HIST_S]
        hist.append([time.time(), pres["other_gpu_mib"]])
        state["gpu_hist"] = hist
        prev_ids = set(state.get("presence", {}) and state["presence"].get("other_session_ids", []) or [])
        new = set(pres["other_session_ids"]) - prev_ids
        if new and "presence" in state:
            state["last_new_login"] = time.time()
            with open(LOG_PATH, "a") as f:
                f.write(f"{now().isoformat()}\tnew login session(s) by another user: {len(new)}\n")
    caps = decide(now(), pres, last_other)
    prev = state.get("profile")
    state.update(last_other_seen=last_other, profile=caps.profile, presence=pres)
    _atomic_write(STATE_PATH, json.dumps(state, indent=1))
    _atomic_write(PROFILE_PATH, json.dumps(asdict(caps), indent=1))
    if prev != caps.profile:
        with open(LOG_PATH, "a") as f:
            f.write(f"{caps.updated}\t{prev}->{caps.profile}\t{caps.reason}\n")
    return caps


GPU_HIST_S = 40 * 60
STABLE_WINDOW_S = 30 * 60
STABLE_TOL_MIB = 256


def others_gpu_mem_stable() -> tuple[bool, str]:
    """Owner rule (2026-12-12): other users' GPU memory must not have grown in the last 30 min.
    Needs >= 30 min of guard history (fails safe otherwise)."""
    try:
        hist = json.loads(STATE_PATH.read_text()).get("gpu_hist", [])
    except Exception as e:  # noqa: BLE001
        return False, f"no guard history ({e!r})"
    if not hist or time.time() - hist[0][0] < STABLE_WINDOW_S - 90:
        return False, "less than 30 min of GPU-memory history"
    win = [m for t, m in hist if time.time() - t <= STABLE_WINDOW_S]
    lo_first = win[0]
    grown = max(win) - lo_first
    if grown > STABLE_TOL_MIB:
        return False, f"other users' GPU memory grew {grown:.0f} MiB in the last 30 min"
    return True, "stable"


def recent_new_login(window_s: float = 1800) -> bool:
    """True if the guard saw a new login session by another user within window_s."""
    try:
        st = json.loads(STATE_PATH.read_text())
        return time.time() - st.get("last_new_login", 0) < window_s
    except Exception:  # noqa: BLE001
        return True                     # fail safe: assume someone new may need memory


def current_caps(max_age_s: float = 300) -> Caps:
    """Caps for a new chunk. Stale/missing guard output => recompute directly."""
    try:
        d = json.loads(PROFILE_PATH.read_text())
        age = (now() - dt.datetime.fromisoformat(d["updated"])).total_seconds()
        if age <= max_age_s:
            return Caps(**d)
    except Exception:  # noqa: BLE001
        pass
    return guard_tick()


def sentinel(name: str) -> bool:
    return (REPO / name).exists()


def apply_thread_caps(threads: int) -> None:
    for var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[var] = str(threads)
