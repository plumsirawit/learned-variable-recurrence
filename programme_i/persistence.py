"""Pillar 1 (I3): Local vs Persistent discrete strategy mixtures and root-conditioned control.

Implements the exact log-sum-exp trajectory likelihoods from Programme I:
  - Plain:      log P_plain(tau)      = sum_t log p_theta(a_t | s_t)
  - Local:      log P_local(tau)      = sum_t logsumexp_z (log w_z + log p_{t,z})
  - Persistent: log P_persistent(tau) = logsumexp_z (log w_z + sum_t log p_{t,z})

where w_z = p_phi(z | s_0) is fixed from the root state s_0 across all steps t of trajectory tau,
and log p_{t,z} = log p_theta(a_t | s_t, z) is the exact full-tactic log-probability including EOS.

Invariant (mandatory Stage 0 unit check):
  For any 1-step trajectory (T = 1) and identical weights/inputs,
  log P_local(tau) == log P_persistent(tau) identically (and gradients match identically).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, Optional, Sequence, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

PAD, SEP, EOS, UNK = 0, 1, 2, 3

PriorMode = Literal["learned", "uniform", "permuted"]


def local_trajectory_log_prob(
    log_w: torch.Tensor,
    step_log_p: torch.Tensor,
    step_mask: Optional[torch.Tensor] = None,
) -> torch.Tensor:
    """Exact log P_local(tau) = sum_t logsumexp_z (log w_z + log p_{t,z}).

    Args:
        log_w: (..., K) log prior probabilities over K codes (log-softmax normalized).
        step_log_p: (..., T, K) full-tactic (incl. EOS) log-probabilities per step and code.
        step_mask: optional (..., T) bool mask of valid steps (True = valid, False = padded).

    Returns:
        (...,) tensor of exact trajectory log-likelihoods.
    """
    if log_w.shape[-1] != step_log_p.shape[-1]:
        raise ValueError(f"K mismatch: log_w {log_w.shape} vs step_log_p {step_log_p.shape}")
    # log_w: (..., 1, K) + step_log_p: (..., T, K) -> logsumexp over K -> (..., T)
    per_step = torch.logsumexp(log_w.unsqueeze(-2) + step_log_p, dim=-1)
    if step_mask is not None:
        per_step = torch.where(step_mask, per_step, torch.zeros_like(per_step))
    return per_step.sum(dim=-1)


def persistent_trajectory_log_prob(
    log_w: torch.Tensor,
    step_log_p: torch.Tensor,
    step_mask: Optional[torch.Tensor] = None,
) -> torch.Tensor:
    """Exact log P_persistent(tau) = logsumexp_z (log w_z + sum_t log p_{t,z}).

    Args:
        log_w: (..., K) log prior probabilities over K codes (log-softmax normalized).
        step_log_p: (..., T, K) full-tactic (incl. EOS) log-probabilities per step and code.
        step_mask: optional (..., T) bool mask of valid steps (True = valid, False = padded).

    Returns:
        (...,) tensor of exact trajectory log-likelihoods.
    """
    if log_w.shape[-1] != step_log_p.shape[-1]:
        raise ValueError(f"K mismatch: log_w {log_w.shape} vs step_log_p {step_log_p.shape}")
    if step_mask is not None:
        masked_steps = torch.where(step_mask.unsqueeze(-1), step_log_p, torch.zeros_like(step_log_p))
    else:
        masked_steps = step_log_p
    traj_per_code = masked_steps.sum(dim=-2)  # (..., K)
    return torch.logsumexp(log_w + traj_per_code, dim=-1)


def apply_prior_mode(
    log_w: torch.Tensor,
    mode: PriorMode = "learned",
    perm: Optional[torch.Tensor] = None,
) -> torch.Tensor:
    """Apply mechanism-check prior interventions: learned, uniform, or permuted across matched roots."""
    if mode == "learned":
        return log_w
    if mode == "uniform":
        k = log_w.shape[-1]
        return torch.full_like(log_w, -math.log(k))
    if mode == "permuted":
        if perm is None:
            raise ValueError("perm tensor required when mode='permuted'")
        return log_w.index_select(0, perm)
    raise ValueError(f"Unknown prior mode: {mode}")


class _CausalBlock(nn.Module):
    """Pre-LN causal Transformer block with RoPE (matches TacGen block structure)."""

    def __init__(self, d: int, h: int, ffn: int):
        super().__init__()
        self.ln1 = nn.LayerNorm(d)
        self.ln2 = nn.LayerNorm(d)
        self.qkv = nn.Linear(d, 3 * d)
        self.o = nn.Linear(d, d)
        self.f1 = nn.Linear(d, ffn)
        self.f2 = nn.Linear(ffn, d)
        self.h = h

    def forward(self, x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor, mask: Optional[torch.Tensor] = None) -> torch.Tensor:
        B, T, D = x.shape
        q, k, v = self.qkv(self.ln1(x)).view(B, T, 3, self.h, D // self.h).permute(2, 0, 3, 1, 4)
        c, s = cos[:T], sin[:T]
        q1, q2 = q[..., ::2], q[..., 1::2]
        k1, k2 = k[..., ::2], k[..., 1::2]
        q = torch.stack((q1 * c - q2 * s, q1 * s + q2 * c), -1).flatten(-2)
        k = torch.stack((k1 * c - k2 * s, k1 * s + k2 * c), -1).flatten(-2)
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=mask, is_causal=mask is None)
        x = x + self.o(y.transpose(1, 2).reshape(B, T, D))
        return x + self.f2(F.gelu(self.f1(self.ln2(x))))


class ConditionedCharDecoder(nn.Module):
    """Small dense D4 character-level tactic decoder accepting an optional conditioning vector c in R^d.

    Shared architecture for:
      - Plain policy (cond=None)
      - Local & Persistent discrete strategy mixtures (cond = code_emb(z))
      - Deterministic root-conditioned control (cond = root_proj(E(s_0)))
      - Cross-step memory policy (cond = mem_proj(m_t))

    Conditioning is added uniformly to token embeddings (zero-initialized projection for adapters
    so all variants share identical capacity and start smoothly).
    """

    def __init__(self, vocab_size: int, d: int = 256, n_layers: int = 4, n_heads: int = 8, ffn: int = 1024, maxlen: int = 1536):
        super().__init__()
        self.vocab_size = vocab_size
        self.d = d
        self.emb = nn.Embedding(vocab_size, d)
        self.blocks = nn.ModuleList(_CausalBlock(d, n_heads, ffn) for _ in range(n_layers))
        self.ln = nn.LayerNorm(d)
        self.head = nn.Linear(d, vocab_size, bias=False)
        self.head.weight = self.emb.weight
        hd = d // n_heads
        inv = 1.0 / (10000 ** (torch.arange(0, hd, 2).float() / hd))
        ang = torch.arange(maxlen).float()[:, None] * inv[None]
        self.register_buffer("cos", ang.cos(), persistent=False)
        self.register_buffer("sin", ang.sin(), persistent=False)
        self.apply(self._init)

    @staticmethod
    def _init(mod: nn.Module) -> None:
        if isinstance(mod, (nn.Linear, nn.Embedding)):
            nn.init.normal_(mod.weight, std=0.02)
            if getattr(mod, "bias", None) is not None:
                nn.init.zeros_(mod.bias)

    def forward(
        self,
        ids: torch.Tensor,
        cond: Optional[torch.Tensor] = None,
        keep: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """Return logits (B, T, V). cond if provided has shape (B, d)."""
        x = self.emb(ids)
        if cond is not None:
            x = x + cond.unsqueeze(1)
        mask = None
        if keep is not None:
            T = ids.shape[1]
            cau = torch.ones(T, T, dtype=torch.bool, device=ids.device).tril()[None]
            mask = ((cau & keep[:, None, :]) | torch.eye(T, dtype=torch.bool, device=ids.device)[None])[:, None]
        for blk in self.blocks:
            x = blk(x, self.cos, self.sin, mask=mask)
        return self.head(self.ln(x))

    def tactic_log_prob(
        self,
        ids: torch.Tensor,
        targets: torch.Tensor,
        cond: Optional[torch.Tensor] = None,
        keep: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """Exact sum of log-probabilities over all non-ignored tactic+EOS positions: shape (B,)."""
        logits = self.forward(ids, cond=cond, keep=keep)
        token_nll = F.cross_entropy(
            logits.float().transpose(1, 2),
            targets,
            ignore_index=-100,
            reduction="none",
        )
        valid = targets != -100
        token_lp = torch.where(valid, -token_nll, torch.zeros_like(token_nll))
        return token_lp.sum(dim=-1)


class StateEncoder(nn.Module):
    """Lightweight masked-mean character state encoder E(s) -> R^d."""

    def __init__(self, vocab_size: int, d: int = 256, pad_id: int = PAD):
        super().__init__()
        self.pad_id = pad_id
        self.emb = nn.Embedding(vocab_size, d, padding_idx=pad_id)
        self.proj = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, d), nn.GELU(), nn.Linear(d, d))

    def forward(self, state_ids: torch.Tensor) -> torch.Tensor:
        """Encode (B, L) token ids into (B, d) state vector (pad-invariant)."""
        valid = (state_ids != self.pad_id).unsqueeze(-1).float()  # (B, L, 1)
        e = self.emb(state_ids) * valid
        denom = valid.sum(dim=1).clamp(min=1.0)
        return self.proj(e.sum(dim=1) / denom)


class DiscreteStrategyMixturePolicy(nn.Module):
    """I3 Discrete Strategy Mixture Policy supporting both Local and Persistent objectives.

    Both arms share identical encoder, prior head, K=8 code embeddings, and decoder weights.
    Only the trajectory likelihood aggregation (local vs persistent) and search rule (redraw vs retain) differ.
    """

    def __init__(
        self,
        vocab_size: int,
        num_codes: int = 8,
        d: int = 256,
        n_layers: int = 4,
        n_heads: int = 8,
        ffn: int = 1024,
        maxlen: int = 1536,
    ):
        super().__init__()
        self.num_codes = num_codes
        self.d = d
        self.root_encoder = StateEncoder(vocab_size, d=d)
        self.prior_head = nn.Linear(d, num_codes)
        self.code_emb = nn.Embedding(num_codes, d)
        nn.init.normal_(self.code_emb.weight, std=0.02)
        nn.init.normal_(self.prior_head.weight, std=0.02)
        nn.init.zeros_(self.prior_head.bias)
        self.decoder = ConditionedCharDecoder(vocab_size, d=d, n_layers=n_layers, n_heads=n_heads, ffn=ffn, maxlen=maxlen)

    def root_log_prior(
        self,
        root_state_ids: torch.Tensor,
        mode: PriorMode = "learned",
        perm: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """Compute log w_z = log p_phi(z | s_0) of shape (B, K)."""
        h0 = self.root_encoder(root_state_ids)
        log_w = F.log_softmax(self.prior_head(h0).float(), dim=-1)
        return apply_prior_mode(log_w, mode=mode, perm=perm)

    def step_log_probs_all_codes(
        self,
        step_ids: torch.Tensor,
        step_targets: torch.Tensor,
        step_keep: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """Evaluate log p_theta(a_t | s_t, z) for all z in {0..K-1}.

        Args:
            step_ids: (B, T, L) encoded [state, SEP, tactic, EOS, PAD...]
            step_targets: (B, T, L) targets (-100 outside tactic+EOS)
            step_keep: optional (B, T, L) bool mask of non-pad tokens

        Returns:
            (B, T, K) exact full-tactic log-probabilities.
        """
        B, T, L = step_ids.shape
        K = self.num_codes
        flat_ids = step_ids.reshape(B * T, L)
        flat_tgt = step_targets.reshape(B * T, L)
        flat_keep = step_keep.reshape(B * T, L) if step_keep is not None else None
        out = []
        for z in range(K):
            cond = self.code_emb.weight[z].unsqueeze(0).expand(B * T, self.d)
            lp_z = self.decoder.tactic_log_prob(flat_ids, flat_tgt, cond=cond, keep=flat_keep)
            out.append(lp_z.view(B, T))
        return torch.stack(out, dim=-1)

    def trajectory_nll(
        self,
        root_state_ids: torch.Tensor,
        step_ids: torch.Tensor,
        step_targets: torch.Tensor,
        step_mask: Optional[torch.Tensor] = None,
        step_keep: Optional[torch.Tensor] = None,
        objective: Literal["local", "persistent"] = "persistent",
        prior_mode: PriorMode = "learned",
        perm: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """Compute exact per-trajectory NLL and per-trajectory log-likelihood.

        Returns:
            (mean_nll_per_char, traj_log_prob) where mean_nll_per_char normalizes by total
            supervised tactic+EOS characters (identical normalization across local & persistent).
        """
        log_w = self.root_log_prior(root_state_ids, mode=prior_mode, perm=perm)
        step_lp = self.step_log_probs_all_codes(step_ids, step_targets, step_keep=step_keep)
        if objective == "local":
            traj_lp = local_trajectory_log_prob(log_w, step_lp, step_mask=step_mask)
        elif objective == "persistent":
            traj_lp = persistent_trajectory_log_prob(log_w, step_lp, step_mask=step_mask)
        else:
            raise ValueError(f"Unknown objective: {objective}")
        if step_mask is not None:
            valid_toks = (step_targets != -100) & step_mask.unsqueeze(-1)
        else:
            valid_toks = step_targets != -100
        n_chars = valid_toks.sum().clamp(min=1).float()
        return -traj_lp.sum() / n_chars, traj_lp

    @torch.no_grad()
    def code_intervention_logits(
        self,
        prefix_ids: torch.Tensor,
        code_idx: int,
        keep: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """Evaluate next-token logits at a common verified prefix under a specific code intervention z."""
        B = prefix_ids.shape[0]
        cond = self.code_emb.weight[code_idx].unsqueeze(0).expand(B, self.d)
        return self.decoder(prefix_ids, cond=cond, keep=keep)


class DeterministicRootControlPolicy(nn.Module):
    """Deterministic root-conditioned control: gives the decoder the same access to E(s_0) without latent codes."""

    def __init__(self, vocab_size: int, d: int = 256, n_layers: int = 4, n_heads: int = 8, ffn: int = 1024, maxlen: int = 1536):
        super().__init__()
        self.root_encoder = StateEncoder(vocab_size, d=d)
        self.root_proj = nn.Linear(d, d)
        self.decoder = ConditionedCharDecoder(vocab_size, d=d, n_layers=n_layers, n_heads=n_heads, ffn=ffn, maxlen=maxlen)

    def trajectory_nll(
        self,
        root_state_ids: torch.Tensor,
        step_ids: torch.Tensor,
        step_targets: torch.Tensor,
        step_mask: Optional[torch.Tensor] = None,
        step_keep: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        B, T, L = step_ids.shape
        cond = self.root_proj(self.root_encoder(root_state_ids)).unsqueeze(1).expand(B, T, -1).reshape(B * T, -1)
        flat_keep = step_keep.reshape(B * T, L) if step_keep is not None else None
        step_lp = self.decoder.tactic_log_prob(step_ids.reshape(B * T, L), step_targets.reshape(B * T, L), cond=cond, keep=flat_keep).view(B, T)
        if step_mask is not None:
            step_lp = torch.where(step_mask, step_lp, torch.zeros_like(step_lp))
            valid_toks = (step_targets != -100) & step_mask.unsqueeze(-1)
        else:
            valid_toks = step_targets != -100
        traj_lp = step_lp.sum(dim=-1)
        return -traj_lp.sum() / valid_toks.sum().clamp(min=1).float(), traj_lp
