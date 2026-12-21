"""Synthetic compatibility and corruption tests. No private or protected inputs."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import pyarrow as pa
import pyarrow.parquet as pq

from .admission import example_id, screened
from .wire import CONTRACT, FILES, NULLABLE, USES, Reject, canonical, digest, identity, parse
from .store import chain, integrate
from .synthetic import ENV, PINS, RENDER, expected, expected_checks

REV = "d" * 64


def fixture(root, batch="first", change=None):
    path = root / batch
    path.mkdir(mode=0o700)
    data = expected("a" * 40)
    if change:
        change(data)
    for e, a, r in data.values():
        e["example_id"] = a["example_id"] = r["example_id"] = example_id(e, a, RENDER)
        a["receipt_sha256"] = identity(r)
        a["rendered_sha256"] = identity([e["input_lean"], e["target_lean"]])
    tables = list(zip(*sorted(data.values(), key=lambda t: t[0]["example_id"])))
    for name, rows in zip(FILES, tables):
        fields = list(FILES[name]) + sorted(set(rows[0]) - set(FILES[name]))
        schema = pa.schema(
            [pa.field(field, pa.string(), nullable=field in NULLABLE) for field in fields]
        )
        pq.write_table(
            pa.Table.from_pylist(list(rows), schema=schema), path / name, compression="zstd"
        )
    (path / "evidence.json").write_bytes(canonical(tables[2]) + b"\n")
    files = []
    for f in sorted(path.iterdir()):
        f.chmod(0o600)
        b = f.read_bytes()
        files.append(dict(path=f.name, sha256=digest(b), bytes=len(b), rows=3))
    m = dict(
        batch_id=batch,
        schema="track-e/v1",
        kind="fixture",
        producer_commit="a" * 40,
        supersedes=None,
        source_revisions={tables[1][0]["source_id"]: "a" * 40},
        environment_pins={ENV: PINS},
        split_policy_id="fixture-only-v1",
        render_policy_id=RENDER,
        exclusion_digest=identity(["synthetic_only"]),
        counts=dict({k: int(k in data) for k in USES}, families=2),
        files=files,
    )
    raw = canonical(m) + b"\n"
    (path / "manifest.json").write_bytes(raw)
    (path / "manifest.json").chmod(0o600)
    o = dict(
        batch_id=batch,
        kind="fixture",
        sha256=digest(raw),
        producer_commit=m["producer_commit"],
        offer_commit="b" * 40,
        contract_digest=CONTRACT,
    )
    return path, o, dict(replay=identity(expected_checks()))


class Intake(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "store"
        self.root.mkdir(mode=0o700)

    def load(self, args, parent=None):
        return integrate(self.root, *args, REV, parent)

    def test_clean_rebuild(self):
        batch = fixture(self.base)
        first = self.load(batch)
        self.assertEqual(first["eligible_for_review"], 0)
        self.assertEqual(first["accepted"], {"search": 1, "proof": 1, "transition": 1})
        self.assertEqual(first, self.load(batch))
        other = self.base / "other"
        other.mkdir(mode=0o700)
        self.assertEqual(first, integrate(other, *batch, REV))
        self.assertEqual(self.load(batch, first["head"])["status"], "already_recorded")
        second = self.load(fixture(self.base, "second"), first["head"])
        self.assertEqual(second["status"], "quarantined")
        self.assertEqual(second["head"], first["head"])
        self.assertEqual(second["rejected"]["proof"]["duplicate_render"], 1)
        self.assertEqual(len(chain(self.root, first["head"])), 1)
        batch[1]["sha256"] = "0" * 64
        with self.assertRaisesRegex(Reject, "immutable_conflict"):
            self.load(batch)

    def test_recovery(self):
        first = self.load(fixture(self.base))
        batch = fixture(self.base, "next")
        with patch("track_e.store.os.rename", side_effect=OSError):
            with self.assertRaises(OSError):
                self.load(batch, first["head"])
        self.assertEqual(len(chain(self.root, first["head"])), 1)
        second = self.load(batch, first["head"])
        self.assertEqual(second["head"], first["head"])
        (self.root / (second["receipt"] + ".json")).write_bytes(b"x")
        with self.assertRaisesRegex(Reject, "snapshot_digest"):
            chain(self.root, second["receipt"])
        self.assertEqual(len(chain(self.root, first["head"])), 1)

    def test_missing_or_no_replay(self):
        b = fixture(self.base)
        self.assertEqual(self.load((self.base / "missing", *b[1:]))["status"], "unavailable")
        b[2]["replay"] = "0" * 64
        with self.assertRaisesRegex(Reject, "independent_replay"):
            self.load(b)

    def test_corruption(self):
        for name in ("examples.parquet", "audit.parquet", "manifest.json", "evidence.json"):
            b = fixture(self.base, name)
            f = b[0] / name
            f.write_bytes(b"corrupt")
            with self.assertRaises(Reject):
                self.load(b)
        b = fixture(self.base, "unsafe")
        f = b[0] / "manifest.json"
        f.rename(self.base / "other")
        f.symlink_to(self.base / "other")
        with self.assertRaises(OSError):
            self.load(b)
        with self.assertRaises(Reject):
            parse(b'{"a":1,"a":2}')

    def test_rehashed_mutations(self):
        for i, (kind, table, update) in enumerate(
            [
                ("transition", 1, dict(split="development")),
                ("transition", 0, dict(proof_id=None)),
                ("proof", 0, dict(problem_id="changed")),
                ("proof", 1, dict(rights="unknown")),
                ("statement", 1, dict(source_revision="different")),
                ("proof", 2, dict(checks={})),
                ("transition", 2, dict(span=[0, 1])),
                ("proof", 1, dict(teacher="other")),
                ("proof", 1, dict(axioms='["sorryAx"]')),
                ("proof", 1, dict(exclusion="unknown")),
                ("proof", 0, dict(input_lean="theorem fake : False := ")),
                ("proof", 0, dict(target_lean="by sorry")),
                ("proof", 1, dict(checker_environment="old")),
            ]
        ):
            with self.subTest(i=i), self.assertRaises(Reject):
                self.load(fixture(self.base, str(i), lambda d: d[kind][table].update(update)))

    def test_projection_boundaries(self):
        for i, text in enumerate(
            [
                "-- note",
                "/-a/-b-/-/",
                "/-- docs -/",
                'fail "explain"',
                "by sorry",
                "by admit",
                "<think>abc</think>",
                "error: x",
                "unknown identifier",
                "theorem a : True := by native_decide",
                "«one two»",
                "\u202e",
                "Please solve this theorem",
            ]
        ):

            def change(rows):
                field = "input_lean" if i % 2 == 0 else "target_lean"
                rows["proof"][0][field] += " " + text

            with self.subTest(i=i), self.assertRaises(Reject):
                self.load(fixture(self.base, str(i), change))
        self.assertTrue(screened("Nat.add_comm α «x₁»"))

    def test_path_and_schema(self):
        batch = fixture(self.base)
        f = batch[0] / "manifest.json"
        m = parse(f.read_bytes())
        m["files"][0]["path"] = "../audit.parquet"
        f.write_bytes(canonical(m) + b"\n")
        batch[1]["sha256"] = digest(f.read_bytes())
        with self.assertRaisesRegex(Reject, "path"):
            self.load(batch)

        def extra(rows):
            for e, a, r in rows.values():
                e["informal"] = "x"

        with self.assertRaisesRegex(Reject, "columns"):
            self.load(fixture(self.base, "extra", extra))

    def test_unsigned_real_profile(self):
        batch = fixture(self.base)
        b, o, policy = batch
        m = parse((b / "manifest.json").read_bytes())
        m["kind"] = o["kind"] = "pilot"
        data = canonical(m) + b"\n"
        (b / "manifest.json").write_bytes(data)
        o["sha256"] = digest(data)
        with self.assertRaises(Reject):
            self.load(batch)
        o["rights_sha256"] = digest(b"{}")
        with self.assertRaises(FileNotFoundError):
            self.load(batch)
        side = self.base / "first.rights.json"
        side.write_bytes(b"bad")
        side.chmod(0o600)
        with self.assertRaisesRegex(Reject, "sidecar_digest"):
            self.load(batch)
        side.write_bytes(b"{}")
        with self.assertRaisesRegex(Reject, "unreviewed_pilot"):
            self.load(batch)

    def test_parent_bytes_required_even_if_next_offer_missing(self):
        batch = fixture(self.base)
        head = self.load(batch)["head"]
        missing = (self.base / "missing", *fixture(self.base, "next")[1:])
        self.assertEqual(self.load(missing, head)["head"], head)
        manifest = parse((batch[0] / "manifest.json").read_bytes())
        pins = [batch[1]["sha256"], identity(batch[1]), identity(batch[2])]
        pins.extend(f["sha256"] for f in manifest["files"])
        for h in pins:
            with self.subTest(digest=h):
                live = self.root / (h + ".blob")
                held = self.base / h
                live.rename(held)
                with self.assertRaisesRegex(Reject, "unavailable_evidence"):
                    self.load(missing, head)
                held.rename(live)
                data = live.read_bytes()
                live.write_bytes(bytes([data[0] ^ 1]) + data[1:])
                with self.assertRaisesRegex(Reject, "evidence_digest"):
                    self.load(batch, head)
                live.write_bytes(data)
                self.assertEqual(len(chain(self.root, head)), 1)

    def test_changed_decision_even_with_rehashed_snapshot(self):
        head = self.load(fixture(self.base))["head"]
        for field in ["records", "rights", "accepted"]:
            link = chain(self.root, head)[0]
            if field == "records":
                link[field][0]["input_lean"] = "changed"
            elif field == "rights":
                link[field]["uses"] = ["proof"]
            else:
                link[field]["proof"] = 200
            key = identity(link)
            path = self.root / (key + ".json")
            path.write_bytes(canonical(link))
            path.chmod(0o600)
            with self.assertRaisesRegex(Reject, "decision_drift"):
                chain(self.root, key)

    def test_withdrawal_before_evidence_and_missing_input(self):
        batch = fixture(self.base)
        head = self.load(batch)["head"]
        link = chain(self.root, head)[0]
        link["fixture"] = False
        link["offer"].update(kind="pilot", rights_sha256="f" * 64)
        link["rights"]["d2_parent"] = "0" * 64
        key = identity(link)
        path = self.root / (key + ".json")
        path.write_bytes(canonical(link))
        path.chmod(0o600)
        with self.assertRaisesRegex(Reject, "withdrawn_parent"):
            self.load((self.base / "missing", *batch[1:]), key)
        with self.assertRaisesRegex(Reject, "unavailable_parent"):
            self.load((self.base / "missing", *batch[1:]), "0" * 64)

    def test_parent_file_access_and_batch_binding(self):
        batch = fixture(self.base)
        head = self.load(batch)["head"]
        entry = self.root / ("id-" + batch[1]["batch_id"])
        entry.chmod(0o644)
        with self.assertRaisesRegex(Reject, "unsafe_file"):
            chain(self.root, head)
        entry.chmod(0o600)
        entry.write_bytes(b"0" * 64)
        with self.assertRaisesRegex(Reject, "id_binding"):
            chain(self.root, head)

    def test_receipt_identity(self):
        first = self.load(fixture(self.base))
        rows = chain(self.root, first["head"])[0]
        self.assertEqual(rows["rights"]["uses"], [])
        self.assertEqual(rows["rights"]["status"], "EXCLUDED_FIXTURE")
        for record in rows["records"]:
            self.assertNotIn("checks", record)
            self.assertNotIn("teacher", record)
            self.assertNotIn("output", record)


class Attribution(unittest.TestCase):
    def test_notice(self):
        from .logic import screen_notice

        screen_notice("Authors: A. Example")
        for t in (
            "Authors: A using Claude Code",
            "tool_Codex_v2",
            "ＧＰＴ-5",
            "LLM-assisted",
            "Harmonic",
        ):
            screen_notice(t)
        for t in ("", "   ", "no-AI", "CC BY-NC", "noncommercial"):
            with self.assertRaises(Reject):
                screen_notice(t)


class OriginAmendment(unittest.TestCase):
    def test_paired_parent_decisions(self):
        from .logic import APPROVED, OFFER, require_current, validate_pilot

        self.assertEqual(len(set(APPROVED.values())), 2)
        for key in APPROVED:
            require_current(key)
            with self.assertRaisesRegex(Reject, "unreviewed_pilot"):
                validate_pilot(
                    None,
                    None,
                    {"offer_commit": OFFER, "producer_commit": "x"},
                    {"local_parent": key},
                    None,
                )
        with self.assertRaisesRegex(Reject, "withdrawn_parent"):
            require_current("0" * 64)
