"""Lean 4.37.0-rc2 / Mathlib 0c200c9b + Driver v2 wrapper and cold verifier for Programme I.

Standing rules enforced here:
  1. Hard SHA-256 prefix check on driver v2 body (`e7ca8fc10b8d3295`) before any REPL starts.
     The driver v2 body itself is private (never committed to git; stored at mode 700/600 on swart).
  2. Lean 4.37 compatibility shim (same semantics as prover_euler/pe_lean437.py):
     - Import header regex accepts `module`, `public import`, `meta import`, and `import`.
     - Cold verifier rewrites Lean 4.37 `declaration uses `sorry`` to `declaration uses 'sorry'`
       so sorry-counting never silently disables.
  3. Only cold full-file verification (`lake env lean`) counts as a verified solve.
  4. Structured outcome classification separates parse errors, execution errors, budget exhaustion,
     and infrastructure faults.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import tarfile
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Literal, Optional, Sequence, Tuple

EXPECTED_DRIVER_V2_SHA256_PREFIX = "e7ca8fc10b8d3295"
DEFAULT_LEAN_REPO = Path("/tmp/lvr-spongn/lean/prover")
DEFAULT_TOOLCHAIN_BIN = Path("/tmp/lvr-spongn/elan/toolchains/leanprover--lean4---v4.37.0-rc2/bin")
DEFAULT_DRIVER_V2_PATH = Path("/tmp/lvr-spongn/programme_i/private/driver_body_437_v2.lean")
DEFAULT_BUNDLE_TAR = Path("/tmp/lvr-spongn/bundle/driver_bundle.tar.gz")
DEFAULT_BUNDLE_EXTRACT_DIR = Path("/tmp/lvr-spongn/programme_i/private/bundle_evaldev")

IMPORT_437_RE = re.compile(r"^\s*((public\s+)?(meta\s+)?import\s+\S+|module\s*$)")
FORBIDDEN_TACTIC_TOKENS = ("sorry", "admit", "native_decide")

OutcomeClass = Literal[
    "verified",
    "unverified_close",
    "parse_error",
    "exec_error",
    "budget_exhausted",
    "infra_fault",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_driver_v2_file(
    driver_body_path: Path = DEFAULT_DRIVER_V2_PATH,
    expected_prefix: str = EXPECTED_DRIVER_V2_SHA256_PREFIX,
) -> Tuple[str, str]:
    """Read and strictly validate driver v2 SHA-256 prefix. Returns (body_text, full_sha256)."""
    p = Path(driver_body_path)
    if not p.is_file():
        raise FileNotFoundError(
            f"Driver v2 body not found at {p}. Relay private driver_body_437_v2.lean "
            f"(sha256 prefix {expected_prefix}) before running Lean 4.37 Stage 0 jobs."
        )
    raw = p.read_bytes()
    digest = sha256_bytes(raw)
    if not digest.startswith(expected_prefix):
        raise ValueError(
            f"Driver body SHA-256 mismatch at {p}: got {digest[:16]}, expected prefix {expected_prefix}. "
            "Refusing to run with non-v2 driver."
        )
    return raw.decode("utf-8"), digest


def has_forbidden_tactic(tactic: str) -> bool:
    """Reject sorry / admit / native_decide candidates before sending to Lean."""
    toks = set(re.findall(r"[A-Za-z_][\w?!']*", tactic))
    return bool(toks & set(FORBIDDEN_TACTIC_TOKENS))


def classify_lean_error(status: Optional[str], error_text: str = "") -> OutcomeClass:
    """Classify a non-closing Lean REPL step into parse_error / exec_error / infra_fault."""
    if status is None or status not in ("O", "C", "E"):
        return "infra_fault"
    if status == "E":
        low = error_text.lower()
        if any(k in low for k in ("expected token", "unexpected token", "parse error", "unknown tactic", "syntax")):
            return "parse_error"
        return "exec_error"
    return "budget_exhausted"


def normalize_lean437_sorry_output(text: str) -> str:
    """Normalize Lean 4.37 backtick-quoted `sorry` warnings to match cold-verifier counting."""
    return text.replace("declaration uses `sorry`", "declaration uses 'sorry'")


def apply_lean437_shim(search_mod: Any, mktemp_mod: Any, driver_body_text: str) -> None:
    """Bind driver v2 body and Lean 4.37 shim onto loaded evaldev modules without modifying disk files."""
    mktemp_mod.BODY = driver_body_text
    mktemp_mod._IMPORT = IMPORT_437_RE
    search_mod._IMPORT = IMPORT_437_RE

    def _run_norm(*args: Any, **kwargs: Any) -> subprocess.CompletedProcess:
        proc = subprocess.run(*args, **kwargs)
        for attr in ("stdout", "stderr"):
            val = getattr(proc, attr, None)
            if isinstance(val, str):
                setattr(proc, attr, normalize_lean437_sorry_output(val))
        return proc

    proxy = types.SimpleNamespace(**{n: getattr(subprocess, n) for n in dir(subprocess) if not n.startswith("__")})
    proxy.run = _run_norm
    search_mod.subprocess = proxy


def ensure_bundle_extracted(
    bundle_tar: Path = DEFAULT_BUNDLE_TAR,
    dest_dir: Path = DEFAULT_BUNDLE_EXTRACT_DIR,
) -> Path:
    """Extract private evaldev helper code into mode-700 scratch (never into the git repo)."""
    dest = Path(dest_dir)
    evaldev_dir = dest / "code" / "evaldev"
    if (evaldev_dir / "search.py").is_file():
        return dest
    dest.mkdir(parents=True, exist_ok=True)
    os.chmod(dest, 0o700)
    with tarfile.open(bundle_tar, "r:gz") as tf:
        members = [m for m in tf.getmembers() if m.name.startswith("code/evaldev/") or m.name.startswith("code/anc12/")]
        tf.extractall(path=dest, members=members)
    return dest


@dataclass(frozen=True)
class ReplayStepResult:
    tactic: str
    status: Optional[str]
    goals_after: Tuple[str, ...]
    error_text: str
    elapsed_s: float


@dataclass(frozen=True)
class ReplayResult:
    replayed_ok: bool
    closed_in_repl: bool
    cold_verified: bool
    outcome_class: OutcomeClass
    n_steps_attempted: int
    n_steps_accepted: int
    driver_sha_prefix: str
    steps: Tuple[ReplayStepResult, ...]
    infra_faults: int = 0
    elapsed_s: float = 0.0


def load_driver_v2_harness(
    driver_body_path: Path = DEFAULT_DRIVER_V2_PATH,
    bundle_tar: Path = DEFAULT_BUNDLE_TAR,
    extract_dir: Path = DEFAULT_BUNDLE_EXTRACT_DIR,
) -> Tuple[Any, Any, Any, str]:
    """Load (search_mod, mktemp_mod, driver_py_mod, full_sha256) with driver v2 & Lean 4.37 shim active."""
    body_text, full_sha = verify_driver_v2_file(driver_body_path)
    root = ensure_bundle_extracted(bundle_tar=bundle_tar, dest_dir=extract_dir)
    evaldev = str(root / "code" / "evaldev")
    if evaldev not in sys.path:
        sys.path.insert(0, evaldev)
    import driver_py  # type: ignore
    import mktemp  # type: ignore
    import search  # type: ignore

    apply_lean437_shim(search, mktemp, body_text)
    return search, mktemp, driver_py, full_sha
