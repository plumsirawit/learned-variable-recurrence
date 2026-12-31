"""F2 boundary tests. Synthetic fixtures stay outside every fitted corpus."""

from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from . import f2_import as incoming
from .f2_scan import clean
from .f2_data import formal, goal
from .f2_replay import header
from .f2_pack import schedule
from .f2_bpe import RESERVED
from .rehearse import supervise, load
from .f2_overlap import coverage
from .f2_cost import estimate
from .f2_data import evidence
from .f2_scan import REPORT
from tempfile import TemporaryDirectory
from pathlib import Path
import torch


class TestF2(unittest.TestCase):
    def test_lexer(self):
        for s in ["/- note /- nested -/ test -/", "/-- documentation -/", "/-! module -/", "-- tail"]:
            t = clean("α" + s + "\nβ")
            self.assertEqual(t.split(), ["α", "β"])
            self.assertEqual(len(t.encode()), len(("α" + s + "\nβ").encode()))
        self.assertEqual(clean("x/-x-/y"), "x     y")
        self.assertIsNone(clean("/- incomplete"))
        self.assertIsNone(clean("x -/"))
        self.assertTrue(formal("Nat.add_comm x₁ «α»"))
        for s in [
            '"x--y"',
            '"a/- b -/"',
            "«why is this true»",
            "«a--b»",
            "/-! doc -/",
            "by\n -- hello\n rfl",
            "sorry",
            "by native_decide",
            'fail "message"',
            "<think>statement</think>",
            "assistant: answer",
            "error: expected x",
        ]:
            self.assertFalse(formal(s), s)

    def test_state(self):
        self.assertTrue(goal("case succ\nx : ℕ\n⊢ x + 0 = x"))
        self.assertFalse(goal("x : ℕ"))
        self.assertFalse(goal("unsolved goals\nx : ℕ\n⊢ False"))
        self.assertFalse(goal("explain this\n⊢ False"))
        self.assertFalse(header("lemma a (x : ℝ :="))
        self.assertTrue(header("theorem a (x : ℝ) : x = x :="))

    def test_quarantine(self):
        from .bpe import tokenizer

        with self.assertRaises(RuntimeError):
            tokenizer()
        with self.assertRaises(ValueError):
            incoming.load(b"{}", b"")
        with self.assertRaises(ValueError):
            incoming.parse('{"x":1,"x":2}')
        row = {
            k: "a" * 64 for k in "id family parent environment evidence rights membership parser".split()
        }
        row.update(
            kind="whole",
            origin="teacher",
            teacher="b" * 64,
            phase="local_terminal",
            prompt="theorem a : True :=",
            target="by trivial",
        )
        for changed in [
            dict(teacher=None),
            dict(notes="text"),
            dict(prompt="Prove True"),
            dict(phase="unverified"),
            dict(target="by sorry"),
            dict(target="by -- doc\n trivial"),
            dict(target="<think>why</think>"),
        ]:
            with self.assertRaises(ValueError):
                incoming.inspect(dict(row, **changed))
        data = json.dumps(row).encode()
        manifest = {k: "c" * 64 for k in "problems proofs provenance exclusions receipt".split()}
        manifest.update(
            rows=sha256(data).hexdigest(),
            version=1,
            count=1,
            split="train",
            schema="proto-f2/1",
            representation="F2",
        )
        meta = json.dumps(manifest).encode()
        with patch.object(incoming, "APPROVED", {sha256(meta).hexdigest()}):
            self.assertEqual(incoming.load(meta, data), [("whole", row["prompt"], row["target"])])
            with self.assertRaises(ValueError):
                incoming.load(meta, data + b" ")

    def test_window_union(self):
        seen = set()
        data = b"ab" * 8
        self.assertEqual(coverage(data, seen, 4), 7)
        self.assertEqual(coverage(data, seen, 4), 8)
        self.assertEqual(coverage(data[:6], seen, 4), 0)

    def test_reject_resume(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "test.pt"
            torch.save(dict(spec={"representation": "old"}), path)
            path.with_suffix(".sha256").write_text(sha256(path.read_bytes()).hexdigest())
            with self.assertRaisesRegex(ValueError, "trajectory"):
                load(path, {"representation": "F2"}, None, None, None, [])
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "checksum"):
                load(path, {}, None, None, None, [])

    def test_receipts(self):
        plan, cost, pack = map(evidence, ["plan", "cost", "packed"])
        self.assertEqual(estimate(), cost)
        spec = json.loads((REPORT / "gpu.jsonl").read_text().splitlines()[-1])["spec"]
        self.assertEqual(
            spec["source"], sha256((Path(__file__).parent / "rehearse.py").read_bytes()).hexdigest()
        )
        self.assertEqual(spec["init"], "random")
        self.assertEqual(pack["records"], evidence("bpe")["source"])
        self.assertEqual(pack["tokenizer"], evidence("rebuild")["sha"])
        self.assertLessEqual(cost["smoke"], 50_000_000)
        self.assertEqual(sum(plan["dense_predictions"].values()), cost["predictions"])
        self.assertEqual(plan["labels"], evidence("audit")["losses"])
        self.assertEqual(cost["tail"] + cost["predictions"] + 1, pack["dense_positions"])
        self.assertEqual(
            evidence("diversity")["segments_reconstructed"], pack["channels"]["segment"]["records"]
        )
        self.assertEqual(sum(plan["sft_rows"]), pack["supervised_rows"])
        for key, r in evidence("overlap").items():
            c = pack["channels"][key]
            self.assertEqual(r["tokens"], c.get("answer", c["content"]))
            self.assertLessEqual(r["covered"], r["tokens"])

    def test_mask(self):
        c = dict(zip(RESERVED, range(8184, 8192)))
        ids = [c["whole"], 100, c["response"], 4, 5, c["eos"]]
        x, y = supervise([ids], 7, c)
        self.assertEqual(y.tolist(), [[-100, -100, 4, 5, c["eos"], -100, -100]])
        self.assertEqual(int(x[0, -1]), c["pad"])
        for bad in [ids[:-1], ids[1:], ids[:3] + [c["eos"]], ids[:3] + [c["pad"], c["eos"]]]:
            with self.assertRaises(ValueError):
                supervise([bad], 7, c)
        self.assertEqual(sum(map(len, schedule([[i, 0, 10, 5] for i in range(193)]))), 193)


if __name__ == "__main__":
    unittest.main()
