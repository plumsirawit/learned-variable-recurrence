"""Cheap explicit-history control for Pillar 1 (mandatory comparator alongside 128-d GRU m_t).

Charter requirement (2027-01-01_programme_i_reopened.md §2):
  "If Pillar 1 advances, always include the cheap explicit-history control
   (root + current state + short accepted-tactic/feedback history) alongside the 128-d GRU
   cross-step memory m_t (tested without static z first). If explicit history matches
   learned memory at lower cost, prefer explicit history."

Target-preservation discipline (ATOM v1.1):
  Never truncate the current goal target (`⊢ ...`) to make room for root or history.
  Allocate remaining budget up to `goal_max` characters to:
    1. Current state (always preserved first, target guaranteed intact)
    2. Short accepted-tactic/feedback history (most recent `max_history_steps` accepted steps)
    3. Root goal summary (target line / compact prefix of `s_0`)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

from .memory import StepFeedback

ControlMode = Literal["state_only", "root_plus_state", "explicit_history"]


@dataclass(frozen=True)
class AcceptedStepRecord:
    """Immutable record of one accepted proof transition on the active branch."""

    tactic: str
    feedback: StepFeedback


def _compact_feedback_tag(fb: StepFeedback) -> str:
    delta = f"{fb.goal_delta:+d}" if fb.goal_delta != 0 else "0"
    focus = ",F" if fb.focus_changed else ""
    return f"g={fb.n_goals_after}({delta}{focus})"


def _extract_root_summary(root_state: str, max_chars: int) -> str:
    """Prefer the root goal target (`⊢ ...`); trim context cleanly if needed."""
    if max_chars <= 0:
        return ""
    s = root_state.strip()
    if len(s) <= max_chars:
        return s
    turnstile = s.rfind("⊢")
    if turnstile != -1:
        target = s[turnstile:]
        if len(target) <= max_chars:
            return target
        return target[:max_chars]
    return s[-max_chars:]


def _trim_state_preserving_target(state: str, max_chars: int) -> str:
    """ATOM v1.1 style trimming: preserve `⊢ target`, trim leading hypotheses if over budget."""
    s = state.strip()
    if len(s) <= max_chars:
        return s
    turnstile = s.rfind("⊢")
    if turnstile == -1:
        return s[-max_chars:]
    target = s[turnstile:]
    if len(target) >= max_chars:
        return target[:max_chars]
    if len(target) + 2 > max_chars:
        # Omit the 2-char omission marker when target + 2 exceeds max_chars (protocol_prereg §2.2)
        return target
    ctx_budget = max_chars - len(target) - 2
    ctx = s[:turnstile]
    if ctx_budget <= 0:
        return target
    return "…\n" + ctx[-ctx_budget:] + target


def format_control_input(
    root_state: str,
    current_state: str,
    accepted_history: Sequence[AcceptedStepRecord] = (),
    mode: ControlMode = "explicit_history",
    goal_max: int = 1200,
    max_history_steps: int = 4,
    max_root_chars: int = 240,
    max_history_chars: int = 320,
) -> str:
    """Build policy input string under a fixed character budget `goal_max`.

    Guarantees:
      - Total length <= goal_max.
      - Current state (and specifically its `⊢` target) is prioritized over history/root.
      - Strictly causal: consumes ONLY `root_state`, `current_state`, and past `accepted_history`.
    """
    if mode == "state_only":
        return _trim_state_preserving_target(current_state, goal_max)

    cur = current_state.strip()
    if mode == "root_plus_state":
        # Reserve enough room for current state first (at least min(len(cur), goal_max - 40))
        cur_trimmed = _trim_state_preserving_target(cur, goal_max)
        rem = goal_max - len(cur_trimmed)
        header_prefix = "[ROOT] "
        sep = "\n[STATE]\n"
        overhead = len(header_prefix) + len(sep)
        root_budget = min(max_root_chars, rem - overhead)
        if root_budget <= 16:
            return cur_trimmed
        root_s = _extract_root_summary(root_state, root_budget)
        out = f"{header_prefix}{root_s}{sep}{cur_trimmed}"
        return out[:goal_max]

    if mode == "explicit_history":
        cur_trimmed = _trim_state_preserving_target(cur, goal_max)
        rem = goal_max - len(cur_trimmed)
        parts = []
        sep_state = "\n[STATE]\n"

        # 1. History block (most recent accepted steps first, formatted in chronological order)
        recent = list(accepted_history[-max_history_steps:]) if max_history_steps > 0 else []
        hist_str = ""
        if recent:
            lines = [f"{r.tactic.strip()} [{_compact_feedback_tag(r.feedback)}]" for r in recent]
            candidate = "[HIST] " + " ; ".join(lines)
            hist_budget = min(max_history_chars, rem - len(sep_state))
            if hist_budget > 12:
                if len(candidate) <= hist_budget:
                    hist_str = candidate
                else:
                    # Keep the suffix (most recent steps) inside budget
                    hist_str = "[HIST] …" + candidate[-(hist_budget - 8):]
                parts.append(hist_str)
                rem -= len(hist_str) + 1  # +1 for newline if combined

        # 2. Root summary block (if budget remains)
        root_prefix = "[ROOT] "
        root_budget = min(max_root_chars, rem - len(sep_state) - len(root_prefix))
        if root_budget > 16:
            root_s = _extract_root_summary(root_state, root_budget)
            parts.insert(0, f"{root_prefix}{root_s}")

        if not parts:
            return cur_trimmed
        prefix = "\n".join(parts) + sep_state
        # Double-check exact budget compliance
        if len(prefix) + len(cur_trimmed) > goal_max:
            cur_budget = max(0, goal_max - len(prefix))
            cur_trimmed = _trim_state_preserving_target(cur, cur_budget)
        return (prefix + cur_trimmed)[:goal_max]

    raise ValueError(f"Unknown control mode: {mode}")
