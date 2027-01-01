"""Frozen small-model tactic policy sampler for Programme I Stage 0 (Pillars 2 & 3).

Supports loading local `learnpilots` / `m1` checkpoints (e.g. `m1_b1_muon_s1`, 21.3M ATOM R-LN,
directory containing `weights.pt`, `vocab.json`, `result.json`) via the repository's exact
`scripts/train_tacgen.py` `model_from_spec` constructor.

Sampling semantics (matching Programme C EvalPolicy):
  - Deterministic per-(seed, file, decl) seeding via crc32(f"{sample_seed}|{file}|{decl}").
  - Row 0 greedy; rows 1..k-1 multinomial at temperature `temp` (default 1.0).
  - Goal windowed to last `goal_max` chars (1200 for ATOM) preserving target `⊢ ...`.
  - Generation capped at `tac_max` chars (192) + EOS.
  - Rejects candidates containing PAD/SEP/UNK before EOS or forbidden tokens (`sorry`, `admit`, `native_decide`).
  - Deduplicates candidates keeping the highest cumulative tactic+EOS log-probability.
"""
from __future__ import annotations

import json
import sys
import zlib
from pathlib import Path
from typing import List, Optional, Tuple

import torch

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import train_tacgen as tg  # noqa: E402

from .driver_v2 import has_forbidden_tactic  # noqa: E402

DEFAULT_CKPT_DIR = Path("/tmp/lvr-spongn/learnpilots/runs/m1_b1_muon_s1")
PAD, SEP, EOS, UNK = tg.PAD, tg.SEP, tg.EOS, tg.UNK
TAC_MAX = 192


def _strip_compiled_prefix(state_dict: dict) -> dict:
    """Handle checkpoints saved after `block.compile()` (`_orig_mod.` prefix)."""
    out = {}
    for k, v in state_dict.items():
        nk = k.replace("._orig_mod.", ".")
        if nk.startswith("_orig_mod."):
            nk = nk[len("_orig_mod."):]
        out[nk] = v
    return out


class FrozenTacGenPolicy:
    """Frozen small-model tactic sampler for Stage 0 inference (no training/grad)."""

    def __init__(self, ckpt_dir: Path | str = DEFAULT_CKPT_DIR, device: str = "cuda", r_eval: Optional[int] = None):
        self.ckpt_dir = Path(ckpt_dir)
        self.result_meta = json.loads((self.ckpt_dir / "result.json").read_text(encoding="utf-8"))
        self.spec = self.result_meta["spec"]
        self.vocab = json.loads((self.ckpt_dir / "vocab.json").read_text(encoding="utf-8"))
        self.inv = {int(i): ch for ch, i in self.vocab.items()}
        self.nv = len(self.vocab) + 4
        self.goal_max = int(self.spec.get("goal_max", 1200))
        self.dev = torch.device(device)
        tg.GOAL_MAX = max(tg.GOAL_MAX, self.goal_max)
        self.model = tg.model_from_spec(self.spec, self.nv, self.vocab)
        raw_sd = torch.load(self.ckpt_dir / "weights.pt", map_location="cpu", weights_only=False)
        if isinstance(raw_sd, dict) and "model" in raw_sd and isinstance(raw_sd["model"], dict):
            raw_sd = raw_sd["model"]
        self.model.load_state_dict(_strip_compiled_prefix(raw_sd))
        if r_eval is not None and getattr(self.model, "loop", None):
            self.model.r_eval = int(r_eval)
        self.model.to(self.dev).eval()
        for p in self.model.parameters():
            p.requires_grad_(False)
        self.n_params = sum(p.numel() for p in self.model.parameters())
        self.name = str(self.spec.get("name", self.ckpt_dir.name))

    def _encode_goal(self, goal: str) -> List[int]:
        g = goal[-self.goal_max :] if len(goal) > self.goal_max else goal
        return [self.vocab.get(ch, UNK) for ch in g]

    @torch.no_grad()
    def sample(
        self,
        goal: str,
        k: int = 8,
        temp: float = 1.0,
        sample_seed: Optional[int] = None,
        file: str = "",
        decl: str = "",
        maxt: int = TAC_MAX,
        filter_forbidden: bool = True,
    ) -> List[Tuple[str, float]]:
        """Sample up to `k` deduplicated tactics sorted by descending cumulative log-prob."""
        if k <= 0:
            return []
        if sample_seed is not None:
            sd = zlib.crc32(f"{sample_seed}|{file}|{decl}".encode("utf-8"))
            torch.manual_seed(sd)
            if self.dev.type == "cuda":
                torch.cuda.manual_seed_all(sd)

        prompt = self._encode_goal(goal) + [SEP]
        ids = torch.tensor([prompt] * k, dtype=torch.long, device=self.dev)
        lp = torch.zeros(k, dtype=torch.float32, device=self.dev)
        done = torch.zeros(k, dtype=torch.bool, device=self.dev)
        outs: List[torch.Tensor] = []

        use_amp = self.dev.type == "cuda"
        for _ in range(maxt):
            with torch.autocast(self.dev.type, dtype=torch.bfloat16, enabled=use_amp):
                logits = self.model(ids)[:, -1].float()
            logp = torch.log_softmax(logits, dim=-1)
            if k == 1 or temp <= 0.0:
                nxt = logp.argmax(dim=-1)
            else:
                probs = torch.softmax(logits / temp, dim=-1)
                nxt = torch.multinomial(probs, 1)[:, 0]
                nxt[0] = logp[0].argmax()
            nxt = torch.where(done, torch.full_like(nxt, EOS), nxt)
            lp = lp + torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0])
            outs.append(nxt)
            done = done | (nxt == EOS)
            ids = torch.cat([ids, nxt[:, None]], dim=1)
            if bool(done.all()):
                break

        res: dict[str, float] = {}
        for row, score in zip(torch.stack(outs, dim=1).tolist(), lp.tolist()):
            if EOS not in row:
                continue
            body = row[: row.index(EOS)]
            if any(tok in (PAD, SEP, UNK) for tok in body):
                continue
            tac = "".join(self.inv.get(tok, "") for tok in body).strip()
            if not tac:
                continue
            if filter_forbidden and has_forbidden_tactic(tac):
                continue
            if tac not in res or res[tac] < score:
                res[tac] = float(score)
        return sorted(res.items(), key=lambda x: -x[1])
