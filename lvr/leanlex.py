"""Deterministic Lean-native lexer (R-tok prototype, 18 Dec 2026).

lex(text) -> list of (kind, text) with kinds:
  WS_NL  newline + indentation level (kept: Lean is layout-sensitive)
  ID     identifier, possibly dotted (Nat.succ_le_iff, h.1 -> ID 'h' + FIELD '.1')
  NUM    numeral (decimal, hex, scientific)
  STR    string / char literal
  SYM    operator / delimiter / unicode math symbol, longest match from a fixed table, else one codepoint
  HYG    hygienic marker (inst✝¹ -> ID 'inst' + HYG '✝¹')
Lossless: ''.join(text) == input, with spaces encoded as ' ' tokens of kind SP (runs of spaces collapse into one
token with its length). The lexer is total: any codepoint not otherwise matched becomes a one-char SYM.
"""
import re

MULTI = sorted("""<;> := ≠ ≤ ≥ → ← ↔ ⟨ ⟩ ∀ ∃ ∃! λ fun => ⊢ ∘ ∣ ∈ ∉ ⊆ ⊂ ∪ ∩ \\ ⁻¹ • ∑ ∏ ∫ ⨆ ⨅ ‖ ⌊ ⌋ ⌈ ⌉ ≃ ≅ ⥤ ⋙ ⟶ ≫ ↑ ⇑ ↥ ∞ ⊤ ⊥ ⊓ ⊔ ∧ ∨ ¬ × ⊗ ⊕ ∂ ∇ ≈ ≡ ≪ ∅ ⦃ ⦄ ‹ › ∘' <$> <*> >>= ++ :: -> <- <= >= != == && || ^^ %[ ![ #[ .. ... ⁅ ⁆ ∠ π ∫⁻ ∑' ∏'""".split(), key=len, reverse=True)
ID_START = r"[A-Za-z_α-ωΑ-Ωᴀ-ᶿ\U0001d400-\U0001d7ff℀-⅏]"
ID_REST = r"[A-Za-z0-9_'!?α-ωΑ-Ω₀-ₜᴀ-ᶿ\U0001d400-\U0001d7ff℀-⅏]"
TOK = re.compile("|".join([
    r"(?P<NL>\n[ ]*)",
    r"(?P<SP>[ ]+)",
    r"(?P<GUIL>«[^»]*»)",
    rf"(?P<ID>{ID_START}{ID_REST}*(?:\.{ID_START}{ID_REST}*)*)",
    r"(?P<FIELD>\.[0-9]+)",
    r"(?P<NUM>0x[0-9a-fA-F]+|[0-9]+(?:\.[0-9]+)?(?:e[+-]?[0-9]+)?)",
    r"(?P<STR>\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)')",
    r"(?P<HYG>✝[⁰¹²³⁴⁵⁶⁷⁸⁹]*)",
    "(?P<SYM>" + "|".join(re.escape(m) for m in MULTI) + r"|.)",
]), re.S)


def lex(text):
    out = []
    for m in TOK.finditer(text):
        k = m.lastgroup
        out.append(("ID" if k == "GUIL" else k, m.group()))
    return out


def unlex(toks):
    return "".join(t for _, t in toks)
