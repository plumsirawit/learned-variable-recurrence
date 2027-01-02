"""Stage 0 CPU-only unit tests for Programme I (Pillar 1 + Stage 0 Harnesses).

Covers all mandatory Stage 0 Pillar 1 checks:
  1. 1-step likelihood identity: log P_local(tau) == log P_persistent(tau) at T = 1
     (both forward value and exact gradients w.r.t. prior logits and tactic log-probs,
      and full end-to-end DiscreteStrategyMixturePolicy module).
  2. Exact probability normalization of P_local and P_persistent on a finite toy space.
  3. Cross-step 128-d GRU memory m_t strict causality (no future-step or sibling leakage),
     reset behavior, and zero-init base-decoder equivalence.
  4. Immutable branch-memory isolation across arbitrary sibling expansion orders (DFS L->R,
     DFS R->L, BFS, random permutations -> bitwise-identical m_t tensors), parent restoration
     on backtracking, attempt reset, rejection isolation, and freeze/reset/exchange interventions.
  5. Explicit-history control target preservation, budget adherence, and causality.
  6. Stage 0 harness checks: driver v2 SHA enforcement, Lean 4.37 sorry-backtick normalization,
     v0.6.1 structural classifiers & exclusion filters, Pillar 2 repeatability aggregation,
     and Pillar 3 lemma oracle funnel aggregation.
"""
from __future__ import annotations

import itertools
import math
import random
from pathlib import Path

import pytest
import torch

from programme_i.branch_search import BranchMemoryManager
from programme_i.census_replay import (
    ExclusionFilter,
    aggregate_census,
    detect_focus_change,
    is_compound_tactic,
    is_shortened_head,
    summarize_proof_steps,
)
from programme_i.driver_v2 import (
    EXPECTED_DRIVER_V2_SHA256_PREFIX,
    classify_lean_error,
    has_forbidden_tactic,
    normalize_lean437_sorry_output,
    verify_driver_v2_file,
)
from programme_i.explicit_history import AcceptedStepRecord, format_control_input
from programme_i.memory import FEEDBACK_DIM, CrossStepMemory, PersistentMemoryPolicy, StepFeedback
from programme_i.persistence import (
    EOS,
    PAD,
    SEP,
    DeterministicRootControlPolicy,
    DiscreteStrategyMixturePolicy,
    local_trajectory_log_prob,
    persistent_trajectory_log_prob,
)
from programme_i.pillar2_reversals import (
    CandidateSlateEntry,
    ContinuationTrial,
    RootSlateResult,
    aggregate_reversal_pilot,
    find_reversals_for_root,
)
from programme_i.pillar3_lemma_oracle import (
    LemmaOracleCaseResult,
    aggregate_lemma_funnel,
    extract_lemma_statement,
    lemma_is_used_in_continuation,
)


def _simple_encode(text: str, vocab_size: int = 64, max_len: int = 32) -> torch.Tensor:
    ids = [4 + (ord(ch) % (vocab_size - 4)) for ch in text[:max_len]]
    if not ids:
        ids = [4]
    return torch.tensor(ids, dtype=torch.long)


def _encode_step(state: str, tactic: str, vocab_size: int = 64) -> tuple[list[int], list[int]]:
    s_ids = [4 + (ord(ch) % (vocab_size - 4)) for ch in state]
    t_ids = [4 + (ord(ch) % (vocab_size - 4)) for ch in tactic] + [EOS]
    seq = s_ids + [SEP] + t_ids
    tgt = [-100] * (len(s_ids)) + t_ids + [-100]  # predict seq[i+1] at position i for tactic+EOS
    # Align: position p-1 predicts seq[p] = first tactic token; last pos has -100
    p = len(s_ids) + 1
    tgt = [-100] * len(seq)
    for idx in range(p - 1, len(seq) - 1):
        tgt[idx] = seq[idx + 1]
    return seq, tgt


def _pack_trajectories(trajs: list[list[tuple[str, str]]], vocab_size: int = 64):
    B = len(trajs)
    T = max(len(tr) for tr in trajs)
    encoded = [[_encode_step(s, t, vocab_size) for s, t in tr] for tr in trajs]
    L = max(len(seq) for tr in encoded for seq, _ in tr)
    step_ids = torch.full((B, T, L), PAD, dtype=torch.long)
    step_tgt = torch.full((B, T, L), -100, dtype=torch.long)
    step_keep = torch.zeros((B, T, L), dtype=torch.bool)
    step_mask = torch.zeros((B, T), dtype=torch.bool)
    root_max = max(len(tr[0][0]) for tr in trajs)
    root_ids = torch.full((B, root_max), PAD, dtype=torch.long)
    for b, tr in enumerate(trajs):
        r0 = [4 + (ord(ch) % (vocab_size - 4)) for ch in tr[0][0]]
        root_ids[b, : len(r0)] = torch.tensor(r0, dtype=torch.long)
        for t, (seq, tgt) in enumerate(encoded[b]):
            step_ids[b, t, : len(seq)] = torch.tensor(seq, dtype=torch.long)
            step_tgt[b, t, : len(tgt)] = torch.tensor(tgt, dtype=torch.long)
            step_keep[b, t, : len(seq)] = True
            step_mask[b, t] = True
    return root_ids, step_ids, step_tgt, step_mask, step_keep


# ==============================================================================
# 1. Pillar 1 — Discrete Persistence (I3) Unit Checks
# ==============================================================================

def test_t1_likelihood_and_gradient_identity_exact():
    """Mandatory Stage 0 check: P_local == P_persistent identically at T = 1 (values + gradients)."""
    torch.manual_seed(42)
    B, K = 7, 8
    logits_w = torch.randn(B, K, dtype=torch.float64, requires_grad=True)
    step_lp = -torch.rand(B, 1, K, dtype=torch.float64) * 5.0
    step_lp.requires_grad_(True)

    log_w = torch.log_softmax(logits_w, dim=-1)
    ll_loc = local_trajectory_log_prob(log_w, step_lp)
    ll_per = persistent_trajectory_log_prob(log_w, step_lp)
    assert torch.allclose(ll_loc, ll_per, atol=1e-12, rtol=1e-12)

    g_w_loc, g_p_loc = torch.autograd.grad(ll_loc.sum(), (logits_w, step_lp), retain_graph=True)
    g_w_per, g_p_per = torch.autograd.grad(ll_per.sum(), (logits_w, step_lp))
    assert torch.allclose(g_w_loc, g_w_per, atol=1e-12, rtol=1e-12)
    assert torch.allclose(g_p_loc, g_p_per, atol=1e-12, rtol=1e-12)


def test_t1_likelihood_identity_end_to_end_model():
    """End-to-end DiscreteStrategyMixturePolicy must give identical NLL & grads at T = 1."""
    torch.manual_seed(7)
    pol = DiscreteStrategyMixturePolicy(vocab_size=64, num_codes=8, d=32, n_layers=2, n_heads=4, ffn=64, maxlen=128)
    pol.eval()
    trajs = [
        [("⊢ a + 0 = a", "simp")],
        [("x : Nat\n⊢ x = x", "rfl")],
        [("h : P\n⊢ P", "exact h")],
    ]
    root_ids, step_ids, step_tgt, step_mask, step_keep = _pack_trajectories(trajs)
    nll_loc, lp_loc = pol.trajectory_nll(root_ids, step_ids, step_tgt, step_mask, step_keep, objective="local")
    nll_per, lp_per = pol.trajectory_nll(root_ids, step_ids, step_tgt, step_mask, step_keep, objective="persistent")
    assert torch.allclose(lp_loc, lp_per, atol=1e-6)
    assert torch.allclose(nll_loc, nll_per, atol=1e-6)

    # Also verify masked T=1 inside a padded T=3 batch
    trajs_mixed = [
        [("⊢ a = a", "rfl")],
        [("⊢ a + b = b + a", "induction a"), ("⊢ 0 + b = b + 0", "simp"), ("⊢ succ n + b = b + succ n", "omega")],
    ]
    r2, s2, t2, m2, k2 = _pack_trajectories(trajs_mixed)
    _, lp_loc2 = pol.trajectory_nll(r2, s2, t2, m2, k2, objective="local")
    _, lp_per2 = pol.trajectory_nll(r2, s2, t2, m2, k2, objective="persistent")
    assert torch.allclose(lp_loc2[0], lp_per2[0], atol=1e-6)  # T=1 trajectory still identical!


def test_multistep_mixture_normalization_and_divergence():
    """On a finite 2-step space, both P_local and P_persistent sum to 1, yet differ on individual paths."""
    torch.manual_seed(11)
    K = 8
    A = 3  # 3 possible actions per step
    log_w = torch.log_softmax(torch.randn(K, dtype=torch.float64), dim=-1)
    # step 0 and step 1 action log-probs per code: shape (2, A, K)
    log_pi = torch.log_softmax(torch.randn(2, A, K, dtype=torch.float64), dim=1)

    p_loc_sum = 0.0
    p_per_sum = 0.0
    max_diff = 0.0
    for a0 in range(A):
        for a1 in range(A):
            step_lp = torch.stack([log_pi[0, a0], log_pi[1, a1]], dim=0)  # (2, K)
            ll_loc = local_trajectory_log_prob(log_w, step_lp).item()
            ll_per = persistent_trajectory_log_prob(log_w, step_lp).item()
            p_loc_sum += math.exp(ll_loc)
            p_per_sum += math.exp(ll_per)
            max_diff = max(max_diff, abs(ll_loc - ll_per))

    assert abs(p_loc_sum - 1.0) < 1e-12
    assert abs(p_per_sum - 1.0) < 1e-12
    assert max_diff > 1e-3, "Local and persistent should differ on T >= 2 with non-degenerate codes"


def test_prior_modes_and_root_control():
    """Check learned vs uniform vs permuted prior interventions and deterministic root control."""
    torch.manual_seed(3)
    pol = DiscreteStrategyMixturePolicy(vocab_size=64, num_codes=8, d=32, n_layers=2, n_heads=4, ffn=64, maxlen=128).eval()
    r = torch.tensor([[5, 6, 7, PAD], [9, 10, 11, 12]])
    lw_learned = pol.root_log_prior(r, mode="learned")
    lw_unif = pol.root_log_prior(r, mode="uniform")
    lw_perm = pol.root_log_prior(r, mode="permuted", perm=torch.tensor([1, 0]))
    assert torch.allclose(lw_unif, torch.full_like(lw_unif, -math.log(8)))
    assert torch.equal(lw_perm[0], lw_learned[1])
    assert torch.equal(lw_perm[1], lw_learned[0])

    ctrl = DeterministicRootControlPolicy(vocab_size=64, d=32, n_layers=2, n_heads=4, ffn=64, maxlen=128).eval()
    trajs = [[("⊢ x = x", "rfl"), ("⊢ y = y", "rfl")]]
    r0, s0, t0, m0, k0 = _pack_trajectories(trajs)
    nll, lp = ctrl.trajectory_nll(r0, s0, t0, m0, k0)
    assert torch.isfinite(nll) and lp.shape == (1,)


# ==============================================================================
# 2. Pillar 1 — 128-d GRU Cross-Step Memory & Strict Causality
# ==============================================================================

def test_cross_step_memory_causality_and_zero_init():
    """m_t must depend ONLY on past/current observations (x_{<=t}, a_{<t}, f_{<t}), never future ones."""
    torch.manual_seed(19)
    pol = PersistentMemoryPolicy(vocab_size=64, d=32, n_layers=2, n_heads=4, ffn=64, mem_dim=128, maxlen=128).eval()
    B, T, Ls, La = 2, 4, 10, 6
    s_seq = torch.randint(4, 60, (B, T, Ls))
    a_seq = torch.randint(4, 60, (B, T, La))
    f_seq = torch.randn(B, T, FEEDBACK_DIM)

    mems_orig = pol.memory.unroll_prefix(s_seq, a_seq, f_seq)
    assert mems_orig.shape == (B, T, 128)

    # Zero-init conditioning check: before training, conditioning vector is identically zero
    assert torch.equal(pol.memory.conditioning(mems_orig), torch.zeros(B, T, 32))

    # Perturb everything from step t_cut onward (a_{>=t_cut}, f_{>=t_cut}, s_{>t_cut})
    for t_cut in range(T):
        s_pert = s_seq.clone()
        a_pert = a_seq.clone()
        f_pert = f_seq.clone()
        if t_cut + 1 < T:
            s_pert[:, t_cut + 1 :] = torch.randint(4, 60, s_pert[:, t_cut + 1 :].shape)
        a_pert[:, t_cut:] = torch.randint(4, 60, a_pert[:, t_cut:].shape)
        f_pert[:, t_cut:] = torch.randn_like(f_pert[:, t_cut:])
        mems_pert = pol.memory.unroll_prefix(s_pert, a_pert, f_pert)
        # m_0 .. m_{t_cut} MUST be bitwise identical!
        assert torch.equal(mems_orig[:, : t_cut + 1], mems_pert[:, : t_cut + 1])

    # Reset mask check: resetting at t=2 must equal init_memory(s[:, 2])
    rmask = torch.zeros(B, T, dtype=torch.bool)
    rmask[:, 2] = True
    mems_rst = pol.memory.unroll_prefix(s_seq, a_seq, f_seq, reset_mask=rmask)
    assert torch.equal(mems_rst[:, 2], pol.memory.init_memory(s_seq[:, 2]))


# ==============================================================================
# 3. Pillar 1 — Branch-Memory Isolation Across Sibling Expansion Orders & Resets
# ==============================================================================

def _build_synthetic_tree_in_order(mgr: BranchMemoryManager, order: list[str]) -> dict[str, torch.Tensor]:
    """Expand a 3-level synthetic branching tree with siblings expanded in `order`.

    Tree structure:
      root (S0)
        ├── A: (t_A -> S_A)
        │    ├── A1: (t_A1 -> S_A1)
        │    └── A2: (t_A2 -> S_A2)
        ├── B: (t_B -> S_B)
        │    ├── B1: (t_B1 -> S_B1)
        │    └── B2: (t_B2 -> S_B2)
        └── C: (t_C -> S_C)
    """
    transitions = {
        "A": ("root", "generalize h", "n : Nat\n⊢ P_A n", StepFeedback(True, 1, 1, False, False)),
        "B": ("root", "induction n", "n : Nat\n⊢ P_B0\n⊢ P_Bs", StepFeedback(True, 1, 2, True, False)),
        "C": ("root", "cases n", "⊢ P_C", StepFeedback(True, 1, 1, False, False)),
        "A1": ("A", "induction n", "⊢ P_A1", StepFeedback(True, 1, 2, True, False)),
        "A2": ("A", "simp [rev]", "⊢ P_A2", StepFeedback(True, 1, 1, False, False)),
        "B1": ("B", "simp", "⊢ P_Bs", StepFeedback(True, 2, 1, True, False)),
        "B2": ("B", "omega", "⊢ P_B2", StepFeedback(True, 2, 1, False, False)),
    }
    root = mgr.init_root("xs : List Nat\n⊢ rev_acc xs [] = rev xs")
    nodes = {"root": root}
    # Record a rejection at root in the middle of expansions to test rejection isolation
    for idx, key in enumerate(order):
        p_key, tac, nxt, fb = transitions[key]
        parent = mgr.get_node(nodes[p_key].node_id)
        if idx == 2:
            mgr.record_rejection(parent.node_id, "bad_tactic", "tactic_failed")
        child = mgr.expand_accepted_child(parent, tac, nxt, fb, check_dedup=False)
        assert child is not None
        nodes[key] = child
    return {k: n.memory for k, n in nodes.items() if n.memory is not None}


def test_branch_memory_isolation_across_sibling_orders_and_backtracking():
    """Mandatory Stage 0 check: sibling expansion order must yield bitwise-identical branch memories."""
    torch.manual_seed(123)
    mem_mod = CrossStepMemory(vocab_size=64, d_state=32, d_action=16, d_feedback=8, mem_dim=128, d_decoder=32).eval()
    mgr = BranchMemoryManager(
        memory_module=mem_mod,
        encode_state=lambda s: _simple_encode(s, 64, 32),
        encode_action=lambda a: _simple_encode(a, 64, 16),
    )

    # Valid topological orders with different DFS / BFS / interleaved sibling orders
    orders = [
        ["A", "A1", "A2", "B", "B1", "B2", "C"],  # DFS left-to-right
        ["C", "B", "B2", "B1", "A", "A2", "A1"],  # DFS right-to-left
        ["A", "B", "C", "A1", "B1", "A2", "B2"],  # BFS interleaved
        ["B", "A", "B2", "C", "A2", "B1", "A1"],  # Mixed arbitrary order
    ]
    ref_mems = _build_synthetic_tree_in_order(mgr, orders[0])
    for ord_i in orders[1:]:
        mems_i = _build_synthetic_tree_in_order(mgr, ord_i)
        assert set(mems_i.keys()) == set(ref_mems.keys())
        for k in ref_mems:
            assert torch.equal(ref_mems[k], mems_i[k]), f"Memory diverged at node {k} for order {ord_i}"

    # Verify distinct paths actually produced distinct memories (non-triviality)
    assert not torch.equal(ref_mems["A"], ref_mems["B"])
    assert not torch.equal(ref_mems["A1"], ref_mems["A2"])
    assert not torch.equal(ref_mems["root"], ref_mems["A"])


def test_backtrack_reset_freeze_exchange_and_rejection_isolation():
    """Verify parent immutability on backtrack, attempt reset, rejection isolation, and interventions."""
    torch.manual_seed(99)
    mem_mod = CrossStepMemory(vocab_size=64, d_state=32, d_action=16, d_feedback=8, mem_dim=128, d_decoder=32).eval()
    mgr = BranchMemoryManager(
        memory_module=mem_mod,
        encode_state=lambda s: _simple_encode(s, 64, 32),
        encode_action=lambda a: _simple_encode(a, 64, 16),
    )

    root = mgr.init_root("⊢ x + 0 = x")
    m0_copy = root.memory.clone()
    mgr.record_rejection(root.node_id, "linarith", "tactic_failed")
    assert torch.equal(mgr.get_node(root.node_id).memory, m0_copy)
    assert len(mgr.get_rejections(root.node_id)) == 1

    c1 = mgr.expand_accepted_child(root, "induction x", "⊢ 0 + 0 = 0", StepFeedback(True, 1, 2, True, False))
    assert c1 is not None
    # Parent memory untouched after expanding child
    assert torch.equal(mgr.get_node(root.node_id).memory, m0_copy)

    # Reset intervention to root / zero
    c1_rst = mgr.with_reset_memory(c1, reset_to="root")
    assert torch.equal(c1_rst.memory, m0_copy)
    c1_zero = mgr.with_reset_memory(c1, reset_to="zero")
    assert torch.equal(c1_zero.memory, torch.zeros_like(c1.memory))

    # Freeze intervention: child of frozen node preserves exact memory (including via get_node lookup)
    c1_frz = mgr.with_frozen_memory(c1, frozen=True)
    assert mgr.get_node(c1.node_id).memory_frozen is True
    c2 = mgr.expand_accepted_child(mgr.get_node(c1.node_id), "simp", "⊢ True", StepFeedback(True, 2, 1, False, False))
    assert c2 is not None and torch.equal(c2.memory, c1.memory)

    # Exchange intervention: swap memory without mutating originals
    c_other = mgr.expand_accepted_child(root, "simp", "⊢ 0 = 0", StepFeedback(True, 1, 1, False, False))
    assert c_other is not None
    c1_swapped = mgr.with_exchanged_memory(c1, c_other)
    assert torch.equal(c1_swapped.memory, c_other.memory)
    assert not torch.equal(c1.memory, c_other.memory)

    # Attempt reset: fresh root on same problem gives bitwise-identical m0 and empty rejections
    root2 = mgr.init_root("⊢ x + 0 = x")
    assert torch.equal(root2.memory, m0_copy)
    assert mgr.get_rejections(root2.node_id) == ()
    assert mgr.duplicate_pruned == 0


# ==============================================================================
# 4. Pillar 1 — Cheap Explicit-History Control
# ==============================================================================

def test_explicit_history_control_budget_and_target_preservation():
    """Explicit-history control must respect goal_max and preserve the current `⊢` target."""
    root = "xs : List Nat\nacc : List Nat\n⊢ rev_acc xs acc = rev xs ++ acc"
    cur = "x : Nat\nxs : List Nat\nih : ∀ acc, rev_acc xs acc = rev xs ++ acc\n⊢ rev_acc xs (x :: acc) = rev (x :: xs) ++ acc"
    hist = [
        AcceptedStepRecord("induction xs generalizing acc", StepFeedback(True, 1, 2, True, False)),
        AcceptedStepRecord("simp [rev_acc, rev]", StepFeedback(True, 2, 1, True, False)),
    ]
    out_hist = format_control_input(root, cur, hist, mode="explicit_history", goal_max=1200)
    assert len(out_hist) <= 1200
    assert "⊢ rev_acc xs (x :: acc) = rev (x :: xs) ++ acc" in out_hist
    assert "[HIST]" in out_hist and "induction xs generalizing acc" in out_hist
    assert "[ROOT]" in out_hist

    # Tight budget: must still preserve current target and stay <= goal_max
    tight = format_control_input(root, cur, hist, mode="explicit_history", goal_max=90)
    assert len(tight) <= 90
    assert "⊢ rev_acc xs (x :: acc) = rev (x :: xs) ++ acc" in tight

    out_state = format_control_input(root, cur, hist, mode="state_only", goal_max=1200)
    assert "[HIST]" not in out_state and "[ROOT]" not in out_state
    out_root = format_control_input(root, cur, hist, mode="root_plus_state", goal_max=1200)
    assert "[ROOT]" in out_root and "[HIST]" not in out_root


# ==============================================================================
# 5. Stage 0 Harnesses — Driver v2, Census, Reversals, Lemma Oracle Funnel
# ==============================================================================

def test_driver_v2_sha_guard_and_lean437_shims(tmp_path: Path):
    """Driver v2 guard must reject missing or non-v2 files; sorry normalization must handle Lean 4.37."""
    missing = tmp_path / "missing.lean"
    with pytest.raises(FileNotFoundError):
        verify_driver_v2_file(missing)

    wrong = tmp_path / "driver_v1.lean"
    wrong.write_text("-- not driver v2\n", encoding="utf-8")
    with pytest.raises(ValueError, match=EXPECTED_DRIVER_V2_SHA256_PREFIX):
        verify_driver_v2_file(wrong)

    assert normalize_lean437_sorry_output("declaration uses `sorry`") == "declaration uses 'sorry'"
    assert has_forbidden_tactic("exact sorry")
    assert has_forbidden_tactic("native_decide")
    assert not has_forbidden_tactic("simp [Nat.add_comm]")
    assert classify_lean_error("E", "expected token") == "parse_error"
    assert classify_lean_error("E", "tactic 'simp' failed") == "exec_error"
    assert classify_lean_error(None, "") == "infra_fault"


def test_census_classifiers_and_exclusion_filter():
    """Verify shortened-head, compound-tactic, focus-change detection and §7 exclusions."""
    assert is_shortened_head("have h1 : x > 0 := by omega", "x : Nat\nh1 : x > 0\n⊢ x + 1 > 1")
    assert not is_shortened_head("have h1 : x > 0 := by omega", "x : Nat\n⊢ x > 0")
    assert is_compound_tactic("induction n <;> simp")
    assert is_compound_tactic("simp; omega")
    assert not is_compound_tactic("simp [Nat.add_comm]")
    assert detect_focus_change("⊢ P ∧ Q", "⊢ P\n⊢ Q")

    ef = ExclusionFilter(
        excluded_families=frozenset({"robert_panel256_fam1"}),
        excluded_decl_hashes=frozenset({"deadbeef"}),
        exclude_certs=True,
    )
    assert ef.is_eligible("goedel_v2", "fam_ok") == (True, "ok")
    assert ef.is_eligible("nemotron_cc_by_sa", "fam_ok")[0] is False
    assert ef.is_eligible("computational_certs", "fam_ok")[0] is False
    assert ef.is_eligible("numina", "fam_ok", numina_holdout=True)[0] is False
    assert ef.is_eligible("mathlib", "robert_panel256_fam1")[0] is False
    assert ef.is_eligible("mathlib", "fam_ok", decl_sha256="deadbeef")[0] is False

    s1 = summarize_proof_steps(
        "goedel_v2",
        "fam_a",
        [
            {"tactic": "have h : x = x := rfl", "state_before": "⊢ P", "state_after": "h : x = x\n⊢ P"},
            {"tactic": "intro a", "state_before": "⊢ A → B", "state_after": "a : A\n⊢ B"},
            {"tactic": "cases a", "state_before": "a : A\n⊢ B", "state_after": "⊢ B1\n⊢ B2"},
            {"tactic": "simp; omega", "state_before": "⊢ B1\n⊢ B2", "state_after": ""},
        ],
        cold_replayed=True,
        cold_verified=True,
    )
    agg = aggregate_census([s1])
    assert agg["ge4_independent_families"] == 1
    assert agg["ge4_cold_verified_families"] == 1
    assert agg["shortened_head_proof_rate"] == 1.0
    assert agg["compound_tactic_proof_rate"] == 1.0


def test_pillar2_reversal_repeatability_and_infra_exclusion():
    """Verify repeatable vs noisy reversals and strict exclusion of infra-faulted roots."""
    # Root 1: rank 0 exhausts on both seeds; rank 2 solves on both seeds -> repeatable reversal
    r1 = RootSlateResult(
        root_id="r1",
        family_id="f1",
        candidates=(
            CandidateSlateEntry(0, -0.5, 0.7, True, "budget_exhausted", 0.1, (
                ContinuationTrial(101, "budget_exhausted", 16, 1.0, False),
                ContinuationTrial(102, "budget_exhausted", 16, 1.0, False),
            )),
            CandidateSlateEntry(1, -0.8, 0.5, False, "exec_error", 0.1, ()),
            CandidateSlateEntry(2, -1.2, 0.3, True, "budget_exhausted", 0.1, (
                ContinuationTrial(101, "verified", 6, 0.5, True),
                ContinuationTrial(102, "verified", 8, 0.6, True),
            )),
        ),
    )
    # Root 2: reverses on seed 101 only (not repeatable)
    r2 = RootSlateResult(
        root_id="r2",
        family_id="f2",
        candidates=(
            CandidateSlateEntry(0, -0.4, 0.8, True, "budget_exhausted", 0.1, (
                ContinuationTrial(101, "budget_exhausted", 16, 1.0, False),
                ContinuationTrial(102, "verified", 5, 0.4, True),
            )),
            CandidateSlateEntry(1, -1.1, 0.2, True, "budget_exhausted", 0.1, (
                ContinuationTrial(101, "verified", 4, 0.3, True),
                ContinuationTrial(102, "budget_exhausted", 16, 1.0, False),
            )),
        ),
    )
    # Root 3: infra fault -> excluded from clean counts
    r3 = RootSlateResult(
        root_id="r3",
        family_id="f3",
        candidates=(
            CandidateSlateEntry(0, -0.3, 0.6, True, "infra_fault", 0.2, ()),
        ),
    )

    info1 = find_reversals_for_root(r1)
    assert info1["repeatable_pairs"] == [(0, 2)]
    info2 = find_reversals_for_root(r2)
    assert info2["any_seed_reversal"] is True and info2["has_repeatable_reversal"] is False

    agg = aggregate_reversal_pilot([r1, r2, r3])
    assert agg["roots_total"] == 3
    assert agg["roots_excluded_infra"] == 1
    assert agg["roots_clean"] == 2
    assert agg["roots_with_any_seed_reversal"] == 2
    assert agg["roots_with_repeatable_reversal"] == 1
    assert agg["repeatable_reversal_root_rate"] == 0.5
    assert agg["reversal_persistence_rate"] == 0.5


def test_pillar3_lemma_oracle_funnel_accounting():
    """Verify lemma extraction, usage check, and paired oracle ladder aggregation."""
    parsed = extract_lemma_statement("have h_aux : a + b = b + a := by")
    assert parsed == ("have", "h_aux", "a + b = b + a")
    assert lemma_is_used_in_continuation("h_aux", ["rw [h_aux]", "omega"])
    assert not lemma_is_used_in_continuation("h_aux", ["rw [h_aux2]", "omega"])

    rows = [
        LemmaOracleCaseResult("c1", "f1", "reference_replay", True, 1, 1, 1, 1, 1, True, 4, 0, 0.5),
        LemmaOracleCaseResult("c1", "f1", "ordinary_search", False, 0, 0, 0, 0, 0, False, 16, 0, 1.0),
        LemmaOracleCaseResult("c1", "f1", "model_self_proposal", False, 2, 1, 1, 1, 0, False, 16, 0, 1.1),
        LemmaOracleCaseResult("c1", "f1", "oracle_statement", True, 1, 1, 1, 1, 1, True, 10, 1, 0.8),
        LemmaOracleCaseResult("c1", "f1", "oracle_proved_lemma", True, 1, 1, 1, 1, 1, True, 4, 2, 0.4),
    ]
    agg = aggregate_lemma_funnel(rows)
    assert agg["by_arm"]["reference_replay"]["cold_verified_rate"] == 1.0
    assert agg["by_arm"]["oracle_proved_lemma"]["oracle_supplied_steps"] == 2
    assert agg["paired_vs_ordinary"]["oracle_statement"]["gained"] == 1
    assert agg["paired_vs_ordinary"]["oracle_statement"]["delta_pp"] == 100.0
    assert agg["paired_vs_ordinary"]["model_self_proposal"]["delta_pp"] == 0.0


def test_exclusion_filter_v1_schema_ingestion(tmp_path: Path):
    """Verify ExclusionFilter parses lvr_panel_exclusions_sha256_v1 pools & union hashes accurately."""
    import json
    from programme_i.census_replay import derive_family_key_hashes, norm_sha256

    sample = {
        "schema": "lvr_panel_exclusions_sha256_v1",
        "pools": {
            "panel_256": {
                "n_rows": 1,
                "decl_sha256": [norm_sha256("Foo.Bar.secret_thm")],
                "rel_sha256": [norm_sha256("Mathlib/Algebra/Secret.lean")],
                "rel_decl_sha256": [norm_sha256("Mathlib/Algebra/Secret.lean::Foo.Bar.secret_thm")],
                "family_sha256": [norm_sha256("Mathlib/Algebra")],
            }
        },
        "union_panel512_fresh512": {
            "n_rows": 1,
            "decl_sha256": [norm_sha256("Other.fresh_thm")],
            "rel_sha256": [],
            "rel_decl_sha256": [],
            "family_sha256": [],
        },
    }
    p = tmp_path / "excl.json"
    p.write_text(json.dumps(sample), encoding="utf-8")
    ef = ExclusionFilter.from_json_files([p], exclude_certs=True)

    assert ef.is_eligible("mathlib", "ok_fam", rel_path="Mathlib/Order/Ok.lean", decl_name="Order.ok_thm")[0] is True
    assert ef.is_eligible("mathlib", "ok_fam", rel_path="Other/File.lean", decl_name="Foo.Bar.secret_thm") == (
        False, "excluded_decl_name_hash"
    )
    assert ef.is_eligible("mathlib", "ok_fam", rel_path="Mathlib/Algebra/Secret.lean", decl_name="Unrelated") == (
        False, "excluded_rel_hash"
    )
    assert ef.is_eligible("mathlib", "ok_fam", rel_path="Mathlib/Algebra/Neighbor.lean", decl_name="Neighbor") == (
        False, "excluded_family_hash"
    )
    assert ef.is_eligible("mathlib", "ok_fam", rel_path="Other/File.lean", decl_name="Other.fresh_thm") == (
        False, "excluded_decl_name_hash"
    )
    assert norm_sha256("Mathlib/Algebra") in derive_family_key_hashes(rel_path="Mathlib/Algebra/X.lean")


@pytest.mark.parametrize("objective", ["local", "persistent"])
def test_i3_exact_per_code_backward_matches_joint_autograd(objective: str):
    """Verify memory-efficient per-code EM backward pass is gradient-identical to joint logsumexp."""
    import copy
    from programme_i.stage1_i3_run import _i3_chunk_backward_exact, _i3_chunk_nll_sum

    torch.manual_seed(31)
    m_ref = DiscreteStrategyMixturePolicy(vocab_size=64, num_codes=8, d=32, n_layers=2, n_heads=4, ffn=64, maxlen=128).train()
    m_eff = copy.deepcopy(m_ref)
    trajs = [
        [("⊢ a + 0 = a", "simp"), ("⊢ a = a", "rfl")],
        [("⊢ x + y = y + x", "induction x"), ("⊢ 0 + y = y", "simp"), ("⊢ s + y = y + s", "omega")],
    ]
    rids, sids, stgt, smask, skeep = _pack_trajectories(trajs)
    ntot = int(((stgt != -100) & smask.unsqueeze(-1)).sum().item())

    nll_s, _, _ = _i3_chunk_nll_sum(m_ref, rids, sids, stgt, smask, skeep, objective)  # type: ignore[arg-type]
    loss_ref = nll_s / ntot
    loss_ref.backward()

    loss_eff = _i3_chunk_backward_exact(m_eff, rids, sids, stgt, smask, skeep, objective, ntot, use_amp=False)  # type: ignore[arg-type]
    assert abs(float(loss_ref.item()) - loss_eff) < 1e-6
    for (n1, p1), (n2, p2) in zip(m_ref.named_parameters(), m_eff.named_parameters()):
        assert n1 == n2
        assert p1.grad is not None and p2.grad is not None
        assert torch.allclose(p1.grad, p2.grad, atol=1e-5, rtol=1e-4), f"grad mismatch on {n1}"


def test_stage2_top_p_and_single_frontier_code_selection():
    """Verify Stage 2 top-p nucleus filtering and learned/uniform/locked1 code selection."""
    from programme_i.stage2_track2a1 import sample_next_token_top_p, select_single_frontier_codes

    # Sharp logits: token 2 has ~0.92 prob, token 5 has ~0.07 prob, others ~1e-5
    logits = torch.full((64, 10), -12.0)
    logits[:, 2] = 0.0
    logits[:, 5] = -2.5
    torch.manual_seed(0)
    nxt, logp = sample_next_token_top_p(logits, temp=1.0, top_p=0.95, greedy_row0=True)
    assert int(nxt[0].item()) == 2
    # Every sampled token with top_p=0.95 must stay within nucleus {2, 5}
    assert set(nxt.tolist()).issubset({2, 5})
    assert torch.allclose(logp, torch.log_softmax(logits, dim=-1))

    # Very small top_p must still keep top-1 token without NaN/error
    nxt_tiny, _ = sample_next_token_top_p(logits, temp=1.4, top_p=0.01, greedy_row0=True)
    assert set(nxt_tiny.tolist()) == {2}

    prior = torch.tensor([0.05, 0.05, 0.60, 0.10, 0.05, 0.05, 0.05, 0.05])
    rng = torch.Generator().manual_seed(42)
    locked = select_single_frontier_codes(prior, 8, "locked1", rng)
    assert locked == [2] * 8
    learned = select_single_frontier_codes(prior, 8, "learned", rng)
    assert len(learned) == 8 and learned[0] == 2
    unif_draws = [select_single_frontier_codes(prior, 8, "uniform", rng) for _ in range(30)]
    flat_u = [c for d in unif_draws for c in d]
    assert len(set(flat_u)) == 8


def test_rln_local_mixture_exact_per_code_backward_matches_joint():
    """Verify RLNLocalMixturePolicy exact per-code EM backward matches joint logsumexp on TacGen(loop=...)."""
    import copy
    from scripts import train_tacgen as tg
    from programme_i.stage2_track2a2_rln import (
        RLNLocalMixturePolicy,
        rln_local_chunk_backward_exact,
        tacgen_tactic_log_prob,
    )

    torch.manual_seed(41)
    loop_cfg = {"pre": 1, "core": 1, "coda": 1, "r": 2, "ln": True}
    bb = tg.TacGen(nv=64, d=32, h=4, ffn=64, maxlen=128, loop=loop_cfg)
    bb.r_now = bb.r_eval = 2
    m_ref = RLNLocalMixturePolicy(bb, nv=64, d=32, num_codes=4, enc_d=16).train()
    m_eff = copy.deepcopy(m_ref)

    trajs = [
        [("⊢ a + 0 = a", "simp"), ("⊢ a = a", "rfl")],
        [("⊢ x + y = y + x", "induction x"), ("⊢ 0 + y = y + 0", "simp")],
    ]
    rids, sids, stgt, smask, skeep = _pack_trajectories(trajs)
    ntot = int(((stgt != -100) & smask.unsqueeze(-1)).sum().item())

    # Reference joint autograd
    B, T, _ = sids.shape
    v_ids, v_tgt, v_keep = sids[smask], stgt[smask], skeep[smask]
    ml = int(v_keep.sum(dim=1).max().item())
    v_ids, v_tgt, v_keep = v_ids[:, :ml], v_tgt[:, :ml], v_keep[:, :ml]
    log_w = m_ref.root_log_prior(rids)
    lp_list = []
    for z in range(m_ref.num_codes):
        cond = m_ref.code_emb.weight[z].unsqueeze(0).expand(v_ids.shape[0], m_ref.d)
        lp_list.append(tacgen_tactic_log_prob(m_ref.backbone, v_ids, v_tgt, cond=cond, keep=v_keep))
    step_lp = torch.zeros(B, T, m_ref.num_codes)
    step_lp[smask] = torch.stack(lp_list, dim=-1)
    loss_ref = -local_trajectory_log_prob(log_w, step_lp, step_mask=smask).sum() / float(ntot)
    loss_ref.backward()

    loss_eff = rln_local_chunk_backward_exact(m_eff, rids, sids, stgt, smask, skeep, ntot, use_amp=False)
    assert abs(float(loss_ref.item()) - loss_eff) < 1e-6
    for (n1, p1), (n2, p2) in zip(m_ref.named_parameters(), m_eff.named_parameters()):
        assert n1 == n2
        assert p1.grad is not None and p2.grad is not None
        assert torch.allclose(p1.grad, p2.grad, atol=1e-5, rtol=1e-4), f"grad mismatch on {n1}"




