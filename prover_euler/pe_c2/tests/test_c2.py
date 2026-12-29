"""Unit tests for the C2 building blocks (CPU). Run: python -m unittest pe_c2.tests.test_c2"""
import math, unittest
import numpy as np
import torch
import torch.nn as nn
from pe_c2 import encode, grpo, disagree, hindsight, depth, value_head


class Tiny(nn.Module):
    def __init__(self, V=16, d=8):
        super().__init__(); self.e = nn.Embedding(V, d); self.o = nn.Linear(d, V)
    def forward(self, ids):
        return self.o(torch.tanh(self.e(ids)))


class TestEncode(unittest.TestCase):
    def test_prep_semantics(self):
        vocab = {c: i + 4 for i, c in enumerate("abc⊢ \n")}
        tb = encode.lut(vocab)
        w = encode.encode_pair(["a b", "c"], "  ab  ", tb)
        self.assertEqual(len(w), 1)
        ids, p = w[0]
        self.assertEqual(ids[p - 1], encode.SEP); self.assertEqual(ids[-1], encode.EOS)
        self.assertEqual(p, len("a b\nc") + 1)
        long = encode.encode_pair(["a"], "a" * 400, tb)
        self.assertEqual(len(long), 3)
        self.assertNotEqual(long[0][0][-1], encode.EOS); self.assertEqual(long[-1][0][-1], encode.EOS)
        g = encode.encode_pair(["b" * 1500], "a", tb)[0]
        self.assertEqual(g[1], encode.GOAL + 1)
        self.assertEqual(encode.encode_pair(["x"], "a", tb)[0][0][0], encode.UNK)


class TestGRPO(unittest.TestCase):
    def test_advantages(self):
        a = grpo.group_advantages([1, 0, 0, 1])
        self.assertAlmostEqual(float(a.sum()), 0.0, places=5); self.assertGreater(float(a[0]), 0)
        self.assertTrue(torch.equal(grpo.group_advantages([1, 1, 1]), torch.zeros(3)))

    def test_update_direction_and_kl(self):
        torch.manual_seed(0)
        m = Tiny(); ref = Tiny(); ref.load_state_dict(m.state_dict())
        ids, tgt = grpo.batch_windows([(np.array([5, 6, 1, 7, 2]), 3), (np.array([5, 6, 1, 8, 2]), 3)])
        with torch.no_grad():
            old, mask = grpo.token_logprobs(m, ids, tgt); r, _ = grpo.token_logprobs(ref, ids, tgt)
        adv = grpo.group_advantages([1, 0])
        opt = torch.optim.SGD(m.parameters(), lr=0.5)
        for _ in range(5):
            new, _ = grpo.token_logprobs(m, ids, tgt)
            loss, st = grpo.grpo_loss(new, old, r, adv, mask, kl_coef=0.0)
            opt.zero_grad(); loss.backward(); opt.step()
        with torch.no_grad():
            after, _ = grpo.token_logprobs(m, ids, tgt)
        s = lambda x: (x * mask).sum(1)
        self.assertGreater(float(s(after)[0] - s(old)[0]), 0)    # rewarded sequence more likely
        self.assertLess(float(s(after)[1] - s(old)[1]), 0)       # unrewarded sequence less likely
        _, st0 = grpo.grpo_loss(old, old, old, adv, mask)
        self.assertAlmostEqual(st0["kl"], 0.0, places=6)

    def test_clip(self):
        mask = torch.ones(1, 2, dtype=torch.bool)
        new = torch.tensor([[0.0, 0.0]], requires_grad=True); old = torch.tensor([[-1.0, -1.0]])
        loss, st = grpo.grpo_loss(new, old, new.detach(), torch.tensor([1.0]), mask, clip=0.2, kl_coef=0.0)
        loss.backward()
        self.assertEqual(st["clipfrac"], 1.0); self.assertEqual(float(new.grad.abs().sum()), 0.0)


class TestDisagree(unittest.TestCase):
    def test_ranking(self):
        c = [("t1", -0.1, "proof"), ("t2", -3.0, "open"), ("t3", -5.0, "fail")]
        d = disagree.disagreement(c)
        self.assertEqual(d[0], 0.0); self.assertEqual(d[1], 0.0); self.assertLess(d[2], 0.1)
        c2 = [("t1", -0.1, "fail"), ("t2", -3.0, "open"), ("t3", -5.0, "proof")]
        d2 = disagree.disagreement(c2)
        self.assertEqual(d2[0], 1.0); self.assertEqual(d2[2], 1.0)
        self.assertEqual(disagree.weights(c2, alpha=2.0), [3.0, 1.0, 3.0])


class TestHindsight(unittest.TestCase):
    def test_extract(self):
        steps = [
            (["x : ℕ\n⊢ x + 0 = x ∧ 0 + x = x"], "constructor"),
            (["x : ℕ\n⊢ x + 0 = x", "x : ℕ\n⊢ 0 + x = x"], "simp"),
            (["x : ℕ\n⊢ 0 + x = x"], "induction x"),
            (["⊢ 0 + 0 = 0", "n : ℕ\nih : 0 + n = n\n⊢ 0 + (n + 1) = n + 1"], "rfl"),
            (["n : ℕ\nih : 0 + n = n\n⊢ 0 + (n + 1) = n + 1"], "omega"),
        ]
        out = hindsight.extract(steps)
        tg = [o["tactic"] for o in out]
        self.assertEqual(tg, ["have h : 0 + x = x"])             # 3-step subproof; x + 0 = x closed in 1 step
        self.assertTrue(all(len(t) <= hindsight.CAP for t in tg))
        self.assertFalse(any("n + 1" in t for t in tg))          # uses child-local n, ih: rejected
        self.assertEqual(hindsight.extract(steps, lean_check=lambda g, t: False), [])


class TestDepth(unittest.TestCase):
    def test_pairs_and_context(self):
        self.assertEqual(depth.distill_pairs(["g"], "simp  [a]", ["simp [a]", "rfl"]), [])
        self.assertEqual(len(depth.distill_pairs(["g"], "omega", ["simp", "rfl"])), 1)
        class M(nn.Module):
            r_now = 3
        m = M(); m.eval()
        with depth.at_depth(m, 6):
            self.assertTrue(m.training); self.assertEqual(m.r_now, 6)
        self.assertFalse(m.training); self.assertEqual(m.r_now, 3)
        with self.assertRaises(AssertionError):
            with depth.at_depth(m, 12):
                pass


class TestValueHead(unittest.TestCase):
    def test_fit_and_calibration(self):
        torch.manual_seed(0)
        h = torch.randn(256, 6, 8); y = (h[:, :3, 0].mean(1) > 0).float()
        vh = value_head.ValueHead(8); opt = torch.optim.Adam(vh.parameters(), lr=0.05)
        gl = torch.full((256,), 3)
        for _ in range(200):
            l = value_head.loss(vh(h, gl), y); opt.zero_grad(); l.backward(); opt.step()
        p = torch.sigmoid(vh(h, gl)).tolist()
        self.assertLess(value_head.brier(p, y.tolist()), 0.1)
        self.assertLess(value_head.ece(p, y.tolist()), 0.1)
        self.assertEqual(value_head.ece([0.25] * 4, [0, 0, 0, 1]), 0.0)
        self.assertAlmostEqual(value_head.brier([1.0, 0.0], [1, 0]), 0.0)
        self.assertLess(value_head.priority(-1.0, 0.1, 1.0), value_head.priority(-1.0, 0.9, 1.0))


if __name__ == "__main__":
    unittest.main()
