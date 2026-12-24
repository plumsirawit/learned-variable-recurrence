"""Independent local reconstruction of Ribeiro's invented ordered-goals fixture.

Written from the published written reference (proto-lean-corpus 7418877,
scripts/formalmath_review/goal_fixture.py) as authorized by the owner handoff
7a9b0ae. The fetched source is NOT executed; this module is Zahedi's own
implementation of the same wire format. Acceptance: the reconstructed byte
string must be 6,942 bytes with SHA-256 c7a35b6d…aefe9 before any parity claim.
Invented data only; no corpus inputs; no grants.
"""
import hashlib
import json

# Fixture-only token IDs above the Unicode range; raw characters use code points.
GSEP, SEP, EOS = range(0x110000, 0x110003)
ROW_FIELDS = {"goals", "goal_count", "goal_utf8_bytes", "tactic", "pair_id"}
TARGET_SHA256 = "c7a35b6d07a15b89620b8093796eecb4d6354398a4fcb9e41937f795693aefe9"
TARGET_BYTES = 6942
SCIENCE_COMMIT = "3d2d534914ac7ebd90ca8c3158f14289ebfc913685ff611ed9fb0f7d12d1179e"


def wire(value):
    """Compact ASCII JSON without key sorting (insertion order is part of the wire)."""
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def pair_identity(goals, tactic):
    return hashlib.sha256(wire([goals, tactic])).hexdigest()


def text_width(text):
    if not isinstance(text, str) or not text or "\0" in text:
        raise ValueError("text must be nonempty and contain no NUL")
    return len(text.encode("utf-8", errors="strict"))


def make_row(goals, tactic):
    if not isinstance(goals, list) or not goals:
        raise ValueError("ordered goal list required")
    widths = [text_width(goal) for goal in goals]
    text_width(tactic)
    row = {
        "goals": list(goals),
        "goal_count": len(goals),
        "goal_utf8_bytes": widths,
        "tactic": tactic,
        "pair_id": pair_identity(goals, tactic),
    }
    if len(goals) == 1:
        row["v1_id"] = pair_identity(goals[0], tactic)
    return row


def check_row(record):
    goals = record.get("goals")
    if not isinstance(goals, list) or type(record.get("goal_count")) is not int:
        raise ValueError("invalid goal array or count")
    if record["goal_count"] != len(goals):
        raise ValueError("goal count mismatch")
    widths = record.get("goal_utf8_bytes")
    if not isinstance(widths, list) or any(type(n) is not int for n in widths):
        raise ValueError("invalid UTF-8 length fields")
    expected = make_row(goals, record.get("tactic"))
    if set(record) not in (ROW_FIELDS, ROW_FIELDS | {"v1_id"}) or record != expected:
        raise ValueError("invalid length, field or identity")
    return expected


def row_tokens(record):
    record = check_row(record)
    out = []
    for index, goal in enumerate(record["goals"]):
        if index:
            out.append(GSEP)
        out.extend(map(ord, goal))
    out.append(SEP)
    out.extend(map(ord, record["tactic"]))
    out.append(EOS)
    return out


def invented_examples():
    """The nine invented examples, in the published order (data specified by the reference)."""
    return {
        "unicode": make_row(["x : ℕ\n⊢ x + 0 = x"], "simp"),
        "two-case-goals": make_row(
            ["case inl\nh : p\n⊢ p ∨ q", "case inr\nh : q\n⊢ p ∨ q"],
            "first | left | right",
        ),
        "one-goal-blank-line": make_row(["h : a = b\n\n⊢ b = a"], "exact h.symm"),
        "one-goal-line": make_row(["h : a = b\n⊢ b = a"], "exact h.symm"),
        "two-ordered-goals": make_row(["h : a = b", "⊢ b = a"], "exact h.symm"),
        "unicode-inequality": make_row(
            ["f : ℝ → ℝ\n⊢ ∀ ε > 0, ∃ δ > 0, |x| < δ → |f x| < ε"], "intro ε hε"
        ),
        "composed": make_row(["é : ℕ\n⊢ é = é"], "rfl"),
        "decomposed": make_row(["e\u0301 : ℕ\n⊢ e\u0301 = e\u0301"], "rfl"),
        "literal-marker": make_row(["⊢ GSEP = GSEP", "⊢ True"], "rfl"),
    }


def invented_rejections(base, split):
    """The twelve invented malformed rows, in the published order."""
    return {
        "length-mismatch": dict(base, goal_utf8_bytes=[17]),
        "boolean-length": dict(base, goal_utf8_bytes=[True]),
        "count-mismatch": dict(base, goal_count=2),
        "boolean-count": dict(base, goal_count=True),
        "empty-array": dict(base, goals=[], goal_count=0, goal_utf8_bytes=[]),
        "empty-goal": dict(base, goals=[""], goal_utf8_bytes=[0]),
        "trailing-empty": dict(
            split, goals=[split["goals"][0], ""], goal_utf8_bytes=[9, 0]
        ),
        "nul": dict(base, goals=["a\0b"], goal_utf8_bytes=[3]),
        "surrogate": dict(base, goals=["\ud800"], goal_utf8_bytes=[3]),
        "stale-pair-id": dict(base, goals=[base["goals"][0].replace("x", "y")]),
        "multigoal-v1-id": dict(split, v1_id=base["v1_id"]),
        "single-goal-missing-v1-id": {k: v for k, v in base.items() if k != "v1_id"},
    }


def self_checks(records, rejected):
    """Zahedi's own verification of the reconstruction (mirrors the published checks)."""
    for name, row in rejected.items():
        try:
            check_row(json.loads(wire(row)))
        except ValueError:
            continue
        raise AssertionError("negative fixture accepted: " + name)
    for name, row in records.items():
        readback = check_row(json.loads(wire(row)))
        assert readback == row, name
        tokens = row_tokens(readback)
        assert tokens.count(GSEP) == row["goal_count"] - 1 and tokens[-1] == EOS, name
        boundary = tokens.index(SEP)
        rebuilt = [[]]
        for token in tokens[:boundary]:
            if token == GSEP:
                rebuilt.append([])
            else:
                rebuilt[-1].append(chr(token))
        assert ["".join(goal) for goal in rebuilt] == row["goals"], name
        assert "".join(map(chr, tokens[boundary + 1:-1])) == row["tactic"], name
    for text, separator in (("one-goal-blank-line", "\n\n"), ("one-goal-line", "\n")):
        merged = records[text]
        split = records["two-ordered-goals"]
        assert separator.join(merged["goals"]) == separator.join(split["goals"]), text
        assert merged["pair_id"] != split["pair_id"], text
        assert row_tokens(merged) != row_tokens(split), text
    assert records["composed"]["pair_id"] != records["decomposed"]["pair_id"]
    assert records["unicode"]["pair_id"] != records["unicode"]["v1_id"]


def build_fixture():
    """Returns (raw_bytes, summary_dict) for the reconstructed fixture."""
    records = invented_examples()
    base = records["unicode"]
    split = records["two-ordered-goals"]
    rejected = invented_rejections(base, split)
    self_checks(records, rejected)
    fixture = {
        "schema": "formalmath-invented-ordered-goals-fixture-v2",
        "science_commit": SCIENCE_COMMIT,
        "synthetic": True,
        "grants": 0,
        "uses": [],
        "training": False,
        "release": False,
        "fixture_token_ids": {"GSEP": GSEP, "SEP": SEP, "EOS": EOS},
        "valid": {k: {"row": row, "tokens": row_tokens(row)} for k, row in records.items()},
        "reject": rejected,
    }
    raw = wire(fixture) + b"\n"
    summary = {
        "valid": len(fixture["valid"]),
        "rejected": len(fixture["reject"]),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    return raw, summary


def parity_report():
    raw, summary = build_fixture()
    summary["target_bytes"] = TARGET_BYTES
    summary["target_sha256"] = TARGET_SHA256
    summary["bytes_match"] = len(raw) == TARGET_BYTES
    summary["sha256_match"] = summary["sha256"] == TARGET_SHA256
    summary["parity"] = summary["bytes_match"] and summary["sha256_match"]
    return raw, summary


if __name__ == "__main__":
    _, summary = parity_report()
    print(json.dumps(summary, sort_keys=True))
