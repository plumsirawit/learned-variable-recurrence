from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from . import transport as t


class TransportTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.shared = t.directory(self.root, "shared")
        self.local = t.directory(self.root, "local")
        for folder in ("inbox", "outbox", "receipts"):
            t.directory(self.local, folder)
        a, b = b"a" * 4096, b"b" * 4096
        t.put(self.local / "outbox", "challenge.bin", a)
        note = t.encode(
            dict(
                local_root=str(self.local),
                sha256=t.sha(a),
                size=len(a),
                uses=[],
                training_authorization=False,
                expected_receiver_ed25519="r",
                sender_ed25519="z",
            )
        )
        t.put(self.shared, "rendezvous.json", note)
        t.put(
            self.local,
            "rendezvous.json",
            t.encode(dict(shared=str(self.shared), sha256=t.sha(note))),
        )
        t.put(self.shared, "echo.bin", a)
        t.put(self.shared, "reply.bin", b)
        self.reply = t.put(
            self.shared,
            "reply.json",
            t.encode(
                dict(
                    schema="track-e/transport-reply-1",
                    echo_sha256=t.sha(a),
                    sha256=t.sha(b),
                    uses=[],
                    training_authorization=False,
                    expected_receiver_ed25519="z",
                    sender_ed25519="r",
                    local_root="/tmp/fixture",
                )
            ),
        )
        self.blobs = {t.sha(x): x for x in (b"first", b"second")}
        self.manifest = dict(
            schema="track-e/transport-1",
            uses=[],
            training_authorization=False,
            files={
                k: dict(bytes=len(v), path=f"batch/{i}.json")
                for i, (k, v) in enumerate(self.blobs.items())
            },
        )

    def test_roundtrip_and_scratch(self):
        with self.assertRaises(ValueError):
            t.confirm(self.local, "0" * 64)
        t.confirm(self.local, self.reply)
        raw = t.encode(self.manifest)
        pin = t.sha(raw)
        folder = t.directory(t.directory(self.shared, "deliveries"), pin)
        for n, v in self.blobs.items():
            t.put(folder, n, v)
        t.put(folder, "transport.json", raw)
        receipt = t.delivery(self.local, pin, "scratch", lambda: None)
        self.assertEqual(receipt["bytes"], 11)
        self.assertEqual(receipt["admitted"], 0)
        staged = t.stage(self.local, pin, lambda: None)
        self.assertEqual(staged, t.stage(self.local, pin, lambda: None))
        self.assertEqual(
            sorted(f.name for f in (staged / "batch").iterdir()), ["0.json", "1.json"]
        )
        self.assertEqual(t.read(staged / "batch", "0.json"), b"first")
        self.assertEqual(t.delivery(self.local, pin, "scratch", lambda: None), receipt)
        with self.assertRaises(FileNotFoundError):
            t.delivery(self.local, pin, "scp", lambda: None)

    def test_interrupted_and_corrupt_delivery(self):
        raw = t.encode(self.manifest)
        pin = t.sha(raw)
        calls = []

        def fetch(k, limit):
            calls.append(k)
            if len(calls) == 3:
                raise InterruptedError
            return raw if k == "transport.json" else self.blobs[k]

        with self.assertRaises(InterruptedError):
            t.receive(self.local, pin, fetch, lambda: None)
        with self.assertRaises(ValueError):
            t.receive(self.local, pin, lambda k, l: b"bad", lambda: None)
        self.assertFalse((self.local / "receipts" / (pin + ".json")).exists())
        t.receive(self.local, pin, fetch, lambda: None)
        self.assertEqual(calls[2], calls[3])
        self.assertEqual(len(calls), 4)

    def test_paths_stop_and_immutability(self):
        for path in ("relative", "/tmp/../x", "/tmp/a b", "/tmp/x;true", "/tmp/x/"):
            with self.assertRaises(ValueError):
                t.remote_root(path)
        for name in ("..", "x/y", "-bad"):
            with self.assertRaises(ValueError):
                t.put(self.local, name, b"x")
        (self.local / "link").symlink_to(self.shared / "reply.bin")
        with self.assertRaises(OSError):
            t.read(self.local, "link")
        with self.assertRaises(ValueError):
            t.put(self.shared, "echo.bin", b"different")
        (self.local / "STOP").touch()
        with self.assertRaises(ValueError):
            t.confirm(self.local, self.reply)

    def test_corrupt_metadata(self):
        for key, value in (("uses", ["training"]), ("training_authorization", True)):
            raw = t.encode(dict(self.manifest, **{key: value}))
            with self.assertRaises(ValueError):
                t.receive(self.local, t.sha(raw), lambda k, l: raw, lambda: None)
        next(iter(self.manifest["files"].values()))["path"] = "../scope.json"
        raw = t.encode(self.manifest)
        with self.assertRaises(ValueError):
            t.receive(self.local, t.sha(raw), lambda k, l: raw, lambda: None)

    def test_direct_requires_verified_peer_and_exact_bytes(self):
        with self.assertRaises(FileNotFoundError):
            t.probe_direct(self.local, lambda: None)
        t.confirm(self.local, self.reply)
        with patch.object(t, "direct", return_value=b"wrong"):
            with self.assertRaises(ValueError):
                t.probe_direct(self.local, lambda: None)
        with patch.object(t, "direct", return_value=b"b" * 4096):
            result = t.probe_direct(self.local, lambda: None)
            self.assertEqual(result["challenge"], t.sha(b"b" * 4096))
        self.assertIn("StrictHostKeyChecking=yes", t.STRICT)
        self.assertIn("BatchMode=yes", t.STRICT)
        self.assertIn("UpdateHostKeys=no", t.STRICT)

    def test_scp_host_check_and_limits(self):
        from types import SimpleNamespace

        fp = "SHA256:" + "a" * 43

        def simulate(args, **kwargs):
            self.assertIn("StrictHostKeyChecking=yes", args)
            self.assertIn("BatchMode=yes", args)
            self.assertIn("--fsize=4096:4096", args)
            self.assertTrue(args[-2].endswith("@ribeiro:/tmp/fixture/reply.bin"))
            t.put(Path(args[-1]).parent, "received", b"test")
            return SimpleNamespace(
                returncode=0,
                stderr=b"Server host key: ssh-ed25519 " + fp.encode() + b"\nknown and matches",
            )

        with patch.object(
            t.pwd, "getpwuid", return_value=SimpleNamespace(pw_name="fixture")
        ), patch.object(t.subprocess, "run", side_effect=simulate):
            self.assertEqual(t.direct("/tmp/fixture", "reply.bin", fp, self.local, 4096), b"test")
            with self.assertRaises(ValueError):
                t.direct("/tmp/fixture", "reply.bin", "SHA256:" + "b" * 43, self.local, 4096)
