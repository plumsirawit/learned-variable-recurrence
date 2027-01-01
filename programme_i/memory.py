"""Pillar 1 (Extension): 128-d GRU cross-step memory m_t updated on verified Lean transitions.

Implements the exact recurrence from 2027-01-01_chatgpt_extension_note.md §1:
    m_0     = G(E(x_0))
    a_t     ~ pi_theta(. | x_t, m_t[, z])
    m_{t+1} = U_psi(m_t, E(x_t), A(a_t), F(f_t), E(x_{t+1}))

Design constraints (charter §2):
  - First tested WITHOUT static z so an unhelpful static mixture cannot mask dynamic memory.
  - 128-d GRU state (`mem_dim=128`) with a projected conditioning vector into the decoder.
  - Only past/current accepted observations may enter m_t (zero future or sibling leakage).
  - Compact Lean feedback record f_t captures goal count / delta / focus change / acceptance.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

import torch
import torch.nn as nn

from .persistence import PAD, ConditionedCharDecoder, StateEncoder

ERROR_CLASSES = (
    "none",
    "parse_error",
    "type_error",
    "tactic_failed",
    "timeout",
    "infra_fault",
)
ERROR_CLASS_TO_IDX = {name: i for i, name in enumerate(ERROR_CLASSES)}


@dataclass(frozen=True)
class StepFeedback:
    """Compact sanitized record of Lean's response f_t on a single transition."""

    accepted: bool
    n_goals_before: int
    n_goals_after: int
    focus_changed: bool = False
    closed: bool = False
    error_class: str = "none"

    @property
    def goal_delta(self) -> int:
        return self.n_goals_after - self.n_goals_before

    def to_feature_vector(self) -> Tuple[float, ...]:
        """Fixed-dimension numeric encoding of f_t (no future or secret info)."""
        err_idx = ERROR_CLASS_TO_IDX.get(self.error_class, ERROR_CLASS_TO_IDX["tactic_failed"])
        err_onehot = [1.0 if i == err_idx else 0.0 for i in range(len(ERROR_CLASSES))]
        return (
            1.0 if self.accepted else 0.0,
            min(self.n_goals_before, 16) / 16.0,
            min(self.n_goals_after, 16) / 16.0,
            max(-8, min(8, self.goal_delta)) / 8.0,
            1.0 if self.focus_changed else 0.0,
            1.0 if self.closed else 0.0,
            *err_onehot,
        )


FEEDBACK_DIM = 6 + len(ERROR_CLASSES)


class CrossStepMemory(nn.Module):
    """128-d GRU cross-step memory module m_t -> m_{t+1}."""

    def __init__(
        self,
        vocab_size: int,
        d_state: int = 256,
        d_action: int = 128,
        d_feedback: int = 32,
        mem_dim: int = 128,
        d_decoder: int = 256,
        pad_id: int = PAD,
    ):
        super().__init__()
        self.mem_dim = mem_dim
        self.d_state = d_state
        self.state_enc = StateEncoder(vocab_size, d=d_state, pad_id=pad_id)
        self.action_enc = StateEncoder(vocab_size, d=d_action, pad_id=pad_id)
        self.feedback_enc = nn.Sequential(
            nn.Linear(FEEDBACK_DIM, d_feedback),
            nn.GELU(),
            nn.Linear(d_feedback, d_feedback),
        )
        # m_0 = G(E(x_0))
        self.init_proj = nn.Sequential(
            nn.LayerNorm(d_state),
            nn.Linear(d_state, mem_dim),
            nn.Tanh(),
        )
        # U_psi(m_t, [E(x_t), A(a_t), F(f_t), E(x_{t+1})])
        in_dim = d_state + d_action + d_feedback + d_state
        self.gru = nn.GRUCell(in_dim, mem_dim)
        # Projected conditioning vector into decoder; zero-initialized so init matches base decoder
        self.to_decoder = nn.Linear(mem_dim, d_decoder)
        nn.init.zeros_(self.to_decoder.weight)
        nn.init.zeros_(self.to_decoder.bias)

    def init_memory(self, root_state_ids: torch.Tensor) -> torch.Tensor:
        """Compute m_0 = G(E(x_0)), shape (B, mem_dim)."""
        e0 = self.state_enc(root_state_ids)
        return self.init_proj(e0)

    def update(
        self,
        m_t: torch.Tensor,
        state_ids_t: torch.Tensor,
        action_ids_t: torch.Tensor,
        feedback_vec_t: torch.Tensor,
        state_ids_next: torch.Tensor,
    ) -> torch.Tensor:
        """Compute m_{t+1} = U_psi(m_t, E(x_t), A(a_t), F(f_t), E(x_{t+1})).

        Never mutates m_t in place; returns a newly allocated tensor.
        """
        e_t = self.state_enc(state_ids_t)
        a_t = self.action_enc(action_ids_t)
        f_t = self.feedback_enc(feedback_vec_t)
        e_next = self.state_enc(state_ids_next)
        inp = torch.cat([e_t, a_t, f_t, e_next], dim=-1)
        return self.gru(inp, m_t)

    def conditioning(self, m_t: torch.Tensor) -> torch.Tensor:
        """Project memory m_t (B, mem_dim) into decoder conditioning vector (B, d_decoder)."""
        return self.to_decoder(m_t)

    def unroll_prefix(
        self,
        state_ids_seq: torch.Tensor,
        action_ids_seq: torch.Tensor,
        feedback_seq: torch.Tensor,
        reset_mask: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """Unroll m_0, m_1, ..., m_{T-1} strictly causally in proof order.

        Args:
            state_ids_seq: (B, T, L_s) states x_0 .. x_{T-1}
            action_ids_seq: (B, T, L_a) actions a_0 .. a_{T-1} (only a_{<t} used for m_t!)
            feedback_seq: (B, T, FEEDBACK_DIM) feedback f_0 .. f_{T-1} (only f_{<t} used for m_t!)
            reset_mask: optional (B, T) bool; where True at step t>0, resets m_t to G(E(x_t)).

        Returns:
            memories: (B, T, mem_dim) where memories[:, t] == m_t depends ONLY on
                      (x_0, ..., x_t) and (a_0, f_0, ..., a_{t-1}, f_{t-1}).
        """
        B, T, _ = state_ids_seq.shape
        m = self.init_memory(state_ids_seq[:, 0])
        mems = [m]
        for t in range(T - 1):
            m_next = self.update(
                m,
                state_ids_seq[:, t],
                action_ids_seq[:, t],
                feedback_seq[:, t],
                state_ids_seq[:, t + 1],
            )
            if reset_mask is not None:
                m_reset = self.init_memory(state_ids_seq[:, t + 1])
                m = torch.where(reset_mask[:, t + 1].unsqueeze(-1), m_reset, m_next)
            else:
                m = m_next
            mems.append(m)
        return torch.stack(mems, dim=1)


class PersistentMemoryPolicy(nn.Module):
    """Cross-step memory policy a_t ~ pi_theta(. | x_t, m_t) (without static z by default)."""

    def __init__(
        self,
        vocab_size: int,
        d: int = 256,
        n_layers: int = 4,
        n_heads: int = 8,
        ffn: int = 1024,
        mem_dim: int = 128,
        maxlen: int = 1536,
    ):
        super().__init__()
        self.memory = CrossStepMemory(
            vocab_size=vocab_size,
            d_state=d,
            d_action=min(128, d),
            d_feedback=32,
            mem_dim=mem_dim,
            d_decoder=d,
        )
        self.decoder = ConditionedCharDecoder(
            vocab_size=vocab_size,
            d=d,
            n_layers=n_layers,
            n_heads=n_heads,
            ffn=ffn,
            maxlen=maxlen,
        )

    def trajectory_nll(
        self,
        state_ids_seq: torch.Tensor,
        action_ids_seq: torch.Tensor,
        feedback_seq: torch.Tensor,
        step_ids: torch.Tensor,
        step_targets: torch.Tensor,
        step_mask: Optional[torch.Tensor] = None,
        step_keep: Optional[torch.Tensor] = None,
        reset_mask: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Causal unroll + character-weighted tactic+EOS cross-entropy.

        Returns:
            (mean_nll_per_char, step_log_probs (B, T), memories (B, T, mem_dim)).
        """
        B, T, L = step_ids.shape
        memories = self.memory.unroll_prefix(state_ids_seq, action_ids_seq, feedback_seq, reset_mask=reset_mask)
        cond = self.memory.conditioning(memories.reshape(B * T, -1))
        flat_keep = step_keep.reshape(B * T, L) if step_keep is not None else None
        step_lp = self.decoder.tactic_log_prob(
            step_ids.reshape(B * T, L),
            step_targets.reshape(B * T, L),
            cond=cond,
            keep=flat_keep,
        ).view(B, T)
        if step_mask is not None:
            step_lp = torch.where(step_mask, step_lp, torch.zeros_like(step_lp))
            valid_toks = (step_targets != -100) & step_mask.unsqueeze(-1)
        else:
            valid_toks = step_targets != -100
        n_chars = valid_toks.sum().clamp(min=1).float()
        return -step_lp.sum() / n_chars, step_lp, memories
