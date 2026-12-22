"""Transport only. Pin every delivery out of band and keep it in private quarantine."""

import hashlib
import json
import os
import pwd
from pathlib import Path
import re
import stat
import subprocess
import tempfile

LIMIT = 64 << 20
HASH = re.compile(r"[0-9a-f]{64}")
NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}")
RIBEIRO = "ribeiro"
STRICT = (
    "BatchMode=yes",
    "StrictHostKeyChecking=yes",
    "UpdateHostKeys=no",
    "HostKeyAlgorithms=ssh-ed25519",
    "AddKeysToAgent=no",
    "ForwardAgent=no",
    "ForwardX11=no",
    "ClearAllForwardings=yes",
    "ControlMaster=no",
    "ControlPath=none",
    "PermitLocalCommand=no",
    "ConnectTimeout=8",
    "ConnectionAttempts=1",
)


def require(ok):
    if not ok:
        raise ValueError("invalid private transport or commitment")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, separators=(",", ":"), sort_keys=True) + "\n").encode()


def private(path):
    meta = path.lstat()
    require(path.is_absolute() and path.resolve(strict=True) == path)
    require(stat.S_ISDIR(meta.st_mode) and meta.st_uid == os.getuid())
    require(
        stat.S_IMODE(meta.st_mode) == 0o700 and not path.is_relative_to(Path.home().resolve())
    )
    require(not any((path / flag).exists() for flag in ("STOP", "REVOKED")))
    return path


def component(name):
    require(type(name) is str and NAME.fullmatch(name) is not None)
    return name


def read(root, name, limit=LIMIT):
    require(0 < limit <= LIMIT)
    path = private(root) / component(name)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid())
        require(stat.S_IMODE(s.st_mode) == 0o600 and s.st_size <= limit)
        data = f.read(limit + 1)
        require(len(data) == s.st_size)
        return data


def put(root, name, data):
    """Link a synced private file without replacing existing or interrupted evidence."""
    target = private(root) / component(name)
    require(type(data) is bytes and 0 < len(data) <= LIMIT)
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=root, prefix=".pending-", delete=False) as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(f.name, target)
        except FileExistsError:
            pass
    require(read(root, name) == data)
    return sha(data)


def directory(parent, name):
    target = private(parent) / component(name)
    target.mkdir(mode=0o700, exist_ok=True)
    return private(target)


def remote_root(value):
    require(type(value) is str and value.startswith("/tmp/") and len(value) < 512)
    for part in value.split("/")[1:]:
        component(part)
    return value


def direct(root, name, fingerprint, local, limit):
    """Use OpenSSH scp in default SFTP mode. Never accept a changed or unknown key."""
    require(re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", fingerprint))
    require(type(limit) is int and 0 < limit <= LIMIT)
    source = (
        component(pwd.getpwuid(os.getuid()).pw_name)
        + "@"
        + RIBEIRO
        + ":"
        + remote_root(root)
        + "/"
        + component(name)
    )
    tmp = Path(tempfile.mkdtemp(prefix="attempt-", dir=private(local)))
    args = ["/usr/bin/prlimit", f"--fsize={limit}:{limit}", "--", "/usr/bin/scp", "-v", "-B"] + [
        v for item in STRICT for v in ("-o", item)
    ]
    result = subprocess.run(
        args + ["--", source, str(tmp / "received")],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        timeout=90,
        env=dict(os.environ, LC_ALL="C"),
    )
    require(result.returncode == 0)
    keys = re.findall(rb"Server host key: ssh-ed25519 (SHA256:[A-Za-z0-9+/]+)", result.stderr)
    require(keys == [fingerprint.encode()] and b"known and matches" in result.stderr)
    return read(tmp, "received", limit)


def confirm(local, response_pin):
    """Confirm an independent peer's echo and challenge before opening a data route."""
    require(HASH.fullmatch(response_pin))
    note = json.loads(read(local, "rendezvous.json", 4096))
    shared = private(Path(note["shared"]))
    raw = read(shared, "rendezvous.json", 8192)
    require(sha(raw) == note["sha256"])
    request = json.loads(raw)
    require(request["local_root"] == str(local) and request["size"] == 4096)
    require(not request["uses"] and request["training_authorization"] is False)
    packet = read(shared, "reply.json", 8192)
    require(sha(packet) == response_pin)
    reply = json.loads(packet)
    require(reply["schema"] == "track-e/transport-reply-1")
    require(reply["sender_ed25519"] == request["expected_receiver_ed25519"])
    require(reply["expected_receiver_ed25519"] == request["sender_ed25519"])
    require(reply["uses"] == [] and reply["training_authorization"] is False)
    remote_root(reply["local_root"])
    echo = read(shared, "echo.bin", 4096)
    require(len(echo) == 4096 and echo == read(private(local / "outbox"), "challenge.bin", 4096))
    require(sha(echo) == reply["echo_sha256"] == request["sha256"])
    data = read(shared, "reply.bin", 4096)
    require(len(data) == 4096 and data != echo and sha(data) == reply["sha256"])
    inbox = private(local / "inbox")
    put(inbox, "echo.bin", echo)
    put(inbox, "reply.bin", data)
    put(inbox, "reply.json", packet)
    receipt = dict(
        request=sha(raw),
        reply=response_pin,
        echo=sha(echo),
        challenge=sha(data),
        uses=[],
        training_authorization=False,
        release=False,
    )
    put(private(local / "receipts"), "roundtrip.json", encode(receipt))
    return receipt


def receive(local, expected, fetch, guard):
    """Recover by verified file. No scanner, parser, model or training action is triggered."""
    guard()
    private(local)
    require(HASH.fullmatch(expected))
    dest = directory(private(local / "inbox"), expected)

    def copy(folder, name, wanted, limit):
        guard()
        data = read(folder, name, limit) if (folder / name).exists() else fetch(name, limit)
        require(0 < len(data) <= limit and sha(data) == wanted)
        put(folder, name, data)
        return data

    raw = copy(dest, "transport.json", expected, 1 << 20)
    m = json.loads(raw)
    require(encode(m) == raw and set(m) == {"schema", "files", "uses", "training_authorization"})
    require(
        m["schema"] == "track-e/transport-1"
        and m["uses"] == []
        and m["training_authorization"] is False
    )
    files = m["files"]
    require(type(files) is dict and 0 < len(files) <= 256)
    size = 0
    for key, entry in files.items():
        require(HASH.fullmatch(key) and set(entry) == {"bytes", "path"})
        require(type(entry["bytes"]) is int and 0 < entry["bytes"] <= LIMIT)
        size += entry["bytes"]
        parts = entry["path"].split("/")
        require(1 <= len(parts) <= 2 and all(component(part) for part in parts))
        require(parts[-1].endswith((".json", ".json.xz", ".jsonl.gz")))
    require(size <= 256 << 20 and len({e["path"] for e in files.values()}) == len(files))
    objects = directory(dest, "objects")
    for key, entry in files.items():
        data = copy(objects, key, key, entry["bytes"])
        require(len(data) == entry["bytes"])
    guard()
    receipt = dict(
        transport=expected,
        bytes=size,
        files=len(files),
        admitted=0,
        uses=[],
        training_authorization=False,
        release=False,
    )
    put(private(local / "receipts"), expected + ".json", encode(receipt))
    return receipt


def verified_peer(local):
    private(local)
    evidence = json.loads(read(private(local / "receipts"), "roundtrip.json", 4096))
    inbox = private(local / "inbox")
    packet = read(inbox, "reply.json", 8192)
    require(sha(packet) == evidence["reply"])
    require(sha(read(inbox, "reply.bin", 4096)) == evidence["challenge"])
    require(sha(read(inbox, "echo.bin", 4096)) == evidence["echo"])
    return evidence, json.loads(packet)


def delivery(local, pin, route, guard, *, archive=None):
    """Read immutable, pinned objects via one explicitly verified route."""
    guard()
    require(route in ("scratch", "scp") and HASH.fullmatch(pin))
    evidence, peer = verified_peer(local)
    if route == "scratch":
        require(confirm(local, evidence["reply"]) == evidence)
        shared = private(Path(json.loads(read(local, "rendezvous.json", 4096))["shared"]))
        parent = private(private(shared / "deliveries") / pin)

        def fetch(name, limit):
            return read(parent, name, limit)

    else:
        proof = json.loads(read(local / "receipts", "direct.json", 4096))
        require(
            proof
            == dict(roundtrip=sha(encode(evidence)), challenge=evidence["challenge"], uses=[])
        )
        remote = remote_root(peer["local_root"]) + "/deliveries/" + pin

        def fetch(name, limit):
            return direct(remote, name, peer["sender_ed25519"], local, limit)

    if archive is None:
        return receive(local, pin, fetch, guard)

    # Scratch may expire between handoffs. Never rewrite either endpoint or
    # require the former shared directory to remain online for local replays.
    require(route == "scratch" and archive != local)
    previous, prior_peer = verified_peer(archive)
    for key in ("sender_ed25519", "expected_receiver_ed25519"):
        require(peer[key] == prior_peer[key])
    require(
        not {previous["echo"], previous["challenge"]}
        & {evidence["echo"], evidence["challenge"]}
    )

    def both():
        guard()
        private(local)
        private(archive)
        private(shared)

    both()
    receipt = receive(archive, pin, fetch, both)
    both()
    record = dict(
        prior=sha(encode(previous)),
        roundtrip=sha(encode(evidence)),
        receipt=sha(encode(receipt)),
        transport=pin,
        uses=[],
        training_authorization=False,
    )
    put(private(local / "receipts"), pin + ".json", encode(record))
    return receipt


def probe_direct(local, guard):
    guard()
    evidence, peer = verified_peer(local)
    data = direct(peer["local_root"], "reply.bin", peer["sender_ed25519"], local, 4096)
    guard()
    require(len(data) == 4096 and sha(data) == evidence["challenge"])
    receipt = dict(roundtrip=sha(encode(evidence)), challenge=sha(data), uses=[])
    put(private(local / "receipts"), "direct.json", encode(receipt))
    return receipt


def stage(local, pin, guard):
    """Expose an exact, isolated file layout for preflight only. No admission."""
    guard()
    private(local)
    require(HASH.fullmatch(pin))
    source = private(private(local / "inbox") / pin)
    objects = private(source / "objects")

    def cached(name, limit):
        return read(source if name == "transport.json" else objects, name, limit)

    receipt = read(private(local / "receipts"), pin + ".json", 4096)
    require(receipt == encode(receive(local, pin, cached, guard)))
    manifest = json.loads(read(source, "transport.json", 1 << 20))
    root = directory(directory(local, "quarantine"), pin)
    for digest, entry in manifest["files"].items():
        guard()
        parts = entry["path"].split("/")
        dest = directory(root, parts[0]) if len(parts) == 2 else root
        name = component(parts[-1])
        if not (dest / name).exists():
            try:
                os.link(objects / digest, dest / name, follow_symlinks=False)
            except FileExistsError:
                pass
        require(sha(read(dest, name, entry["bytes"])) == digest)
    guard()
    return root
