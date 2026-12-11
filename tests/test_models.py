import copy
import random

import pytest
import torch

from lvr import data as D
from lvr.configs import MODEL_CFGS
from lvr.evaluation import parity_check, shuffle_within_task
from lvr.models import GateI, GateII, GateIII, Untied, build, fwd_flops, head_param_count

torch.manual_seed(0)


def batch(n=16, seed=0):
    r = random.Random(seed)
    xs, ys = [], []
    for i in range(n):
        t = D.TASKS[i % 4]
        e = D.GEN[t](r, list(D.DIFFICULTY[t][0])[i % len(D.DIFFICULTY[t][0])])
        xs.append(e.tokens); ys.append(e.label)
    return torch.tensor(xs), torch.tensor(ys)


@pytest.mark.parametrize("name", ["U", "I", "II", "III", "III-Mean"])
def test_param_budget(name):
    m = build(MODEL_CFGS[name])
    assert abs(m.n_params() - 2_000_000) <= 100_000, m.n_params()


def test_teacher_size():
    assert 25e6 <= build(MODEL_CFGS["T"]).n_params() <= 40e6


def test_gate1_weights_shared_and_depth_equivalence():
    m = build(MODEL_CFGS["I"]).eval()
    x, _ = batch()
    n = m.n_params()
    for k in (1, 3, 8):
        a = m.forward_at_depth(x, k)
        b = m.run_schedule(x, torch.full((len(x), 1), k))
        assert torch.allclose(a, b, atol=1e-5)
    assert m.n_params() == n
    # one shared R: perturbing R changes all depths consistently; R is a single Stack
    assert len(list(m.R.blocks)) == 2
    traj, _ = m.trajectory_logits(x, 8)
    for k in (1, 4, 8):                 # trajectory = forced depth (no off-by-one)
        assert torch.allclose(traj[:, k - 1], m.forward_at_depth(x, k), atol=1e-5)


def test_recurrence_is_iterated_same_function():
    m = build(MODEL_CFGS["I"]).eval()
    x, _ = batch()
    z, keep, mask = m.encode(x)
    z2 = m.R(m.R(z, mask), mask)
    ref = m.decode(z2, mask)
    assert torch.allclose(ref, m.forward_at_depth(x, 2), atol=1e-5)


def test_untied_blocks_distinct():
    m = build(MODEL_CFGS["U"])
    b = list(m.core.blocks)
    assert b[0].fc1.weight.data_ptr() != b[1].fc1.weight.data_ptr()
    assert not torch.equal(b[0].fc1.weight, b[1].fc1.weight)


def test_gate2_modules_independent_and_order():
    m = build(MODEL_CFGS["II"]).eval()
    assert m.R[0].blocks[0].fc1.weight.data_ptr() != m.R[1].blocks[0].fc1.weight.data_ptr()
    x, _ = batch()
    a = m.run_schedule(x, torch.tensor([[2, 3]]).expand(len(x), -1))
    z, keep, mask = m.encode(x)
    for _ in range(2):
        z = m.R[0](z, mask)
    for _ in range(3):
        z = m.R[1](z, mask)
    assert torch.allclose(a, m.decode(z, mask), atol=1e-5)


def test_gate3_tree_and_merge_order():
    m = build(MODEL_CFGS["III"]).eval()
    x, _ = batch()
    z, keep, mask = m.encode(x)
    a = m.R[1](z, mask)
    b = m.R[2](m.R[2](z, mask), mask)
    r = m.R[0](m.L(a, b), mask)
    ref = m.decode(r, mask)
    out = m.run_schedule(x, torch.tensor([[1, 1, 2]]).expand(len(x), -1))
    assert torch.allclose(out, ref, atol=1e-5)
    with torch.no_grad():
        m.L.W.weight.normal_()
    assert not torch.allclose(m.L(a, b), m.L(b, a))      # ordered merge


@pytest.mark.parametrize("name", ["I", "II", "III"])
def test_compact_vs_masked_parity(name):
    m = build(MODEL_CFGS[name])
    x, _ = batch(32)
    assert parity_check(m, x, ) < 1e-4


def test_heads_see_only_permitted_state():
    x, _ = batch()
    for name in ("I", "III"):          # heads see z0 = E(x) only: independent of R and D
        m = build(MODEL_CFGS[name]).eval()
        z, keep, _ = m.encode(x)
        h0 = [H(z, keep) for H in m.H]
        m2 = copy.deepcopy(m)
        with torch.no_grad():
            for p in list(m2.R.parameters()) + list(m2.dec.parameters()):
                p.add_(torch.randn_like(p))
        z2, keep2, _ = m2.encode(x)
        for a, H in zip(h0, m2.H):
            assert torch.allclose(a, H(z2, keep2))
    m = build(MODEL_CFGS["II"]).eval()   # head 2 depends on stage-1 output, not on R2
    seen = {}

    def policy(i, logits):
        seen.setdefault(i, []).append(logits)
        return torch.full((len(logits),), 2)
    m.head_logits_and_run(x, policy)
    with torch.no_grad():
        for p in m.R[1].parameters():
            p.add_(1.0)
    m.head_logits_and_run(x, policy)
    assert torch.allclose(seen[1][0], seen[1][1])


def test_padding_mask_invariance():
    """Changing embeddings of PAD tokens must not change outputs."""
    m = build(MODEL_CFGS["U"]).eval()
    x, _ = batch()
    a = m(x)
    with torch.no_grad():
        m.emb.weight[D.PAD].add_(5.0)
    b = m(x)
    # PAD tokens are masked as keys; their own states are never read out
    assert torch.allclose(a, b, atol=1e-4)


def test_exact_expectation_head_gradient():
    """d/d logit_j of sum_k p_k c'_k = p_j (c'_j - E_p[c'])."""
    logits = torch.randn(8, requires_grad=True)
    c = torch.rand(8)
    p = torch.softmax(logits, -1)
    (p * c).sum().backward()
    pd = p.detach()
    assert torch.allclose(logits.grad, pd * (c - (pd * c).sum()), atol=1e-6)


def test_policy_gradient_matches_exact_expectation():
    """Score-function estimator with detached advantage converges to exact gradient."""
    torch.manual_seed(1)
    logits = torch.randn(2, 3, requires_grad=True)   # 2 independent nodes, 3 choices each
    cost = torch.rand(3, 3)                            # J(k1,k2)
    p = torch.softmax(logits, -1)
    exact = (p[0][:, None] * p[1][None, :] * cost).sum()
    g_exact, = torch.autograd.grad(exact, logits)
    n = 200_000
    d = torch.distributions.Categorical(logits=logits.expand(n, 2, 3))
    k = d.sample()
    J = cost[k[:, 0], k[:, 1]]
    b = (p[0][:, None] * p[1][None, :] * cost).sum().detach()
    surrogate = ((J - b).detach() * d.log_prob(k).sum(1)).mean()
    g_mc, = torch.autograd.grad(surrogate, logits)
    assert torch.allclose(g_mc, g_exact, atol=5e-3)


def test_flops_monotone_and_untied():
    m = build(MODEL_CFGS["I"])
    f = fwd_flops(m, torch.tensor([[1], [8]]))
    assert f[1] > f[0]
    u = build(MODEL_CFGS["U"])
    assert fwd_flops(u) > 0


def test_shuffle_preserves_task_distribution():
    tk = torch.tensor([1] * 10 + [2] * 10)
    s = torch.arange(20)[:, None]
    sh = shuffle_within_task(s, tk)
    assert sorted(sh[:10, 0].tolist()) == list(range(10))
    assert sorted(sh[10:, 0].tolist()) == list(range(10, 20))
