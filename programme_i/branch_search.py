"""Immutable per-node branch memory wrapper for best-first proof search (Pillar 1).

Guarantees (tested in tests/test_programme_i.py):
  1. Immutable memory per search node: expanding a sibling NEVER alters another node's memory.
  2. Sibling expansion-order invariance: arbitrary permutations of sibling expansions produce
     bitwise-identical branch memories m_t for every path.
  3. Parent restoration on backtracking: revisiting a parent restores its exact m_t.
  4. Attempt reset: starting a fresh attempt yields exact m_0 with zero carryover.
  5. Rejection isolation: rejected tactics at a node are recorded in a separate per-node buffer
     and do NOT alter accepted-path memory m_t.
  6. Controlled interventions: reset, freeze, or exchange memory at matched prefixes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import torch

from .explicit_history import AcceptedStepRecord, ControlMode, format_control_input
from .memory import CrossStepMemory, StepFeedback


@dataclass(frozen=True)
class RejectedAttemptRecord:
    """Sanitized rejected tactic record kept strictly separate from accepted-path memory."""

    tactic: str
    error_class: str


@dataclass(frozen=True)
class SearchNode:
    """Immutable search tree node carrying its own isolated cross-step memory and accepted history."""

    node_id: int
    parent_id: Optional[int]
    depth: int
    root_state: str
    state_text: str
    open_obligations: Tuple[str, ...]
    focus_idx: int
    action_from_parent: Optional[str]
    feedback_from_parent: Optional[StepFeedback]
    memory: Optional[torch.Tensor]  # detached, cloned, read-only snapshot of shape (mem_dim,)
    accepted_history: Tuple[AcceptedStepRecord, ...] = ()
    path: Tuple[Tuple[str, str], ...] = ()  # ((tactic, resulting_state_text), ...)
    logprob_sum: float = 0.0
    memory_frozen: bool = False


class BranchMemoryManager:
    """Manages immutable per-node memories and explicit-history views across a branching search tree.

    Note on search fairness (2027-01-01_chatgpt_extension_note.md §1):
      A state reached by different paths may have different memories.
      `dedup_policy` freezes one explicit path-retention rule (`"state_only"` vs `"state_and_path"`)
      so every arm uses the exact same duplicate-pruning rule and frontier accounting.
    """

    def __init__(
        self,
        memory_module: Optional[CrossStepMemory],
        encode_state: Callable[[str], torch.Tensor],
        encode_action: Callable[[str], torch.Tensor],
        dedup_policy: str = "state_only",
        device: Optional[torch.device] = None,
    ):
        if dedup_policy not in ("state_only", "state_and_path"):
            raise ValueError(f"Unknown dedup_policy: {dedup_policy}")
        self.memory_module = memory_module
        self.encode_state = encode_state
        self.encode_action = encode_action
        self.dedup_policy = dedup_policy
        self.device = device or torch.device("cpu")
        self._next_id = 0
        self._nodes: Dict[int, SearchNode] = {}
        self._rejections: Dict[int, List[RejectedAttemptRecord]] = {}
        self._seen: set = set()
        self.duplicate_pruned: int = 0

    def reset_attempt(self) -> None:
        """Reset all per-attempt tree state (nodes, seen set, rejection buffers)."""
        self._next_id = 0
        self._nodes.clear()
        self._rejections.clear()
        self._seen.clear()
        self.duplicate_pruned = 0

    def _snapshot(self, tensor: Optional[torch.Tensor]) -> Optional[torch.Tensor]:
        if tensor is None:
            return None
        return tensor.detach().clone().to(self.device)

    @torch.no_grad()
    def init_root(
        self,
        root_state: str,
        open_obligations: Optional[Sequence[str]] = None,
        focus_idx: int = 0,
    ) -> SearchNode:
        """Start a fresh attempt at root_state with m_0 = G(E(x_0))."""
        self.reset_attempt()
        obligations = tuple(open_obligations) if open_obligations is not None else (root_state,)
        m0: Optional[torch.Tensor] = None
        if self.memory_module is not None:
            s0 = self.encode_state(root_state).unsqueeze(0).to(self.device)
            m0 = self._snapshot(self.memory_module.init_memory(s0).squeeze(0))
        node = SearchNode(
            node_id=self._next_id,
            parent_id=None,
            depth=0,
            root_state=root_state,
            state_text=root_state,
            open_obligations=obligations,
            focus_idx=focus_idx,
            action_from_parent=None,
            feedback_from_parent=None,
            memory=m0,
            accepted_history=(),
            path=(),
            logprob_sum=0.0,
            memory_frozen=False,
        )
        self._next_id += 1
        self._nodes[node.node_id] = node
        self._rejections[node.node_id] = []
        self._seen.add(self._dedup_key(node.state_text, node.path))
        return node

    def _dedup_key(self, state_text: str, path: Tuple[Tuple[str, str], ...]) -> object:
        if self.dedup_policy == "state_only":
            return state_text
        return (state_text, tuple(t for t, _ in path))

    def record_rejection(self, node_id: int, tactic: str, error_class: str) -> None:
        """Log a rejected tactic at node_id without touching accepted-path memory m_t."""
        if node_id not in self._nodes:
            raise KeyError(f"Unknown node_id: {node_id}")
        self._rejections[node_id].append(RejectedAttemptRecord(tactic=tactic, error_class=error_class))

    def get_rejections(self, node_id: int) -> Tuple[RejectedAttemptRecord, ...]:
        return tuple(self._rejections.get(node_id, ()))

    def get_node(self, node_id: int) -> SearchNode:
        """Restore a node (e.g., on backtracking); its memory snapshot is immutable."""
        return self._nodes[node_id]

    @torch.no_grad()
    def expand_accepted_child(
        self,
        parent: SearchNode,
        tactic: str,
        next_state: str,
        feedback: StepFeedback,
        step_logprob: float = 0.0,
        open_obligations: Optional[Sequence[str]] = None,
        focus_idx: int = 0,
        check_dedup: bool = True,
    ) -> Optional[SearchNode]:
        """Create an immutable child node from an accepted Lean transition.

        Returns None if duplicate-pruned under `self.dedup_policy`.
        Never mutates `parent` or `parent.memory`.
        """
        if not feedback.accepted:
            raise ValueError("expand_accepted_child only accepts feedback.accepted=True; use record_rejection otherwise")
        new_path = parent.path + ((tactic, next_state),)
        dkey = self._dedup_key(next_state, new_path)
        if check_dedup and dkey in self._seen:
            self.duplicate_pruned += 1
            return None

        m_next: Optional[torch.Tensor] = None
        if self.memory_module is not None:
            if parent.memory is None:
                raise RuntimeError("Parent node has no memory tensor")
            if parent.memory_frozen:
                m_next = self._snapshot(parent.memory)
            else:
                s_t = self.encode_state(parent.state_text).unsqueeze(0).to(self.device)
                a_t = self.encode_action(tactic).unsqueeze(0).to(self.device)
                f_t = torch.tensor([feedback.to_feature_vector()], dtype=torch.float32, device=self.device)
                s_n = self.encode_state(next_state).unsqueeze(0).to(self.device)
                m_in = parent.memory.unsqueeze(0).to(self.device)
                m_out = self.memory_module.update(m_in, s_t, a_t, f_t, s_n).squeeze(0)
                m_next = self._snapshot(m_out)

        obligations = tuple(open_obligations) if open_obligations is not None else (() if feedback.closed else (next_state,))
        child = SearchNode(
            node_id=self._next_id,
            parent_id=parent.node_id,
            depth=parent.depth + 1,
            root_state=parent.root_state,
            state_text=next_state,
            open_obligations=obligations,
            focus_idx=focus_idx,
            action_from_parent=tactic,
            feedback_from_parent=feedback,
            memory=m_next,
            accepted_history=parent.accepted_history + (AcceptedStepRecord(tactic=tactic, feedback=feedback),),
            path=new_path,
            logprob_sum=parent.logprob_sum + step_logprob,
            memory_frozen=parent.memory_frozen,
        )
        self._next_id += 1
        self._nodes[child.node_id] = child
        self._rejections[child.node_id] = []
        self._seen.add(dkey)
        return child

    @torch.no_grad()
    def with_reset_memory(self, node: SearchNode, reset_to: str = "root") -> SearchNode:
        """Intervention: return a copy of `node` with memory reset to G(E(s_0)), G(E(s_t)), or zero."""
        if self.memory_module is None or node.memory is None:
            return node
        if reset_to == "root":
            s = self.encode_state(node.root_state).unsqueeze(0).to(self.device)
            new_m = self._snapshot(self.memory_module.init_memory(s).squeeze(0))
        elif reset_to == "current":
            s = self.encode_state(node.state_text).unsqueeze(0).to(self.device)
            new_m = self._snapshot(self.memory_module.init_memory(s).squeeze(0))
        elif reset_to == "zero":
            new_m = torch.zeros_like(node.memory)
        else:
            raise ValueError(f"Unknown reset_to: {reset_to}")
        return SearchNode(**{**node.__dict__, "memory": new_m})

    def with_frozen_memory(self, node: SearchNode, frozen: bool = True) -> SearchNode:
        """Intervention: freeze (or unfreeze) memory updates for descendants of `node`."""
        updated = SearchNode(**{**node.__dict__, "memory_frozen": frozen})
        if updated.node_id in self._nodes:
            self._nodes[updated.node_id] = updated
        return updated

    def with_exchanged_memory(self, node: SearchNode, donor: SearchNode) -> SearchNode:
        """Intervention: transplant `donor.memory` into `node` without mutating either original."""
        return SearchNode(**{**node.__dict__, "memory": self._snapshot(donor.memory)})

    def format_policy_input(
        self,
        node: SearchNode,
        mode: ControlMode = "explicit_history",
        goal_max: int = 1200,
        max_history_steps: int = 4,
    ) -> str:
        """Render policy-visible text for `node` under explicit-history or state/root controls."""
        return format_control_input(
            root_state=node.root_state,
            current_state=node.state_text,
            accepted_history=node.accepted_history,
            mode=mode,
            goal_max=goal_max,
            max_history_steps=max_history_steps,
        )
