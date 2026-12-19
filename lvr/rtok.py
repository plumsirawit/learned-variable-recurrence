"""R-tok stage 1 tokenizers (reports/prover/rtok_protocol.md).

All tokenizers map text <-> ids >= 4 (0..3 = PAD, SEP, EOS, UNK as in train_tacgen.py) and expose
  .vocab (dict token-string -> id, so len(vocab) + 4 = model vocab size), .encode(text) -> [ids], .decode(ids) -> text,
  .save(dir) / load(dir).

LexTok: deterministic Lean-native tokenization (lvr/leanlex.py).
  units: SYM (fixed table, then any codepoint seen in train), ID (top-V closed vocab), NUM (frequent numerals),
         HYG, FIELD, NL+indent. OOV ID / NUM / STR are spelled as  B< piece... B>  where pieces are frequent
         '.'/'_'-separated parts, else characters.
  spacing: a deterministic rule decides whether a space precedes each unit; the token SPF flips it (lossless for
         single spaces; runs of spaces collapse to one, measured by roundtrip()).
BPETok: byte-level BPE (HF `tokenizers`) trained on the same text, wrapped to the same interface.
"""
import collections
import json
import os
import re
from pathlib import Path

from lvr.leanlex import lex

NSPECIAL = 4
NOSP_AFTER = set("( [ ⟨ { ⦃ ↑ ⇑ ¬ ! @ # ‹ ⌊ ⌈".split())
NOSP_BEFORE = set(") ] ⟩ } ⦄ , › ⌋ ⌉ ⁻¹ . ; `".split())


def space_rule(prev, cur):
    """Default 'space before cur' given the previous unit (kind, text); kinds: NL HYG FIELD SYM W (word)."""
    if prev is None:
        return False
    pk, pt = prev
    ck, ct = cur
    if pk == "NL" or ck == "NL" or ck in ("HYG", "FIELD"):
        return False
    if pt in NOSP_AFTER or ct in NOSP_BEFORE or "‖" in (pt, ct):
        return False
    if pt in (".", "?", "`", "-") and ck != "SYM":
        return False
    if (pt, ct) in (("<", "|"), ("-", "-")):
        return False
    return True


def units(text):
    """text -> list of (kind, text, space_before)."""
    out, sp = [], False
    for k, t in lex(text):
        if k == "SP":
            sp = True
            continue
        if k == "NL":
            out.append(("NL", t, sp))
        elif k in ("ID", "NUM", "STR"):
            out.append((k, t, sp))
        elif k in ("HYG", "FIELD"):
            out.append((k, t, sp))
        else:
            out.append(("SYM", t, sp))
        sp = False
    return out


def rule_kind(k):
    return k if k in ("NL", "HYG", "FIELD", "SYM") else "W"


PIECE = re.compile(r"[._]|[^._]+")
# deterministic identifier segmentation (seg mode): separators, CamelCase words, lowercase runs, digits,
# subscripts/superscripts, primes; every codepoint is covered (final catch-all), so it is lossless.
SEG = re.compile(r"[._]|[A-Z][a-z]+|[A-Z]+(?![a-z])|[a-z]+|[0-9]+|[\u2080-\u209c]+|[\u00b2\u00b3\u00b9\u2070-\u207f]+|'+|[!?]|.", re.S)


class LexTok:
    def __init__(self, vocab, meta):
        self.vocab, self.meta = vocab, meta
        self.inv = {i: s for s, i in vocab.items()}

    @classmethod
    def build(cls, texts, n_id=16000, n_piece=2000, n_num=500, min_char=20, seg=False):
        ids, nums, syms, pieces, chars, nls = (collections.Counter() for _ in range(6))
        for tx in texts:
            for k, t, _ in units(tx):
                if k == "ID":
                    ids[t] += 1
                elif k == "NUM":
                    nums[t] += 1
                elif k == "SYM" or k in ("HYG", "FIELD"):
                    syms[(k, t)] += 1
                elif k == "NL":
                    nls[t] += 1
            for ch in tx:
                chars[ch] += 1
        keep_ids = {t for t, _ in ids.most_common(n_id)}
        for t, c in ids.items():
            if t not in keep_ids:
                for j, p in enumerate((SEG if seg else PIECE).findall(t)):
                    pieces[("Q:" if (seg and j) else "P:") + p] += c
        toks = ["SPF", "B<", "B>"]
        toks += [f"{k[0]}:{t}" for (k, t), c in syms.items() if c >= 5]          # S:/H:/F: fixed + seen symbols
        toks += [f"L:{len(t) - 1}" for t, c in nls.items() if c >= 5]           # newline + indent width
        toks += [f"I:{t}" for t, _ in ids.most_common(n_id)]
        toks += [f"N:{t}" for t, _ in nums.most_common(n_num)]
        toks += [t for t, _ in pieces.most_common(n_piece)]
        toks += [f"C:{ch}" for ch, c in chars.items() if c >= min_char]
        if seg:
            toks += [f"Q:{ch}" for ch, c in chars.items() if c >= min_char]
            toks += [f"P:{ch}" for ch, c in chars.items() if c >= min_char]
        toks = list(dict.fromkeys(toks))
        vocab = {s: i + NSPECIAL for i, s in enumerate(toks)}
        return cls(vocab, {"type": "lex", "n_id": n_id, "n_piece": n_piece, "n_num": n_num, "seg": seg})

    def _spell(self, t, out):
        v = self.vocab
        if self.meta.get("seg"):
            for j, p in enumerate(SEG.findall(t)):
                pre = "Q:" if j else "P:"
                if pre + p in v:
                    out.append(v[pre + p])
                else:
                    for jj, ch in enumerate(p):
                        out.append(v.get(("Q:" if (j or jj) else "P:") + ch, 3))
            return
        out.append(v["B<"])
        for p in PIECE.findall(t):
            if f"P:{p}" in v:
                out.append(v[f"P:{p}"])
            else:
                out.extend(v.get(f"C:{ch}", 3) for ch in p)
        out.append(v["B>"])

    def encode(self, text, spans=None):
        """spans: optional list; receives (start, end, identifier) token index ranges of ID lexemes (R-tok pointer arm)."""
        v, out, prev = self.vocab, [], None
        for k, t, sp in units(text):
            cur = (rule_kind(k), t)
            if space_rule(prev, cur) != sp:
                out.append(v["SPF"])
            st = len(out)
            if k == "NL":
                key = f"L:{len(t) - 1}"
                if key in v:
                    out.append(v[key])
                else:
                    out.append(v.get("L:0", 3)); out.extend([v.get("C: ", 3)] * (len(t) - 1))
            elif k == "ID" and f"I:{t}" in v:
                out.append(v[f"I:{t}"])
            elif k == "NUM" and f"N:{t}" in v:
                out.append(v[f"N:{t}"])
            elif k in ("ID", "NUM", "STR"):
                self._spell(t, out)
            else:
                key = f"{k[0]}:{t}"
                if key in v:
                    out.append(v[key])
                else:
                    out.extend(v.get(f"C:{ch}", 3) for ch in t)
            if spans is not None and k == "ID":
                spans.append((st, len(out), t))
            prev = cur
        return out

    def decode(self, ids):
        out, prev, flip, buf, inword = [], None, False, [], False

        def emit(kind, txt):
            nonlocal prev, flip
            if space_rule(prev, (kind, txt)) != flip:
                out.append(" ")
            out.append(txt); prev = (kind, txt); flip = False

        for i in ids:
            s = self.inv.get(i)
            if s is None:
                continue
            if s.startswith("Q:") and out:
                out.append(s[2:]); prev = (prev[0] if prev else "W", (prev[1] if prev else "") + s[2:])
            elif s == "SPF":
                flip = not flip
            elif s == "B<":
                inword, buf = True, []
            elif s == "B>":
                if inword:
                    emit("W", "".join(buf))
                inword = False
            elif inword:
                buf.append(s[2:])
            elif s.startswith("L:"):
                emit("NL", "\n" + " " * int(s[2:]))
            elif s.startswith(("I:", "N:", "P:")):
                emit("W", s[2:])
            elif s.startswith("S:"):
                emit("SYM", s[2:])
            elif s.startswith("H:"):
                emit("HYG", s[2:])
            elif s.startswith("F:"):
                emit("FIELD", s[2:])
            elif s.startswith("C:"):
                emit("SYM", s[2:])
        if inword and buf:
            emit("W", "".join(buf))
        return "".join(out)

    def save(self, d):
        Path(d, "tok.json").write_text(json.dumps({"meta": self.meta, "vocab": self.vocab}, ensure_ascii=False))


class BPETok:
    def __init__(self, tk, meta):
        self.tk, self.meta = tk, meta
        self.vocab = {s: i + NSPECIAL for s, i in tk.get_vocab().items()}

    @classmethod
    def build(cls, texts, size=16000):
        from tokenizers import Tokenizer, models, pre_tokenizers, decoders, trainers
        tk = Tokenizer(models.BPE())
        tk.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
        tk.decoder = decoders.ByteLevel()
        tk.train_from_iterator(texts, trainers.BpeTrainer(vocab_size=size, initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
        return cls(tk, {"type": "bpe", "size": size})

    def encode(self, text):
        return [i + NSPECIAL for i in self.tk.encode(text).ids]

    def decode(self, ids):
        return self.tk.decode([i - NSPECIAL for i in ids if i >= NSPECIAL])

    def save(self, d):
        self.tk.save(str(Path(d, "bpe.json")))
        Path(d, "tok.json").write_text(json.dumps({"meta": self.meta}))


def load(d):
    p = Path(d, "tok.json")
    if not p.exists():
        return None
    j = json.loads(p.read_text())
    if j["meta"]["type"] == "lex":
        return LexTok(j["vocab"], j["meta"])
    from tokenizers import Tokenizer
    return BPETok(Tokenizer.from_file(str(Path(d, "bpe.json"))), j["meta"])
