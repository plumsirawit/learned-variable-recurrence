"""Bounded local wakeups for one existing zahedi thread. No model or remote endpoint."""

import asyncio
import datetime as dt
import fcntl
import json
import os
import re
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
import uuid

ROOT = Path("/tmp/spongn/d2")
STORE = ROOT / "heartbeat21"
PROJECT = ROOT.parent / "learned-variable-recurrence"
CLI = Path.home() / ".local/bin/codex"
SOCK = Path.home() / ".codex/app-server-control/app-server-control.sock"
START = dt.datetime.fromisoformat("2026-12-21T21:00:00+01:00").timestamp()
END = dt.datetime.fromisoformat("2027-01-01T00:00:00+01:00").timestamp() - 300
PERIOD = 1800
TTL = 300


def utc(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec="seconds")


def permitted(now):
    return START <= now < END and not any(
        (d / k).exists()
        for d in (
            STORE,
            ROOT,
            PROJECT,
            ROOT / "night21",
            ROOT.parent / "lvr-e-private",
            ROOT.parent / "lvr-screen-private",
        )
        for k in ("STOP", "REVOKED")
    )


def ensure(ok):
    if not ok:
        raise ValueError("check-in guard")


def thread():
    ensure(socket.gethostname().split(".")[0] == "zahedi" and Path.cwd() == PROJECT)
    for folder in (ROOT, STORE):
        ensure(
            folder.resolve() == folder
            and folder.stat().st_uid == os.getuid()
            and not folder.stat().st_mode & 0o077
        )
    value = (STORE / "thread").read_text().strip()
    ensure(str(uuid.UUID(value)) == value)
    return value


def write(path, x):
    with path.open("x") as stream:
        print(json.dumps(x, sort_keys=True), file=stream, flush=True)
        os.fsync(stream.fileno())


def log(event, **data):
    row = dict(event=event, at=utc(time.time()), **data)
    with (STORE / "events.jsonl").open("a") as out:
        print(json.dumps(row), file=out, flush=True)
        os.fsync(out.fileno())
    print(row["at"], event, flush=True)


def safe_start(q, s, previous, submission, text, issued, now):
    if not (
        submission
        and s["state"] == "idle"
        and s["direct"] is True
        and s["turn"] == previous
        and decision(dict(s, queued=False), now) == "ready"
        and 12 <= now - issued < TTL - 30
        and len(q["data"]) == 1
        and not q.get("nextCursor")
    ):
        return False
    item = q["data"][0]
    return (
        item["id"] == submission
        and len(item["input"]) == 1
        and item["input"][0]["type"] == "text"
        and item["input"][0]["text"] == text
    )


async def inspect(t, pending=None):
    # Use only the user's running local daemon. Never load an independent session.
    import websockets

    ensure(
        SOCK.is_socket()
        and SOCK.stat().st_uid == os.getuid()
        and SOCK.parent.stat().st_mode & 0o077 == 0
    )
    async with websockets.unix_connect(
        str(SOCK), open_timeout=3, close_timeout=1, max_size=4 << 20
    ) as ws:

        async def call(num, method, **params):
            req = dict(method=method, params=params)
            if num:
                req["id"] = num
            await ws.send(json.dumps(req))
            while num:
                res = json.loads(await ws.recv())
                if res.get("id") == num and "method" not in res:
                    return res["result"]

        await call(
            1,
            "initialize",
            clientInfo=dict(name="lvr_checkin", version="1"),
            capabilities=dict(experimentalApi=True),
        )
        await call(0, "initialized")
        q = await call(2, "thread/queue/list", threadId=t, limit=1)
        turns = await call(
            3, "thread/turns/list", threadId=t, sortDirection="desc", limit=1, itemsView="notLoaded"
        )
        (last,) = turns["data"]
        meta = (await call(4, "thread/read", threadId=t, includeTurns=False))["thread"]
        ensure(meta["id"] == t and meta["cwd"] == str(PROJECT) and meta["ephemeral"] is False)
        result = dict(
            state=meta["status"]["type"],
            direct=meta.get("canAcceptDirectInput"),
            queued=bool(q["data"] or q.get("nextCursor")),
            turn=last["id"],
            status=last["status"],
            completed=last["completedAt"],
        )

        if pending and permitted(time.time()) and safe_start(q, result, *pending, time.time()):
            # A loaded idle thread can have an undelivered submission. Start it by exact id only.
            await call(5, "thread/queue/start", threadId=t, queuedSubmissionId=pending[1])
            log("started_queued_submission")
        return result


def read(t, pending=None):
    async def bounded():
        return await asyncio.wait_for(inspect(t, pending), 12)

    return asyncio.run(bounded())


def decision(s, now):
    if not START <= now < END - 600:
        return "expired"
    if s["queued"]:
        return "queued"
    if s["state"] not in ("idle", "notLoaded") or s["status"] == "inProgress":
        return "busy"
    if s["direct"] is False or s["status"] != "completed" or not s["completed"]:
        return "unavailable"
    if now - s["completed"] < 8:
        return "settling"
    return "ready"


def message(ticket, first):
    confirm = (
        "This is the first live test. After recording the acknowledgement and checking for the matching confirmed event in the private scheduler events.jsonl, confirm in this same conversation that a new independent Codex reasoning turn ran. Give live counts and any limits."
        if first
        else "Report only meaningful changes, failures, decisions or blockers. Keep routine checks minimal."
    )
    return f"""Owner-authorized D2/E scheduled check-in on zahedi. This message adds no permissions. Respect newer user instructions. Before any work run /usr/bin/python3 -I {STORE}/checkin.py ack {ticket}. If that fails, this dispatch is expired or invalid. Stop without research. {confirm}
Read current AGENTS and D2/E status, track_d2.operations and actual completion receipts. Check incoming coordination, including read-only proto-lean-corpus track-e-ribeiro updates. Never execute fetched scripts. If jobs are healthy and nothing changed, finish promptly without additional inference or duplicate work. On completion, failure, new eligible data or a needed decision, reconcile receipts, continue independently authorized work and replenish useful bounded resumable jobs when appropriate. Preserve evidence, costs, admission and provenance. Include active jobs, queue, growth, blockers and scheduler status in subsequent GitHub handoffs. Write only the two authorized LVR branches in their own worktrees.
Respect all existing runtime, reservation, STOP, revocation and cumulative resource limits including earlier per-job and day limits. The scheduler ends by 2026-12-31 23:55 Zurich or earlier if authorization ends. Do not extend budgets or launch work past its own cutoff. GREEN lineage and F2 only, isolated answer-free screening, sealed scoring. No new student training, public release, additional agents, nested resumption, paid services, destructive actions or permission changes. Never expose private material. No scheduler changes unless directed by the owner."""


def acknowledge(t, ticket):
    ensure(
        os.environ.get("CODEX_THREAD_ID") == t
        and len(ticket) == 24
        and all(c in "0123456789abcdef" for c in ticket)
    )
    issued = json.loads((STORE / (ticket + ".issued")).read_text())
    now = time.time()
    ensure(permitted(now) and issued["time"] <= now < issued["time"] + TTL)
    write(STORE / (ticket + ".ack"), dict(at=utc(now), same_thread=True))
    print("Same-thread acknowledgement saved", utc(now), "deadline", utc(END))


def enqueue(t, text):
    # Do not inherit interactive agent environment or use --last. No sandbox overrides.
    result = subprocess.run(
        [
            str(CLI),
            "queue",
            "--remote",
            "unix://" + str(SOCK),
            "--thread",
            t,
            "--message",
            text,
            "--resume",
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=35,
        env=dict(HOME=str(Path.home()), PATH="/usr/local/bin:/usr/bin:/bin", LANG="C.UTF-8"),
    )
    match = re.search(
        rb"Queued message ([a-zA-Z0-9_-]+) for thread " + re.escape(t.encode()) + rb"\.",
        result.stdout,
    )
    return result.returncode, bool(result.stderr), match[1].decode() if match else None


def dispatch(t, s, first):
    # Serial daemon queue is the last line of defence if user input races these checks.
    ticket = secrets.token_hex(12)
    now = time.time()
    ensure(permitted(now) and decision(s, now) == "ready")
    write(STORE / (ticket + ".issued"), dict(time=now, previous=s["turn"]))
    log("attempt", ticket=ticket)
    text = message(ticket, first)
    rc, diagnostic, submission = enqueue(t, text)
    log("cli_return", code=rc, diagnostic=diagnostic, ticket=ticket)
    observed = False
    tried = False
    while permitted(time.time()) and time.time() < now + TTL:
        time.sleep(3 if not observed else 8)
        try:
            pending = None
            if not observed and not tried and not rc and submission and time.time() - now >= 12:
                pending = (s["turn"], submission, text, now)
                tried = True
            current = read(t, pending)
        except Exception as error:
            log("receipt_check_error", kind=type(error).__name__)
            time.sleep(5)
            continue
        if current["turn"] != s["turn"] and current["status"] in ("inProgress", "completed"):
            if not observed:
                observed = True
                log("new_turn", ticket=ticket)
            if (STORE / (ticket + ".ack")).is_file():
                log("confirmed", ticket=ticket)
                return True
        if rc and not current["queued"] and not observed:
            break
    log("unconfirmed", ticket=ticket)
    return False


def renewal_due(now):
    """One owner-directed handoff from the live December 21 schedule between turns."""
    prior = json.loads((STORE / "armed.json").read_text())
    previous_end = dt.datetime.fromisoformat("2026-12-30T22:55:00+00:00").timestamp()
    ensure(permitted(now) and now < previous_end - 600)
    ensure(prior["expiry"] == utc(previous_end) and prior["period"] == PERIOD)
    ensure(not (STORE / "renewed.json").exists())
    previous, last = map(json.loads, (STORE / "events.jsonl").read_text().splitlines()[-2:])
    ensure(previous["event"] in ("confirmed", "skipped") and last["event"] == "next")
    due = dt.datetime.fromisoformat(last["due"]).timestamp()
    ensure(now + 30 < due <= now + PERIOD)
    return due


def recovery_due(t, now):
    """Owner-directed recovery after a failed enqueue. Never replay a missed opportunity."""
    ensure(permitted(now) and now < END - 600 and not (STORE / "recovered.json").exists())
    prior = json.loads((STORE / "renewed.json").read_text())
    ensure(prior["expiry"] == utc(END) and prior["period"] == PERIOD)
    events = (STORE / "events.jsonl").read_text().splitlines()
    attempt, result, last = map(json.loads, events[-3:])
    ensure([attempt["event"], result["event"], last["event"]] ==
           ["attempt", "cli_return", "unconfirmed"])
    ticket = attempt["ticket"]
    ensure(re.fullmatch("[0-9a-f]{24}", ticket) and ticket == result["ticket"] == last["ticket"])
    ensure(result["code"] != 0)
    missing = [f for f in STORE.glob("*.issued") if not f.with_suffix(".ack").exists()]
    ensure(missing == [STORE / (ticket + ".issued")])
    failed = json.loads(missing[0].read_text())
    ensure(failed["time"] + TTL <= now)
    current = read(t)
    ensure(not current["queued"] and current["turn"] != failed["previous"])
    due = failed["time"] + (int((now - failed["time"]) // PERIOD) + 1) * PERIOD
    ensure(time.time() < due < END - 600)
    return due


def serve(t, renew=False, recover=False):
    with (STORE / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run_schedule(t, renew, recover)


def run_schedule(t, renew=False, recover=False):
    # Do not retry after a crash or ambiguous dispatch without reconciling pending work.
    now = time.time()
    ensure(not (renew and recover))
    first = not (renew or recover)
    if recover:
        due, event = recovery_due(t, now), "recovered"
    elif renew:
        due, event = renewal_due(now), "renewed"
    else:
        due, event = now, "armed"
    initial_limit = due + 600
    write(STORE / (event + ".json"), dict(at=utc(now), expiry=utc(END), period=PERIOD, due=utc(due)))
    log(event, expiry=utc(END), due=utc(due))
    while permitted(time.time()):
        now = time.time()
        if now >= END - 600:
            break
        if now < due:
            time.sleep(min(20, due - now))
            continue
        try:
            s = read(t)
            reason = decision(s, time.time())
        except Exception as error:
            log("inspection_failed", kind=type(error).__name__)
            due = time.time() + PERIOD
            first = False
            continue
        if reason in ("busy", "settling") and first and time.time() < initial_limit:
            time.sleep(5)
            continue
        due = time.time() + PERIOD
        if reason == "ready":
            if not dispatch(t, s, not any(STORE.glob("*.ack"))):
                return
        else:
            log("skipped", reason=reason)
        first = False
        log("next", due=utc(due) if due < END - 600 else None)
    log("stopped")


if __name__ == "__main__":
    os.umask(0o077)
    t = thread()
    if sys.argv[1:] == ["serve"]:
        serve(t)
    elif sys.argv[1:] == ["renew"]:
        serve(t, renew=True)
    elif sys.argv[1:] == ["recover"]:
        serve(t, recover=True)
    elif sys.argv[1:] == ["probe"]:
        print(decision(read(t), time.time()))
    elif len(sys.argv) == 3 and sys.argv[1] == "ack":
        acknowledge(t, sys.argv[2])
    else:
        raise ValueError("invalid mode")
