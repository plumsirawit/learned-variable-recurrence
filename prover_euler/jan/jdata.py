"""January pretraining data layer (Eigen's runner-prep note, 31 Dec 2026, section 2.5). Private data, public code.

Model text (ATOM v1.1 view, Science's corpus-builder spec section 2): goal = "\n".join(goals_before), tactic = tactic.strip();
rows with an empty goal list or empty tactic are dropped. Sequence = [projected goal] SEP [tactic] EOS, characters.

Target-preserving projection (director note 2026-12-30 section 2, Addendum 3; window W = 1,200 characters), version tp1:
  * len(goal) <= W: unchanged.
  * otherwise, on the joined text: the first goal's target T = the FIRST line starting with the turnstile "⊢ " plus its
    indented continuation lines (multi-line targets stay whole); its local context C = everything before T (case tag
    and hypotheses of the first goal). Later goals are dropped. Defined on the joined text so the search policy, which
    receives the driver's newline-joined goals, applies exactly the same function (project_text).
  * len(T) > W: the row is DROPPED (target alone exceeds the window).
  * len(C) + len(T) <= W: C + T.
  * else: whole lines from the start of C and whole lines from the end of C, filling the remaining budget
    (W - len(T) - len(MARK)) half from each end (unused budget of one side goes to the other), joined by MARK = "⋯\n".
Rows that fit are byte-identical to today's view; nothing else changes.

Rows whose tactic exceeds 192 characters are dropped (ATOM v1.1 step 2 cap, the model's tactic window and the search's
192-token generation cap). Hygiene and holdout (Plum / Cobra, 1 Jan): rows flagged initial_true_variant, explicit_no_op, within_variant_exact_repeat or
numina_competition_family_holdout (642 clusters, 562 families; superset of the 579 shared clusters) are excluded, from data
columns (v0.6.1) or the sparse overlay joined on (source_path, row_in_shard) (v0.6 freeze-01). Further exclusions (all
configs, redundant guard): rows whose problem_cluster_id is in the cross-config Numina holdout (the 579 Numina clusters
that also occur in another configuration; list built by v06_probe-style scan and stored privately), rows in the dev-NLL
holdout bucket (stable hash of problem_cluster_id), duplicate inlined helpers (is_duplicate_helper). Mathlib: train
split only (the dev panel's files are all in the historical validation split; checked). nemotron_cc_by_sa: never read.

Within-config weights: sqrt-family. Row weight = 1/sqrt(n_f), n_f = rows of family_id after exclusions, so a family's total
weight is sqrt(n_f), uniform within the family. computational_certs: family total weight sqrt(original_family_size), spread
uniformly over its active rows. Mathlib (no family_id): uniform per row.
Across configs: shares of SUPERVISED characters (tactic + EOS) from a JSON weight map; config draw probability
p_c ∝ share_c / E_w[sup chars per row | c] (E from the audit)."""
import glob
import hashlib
import json
import os
import pickle
import re
from collections import deque

import numpy as np

PERMISSIVE_V06 = ["computational_certs", "formalpedia_core", "goedel_v2", "lwm_filtered", "mathlib", "nemotron_cc_by",
                  "numina", "stp_lean", "workbook"]
PERMISSIVE = PERMISSIVE_V06 + ["research_libs", "left_to_solve"]      # v0.6.1: 11 permissive configurations
FORBIDDEN = {"nemotron_cc_by_sa"}


def permissive_configs(root):
    """The permissive configurations present under root (9 for v0.6, 11 for v0.6.1); never nemotron_cc_by_sa."""
    return [c for c in PERMISSIVE if config_files(root, c)]
W_DEFAULT = 1200
TAC_MAX = 192          # rows with longer tactics are dropped (ATOM 192 cap; model tactic window; search cap)
MARK = "⋯\n"
TP_VERSION = "tp1"
IDENT = re.compile(r"[A-Za-z_\u0370-\u03ff\u1f00-\u1fff][\w'.!?\u2080-\u209c]*")
DEV_BUCKET_MOD = 10000          # dev-NLL holdout: clusters with stable_hash % MOD == 0 (about 0.01% of clusters)
COLS = ["tactic", "goals_before", "family_id", "problem_cluster_id", "is_duplicate_helper"]
# Hygiene + holdout flags (Cobra's v0.6.1 overlay; Plum, 1 Jan): a row is excluded if ANY is true. In v0.6.1 the flags are
# data columns with these names; for v0.6 freeze-01 they come from the sparse overlay joined on (source_path, row_in_shard).
EXCL_FLAGS = ["initial_true_variant", "explicit_no_op", "within_variant_exact_repeat", "numina_competition_family_holdout"]


def load_overlay(overlay_dir, cfg, flags=EXCL_FLAGS):
    """{source_path: set(row_in_shard)} of rows the overlay flags with any of `flags` (empty dict if no overlay)."""
    if not overlay_dir:
        return {}
    import pyarrow.parquet as pq
    f = os.path.join(overlay_dir, f"{cfg}.parquet")
    if not os.path.exists(f):
        return {}
    t = pq.read_table(f).to_pydict()
    out = {}
    for i in range(len(t["source_path"])):
        if any(t[k][i] for k in flags if k in t):
            out.setdefault(t["source_path"][i], set()).add(t["row_in_shard"][i])
    return out


def data_fingerprint(root, cfgs):
    """sha256 over (relative path, byte size) of every training parquet of cfgs: ties an aux table set to the exact data
    tree it was audited on (a replace-in-place of the data root changes it)."""
    h = hashlib.sha256()
    for c in sorted(cfgs):
        for f in config_files(root, c):
            h.update(f"{rel_source_path(root, f)}\t{os.path.getsize(f)}\n".encode())
    return h.hexdigest()


def overlay_digest(overlay_dir):
    """sha256 of the overlay's SHA256SUMS file (None without overlay)."""
    if not overlay_dir:
        return None
    return hashlib.sha256(open(os.path.join(overlay_dir, "SHA256SUMS"), "rb").read()).hexdigest()


def rel_source_path(root, f):
    return os.path.relpath(f, root)


def stable_hash(s):
    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), "little")


def in_dev_bucket(cluster):
    return cluster is not None and stable_hash(cluster) % DEV_BUCKET_MOD == 0


def config_files(root, cfg):
    assert cfg not in FORBIDDEN, cfg
    if cfg == "mathlib":
        return [os.path.join(root, "data", "mathlib", "freeze-01", "train.parquet")]
    return sorted(glob.glob(os.path.join(root, "data", cfg, "freeze-01", "train*.parquet")))


def split_first_target(s):
    """(context, target, rest) of a newline-joined goal text: target = the FIRST line starting with the turnstile plus
    the indented continuation lines after it (Lean pretty-prints multi-line targets indented); context = everything
    before it (the first goal's case tag and hypotheses); rest = everything after (further goals)."""
    lines = s.split("\n")
    for i, ln in enumerate(lines):
        if ln.startswith("⊢ ") or ln == "⊢":
            j = i + 1
            while j < len(lines) and lines[j][:1] in (" ", "\t"):
                j += 1
            ctx = "\n".join(lines[:i]); tgt = "\n".join(lines[i:j])
            return (ctx + "\n" if i else ""), tgt, "\n".join(lines[j:])
    return None, None, None


def project_text(s, W=W_DEFAULT):
    """Target-preserving projection of a newline-joined goal text. Returns (text, status), status fit|proj|drop.
    Used identically by training (on "\n".join(goals_before)) and by the search policy (on the driver's goal text)."""
    if len(s) <= W:
        return s, "fit"
    C, T, _ = split_first_target(s)
    if T is None:                     # no turnstile line: keep the tail (old behaviour)
        return s[-W:], "proj"
    if len(T) > W:
        return None, "drop"
    if len(C) + len(T) <= W:
        return C + T, "proj"
    if len(T) + len(MARK) > W:        # no room for the omission marker (len(T) in {W-1, W}): intact target alone, <= W
        return T, "proj"              # (Georgie, 3fb61070: MARK + T would give W+1 / W+2 and overflow the rope window)
    budget = W - len(T) - len(MARK)
    lines = C.splitlines(keepends=True)
    head, tail, hb, tb = [], [], budget // 2, budget - budget // 2
    i, j = 0, len(lines) - 1
    used_h = 0
    while i <= j and used_h + len(lines[i]) <= hb:
        head.append(lines[i]); used_h += len(lines[i]); i += 1
    tb += hb - used_h
    used_t = 0
    while j >= i and used_t + len(lines[j]) <= tb:
        tail.append(lines[j]); used_t += len(lines[j]); j -= 1
    left = budget - used_h - used_t                   # leftover goes back to the head side
    while i <= j and len(lines[i]) <= left:
        head.append(lines[i]); left -= len(lines[i]); i += 1
    return "".join(head) + MARK + "".join(reversed(tail)) + T, "proj"


def project(goals, W=W_DEFAULT):
    return project_text("\n".join(goals), W)


def tactic_idents(tac):
    return set(IDENT.findall(tac))


def load_vocab(path):
    return json.load(open(path))


def encode(goal, tac, vocab, UNK=3, SEP=1, EOS=2):
    g = [vocab.get(ch, UNK) for ch in goal]
    t = [vocab.get(ch, UNK) for ch in tac]
    return np.array(g + [SEP] + t + [EOS], dtype=np.int16), len(g) + 1


class ConfigStream:
    """Infinite weighted stream over one config's train shards. A pass visits every row group once in a fresh random
    order; each eligible row is accepted with probability w_row / w_max (Bernoulli thinning, so every pass is an unbiased
    weighted sample); accepted rows of a row group are shuffled. All state is picklable (exact resume)."""

    def __init__(self, root, cfg, fam_sizes, excl_clusters, seed, W=W_DEFAULT, certs_orig=None, overlay_dir=None):
        import pyarrow.parquet as pq
        self.pq = pq
        self.cfg, self.W = cfg, W
        self.files = config_files(root, cfg)
        self.rgs, self.rg_off = [], {}
        for fi, f in enumerate(self.files):
            md = pq.ParquetFile(f).metadata; off = 0
            for g in range(md.num_row_groups):
                self.rgs.append((fi, g)); self.rg_off[(fi, g)] = off; off += md.row_group(g).num_rows
        if overlay_dir and "numina_competition_family_holdout" in pq.ParquetFile(self.files[0]).schema_arrow.names:
            raise ValueError(f"{cfg}: data carries inline hygiene/holdout flags (v0.6.1); the v0.6 sparse overlay "
                             "must not be joined onto it (drop --overlay)")
        ovl = load_overlay(overlay_dir, cfg)
        self.ovl = {fi: ovl.get(rel_source_path(root, f), set()) for fi, f in enumerate(self.files)}
        self.fam, self.excl, self.certs_orig = fam_sizes, excl_clusters, certs_orig
        self.rng = np.random.default_rng(seed)
        self.pass_idx, self.order, self.cur, self.pending = -1, [], 0, deque()
        self.wmax = self._wmax()
        self.stats = {"rows_read": 0, "accepted": 0, "dropped_target": 0}

    def _wmax(self):
        if self.cfg == "mathlib":
            return 1.0
        if self.cfg == "computational_certs":
            return max(np.sqrt(o) / n for (o, n) in self.certs_orig.values())
        return 1.0 / np.sqrt(min(self.fam.values()))

    def _row_weight(self, fam):
        if self.cfg == "mathlib":
            return 1.0
        if self.cfg == "computational_certs":
            o, n = self.certs_orig[fam]
            return np.sqrt(o) / n
        return 1.0 / np.sqrt(self.fam.get(fam, 1))

    def _load_next_rg(self):
        if self.cur >= len(self.order):
            self.pass_idx += 1
            self.order = list(self.rng.permutation(len(self.rgs)))
            self.cur = 0
        fi, g = self.rgs[self.order[self.cur]]; self.cur += 1
        pf = self.pq.ParquetFile(self.files[fi])
        names = pf.schema_arrow.names
        cols = [c for c in COLS + EXCL_FLAGS if c in names]
        t = pf.read_row_group(g, columns=cols).to_pydict()
        n = len(t["tactic"])
        off, ovl = self.rg_off[(fi, g)], self.ovl[fi]
        flagcols = [k for k in EXCL_FLAGS if k in t]
        self.stats["rows_read"] += n
        u = self.rng.random(n)
        out = []
        for i in range(n):
            tac = (t["tactic"][i] or "").strip(); goals = t["goals_before"][i]
            if not tac or not goals or len(tac) > TAC_MAX:
                continue
            if "is_duplicate_helper" in t and t["is_duplicate_helper"][i]:
                continue
            if (off + i) in ovl or any(t[k][i] for k in flagcols):
                continue
            cl = t["problem_cluster_id"][i] if "problem_cluster_id" in t else None
            if cl is not None and (cl in self.excl or in_dev_bucket(cl)):
                continue
            fam = t["family_id"][i] if "family_id" in t else None
            if u[i] * self.wmax >= self._row_weight(fam):
                continue
            s, st = project(goals, self.W)
            if st == "drop":
                self.stats["dropped_target"] += 1
                continue
            out.append((s, tac))
        perm = self.rng.permutation(len(out))
        self.pending.extend(out[k] for k in perm)
        self.stats["accepted"] += len(out)

    def next(self):
        while not self.pending:
            self._load_next_rg()
        return self.pending.popleft()

    def state(self):
        return {"rng": self.rng.bit_generator.state, "pass": self.pass_idx, "order": list(self.order), "cur": self.cur,
                "pending": list(self.pending), "stats": dict(self.stats)}

    def load_state(self, s):
        self.rng.bit_generator.state = s["rng"]; self.pass_idx = s["pass"]; self.order = list(s["order"])
        self.cur = s["cur"]; self.pending = deque(s["pending"]); self.stats = dict(s["stats"])


class MixStream:
    """Draws a config by p_c, takes that config's next row, encodes it, and passes it through a shuffle buffer.
    batch(B) returns B encoded examples. state()/load_state() capture everything (exact resume)."""

    def __init__(self, root, weights_json, aux_dir, vocab, seed, rank=0, buffer=16384, W=W_DEFAULT, overlay_dir=None):
        wj = json.load(open(weights_json))
        self.cfgs = [c for c in wj["shares"] if wj["shares"][c] > 0]
        fp = wj.get("data_fingerprint")
        if fp is not None and fp != data_fingerprint(root, wj.get("fingerprint_configs", self.cfgs)):
            raise ValueError("aux tables were audited on a different data tree (data_fingerprint mismatch): "
                             "rerun jaudit.py on this data root")
        for c in self.cfgs:
            assert c in PERMISSIVE and c not in FORBIDDEN, c
        excl = set(json.load(open(os.path.join(aux_dir, "excl_clusters.json")))["clusters"])
        sh = np.array([wj["shares"][c] for c in self.cfgs], dtype=np.float64)
        es = np.array([wj["mean_sup_chars_weighted"][c] for c in self.cfgs], dtype=np.float64)
        p = sh / es
        self.p = p / p.sum()
        self.vocab = vocab
        base = (seed * 1_000_003 + rank * 7919) % (2 ** 31)
        self.streams = {}
        for k, c in enumerate(self.cfgs):
            fam, certs = None, None
            if c not in ("mathlib", "computational_certs"):
                fam = pickle.load(open(os.path.join(aux_dir, f"fam_{c}.pkl"), "rb"))
            if c == "computational_certs":
                certs = pickle.load(open(os.path.join(aux_dir, "certs_orig.pkl"), "rb"))
            self.streams[c] = ConfigStream(root, c, fam, excl, base + 101 * (k + 1), W, certs, overlay_dir)
        self.rng = np.random.default_rng(base)
        self.buf, self.bufsize = [], buffer
        self.served = 0

    def _fill(self):
        while len(self.buf) < self.bufsize:
            c = self.cfgs[int(self.rng.choice(len(self.cfgs), p=self.p))]
            g, t = self.streams[c].next()
            self.buf.append(encode(g, t, self.vocab))

    def batch(self, B):
        self._fill()
        out = []
        for _ in range(B):
            i = int(self.rng.integers(len(self.buf)))
            out.append(self.buf[i])
            c = self.cfgs[int(self.rng.choice(len(self.cfgs), p=self.p))]
            g, t = self.streams[c].next()
            self.buf[i] = encode(g, t, self.vocab)
        self.served += B
        return out

    def state(self):
        return {"rng": self.rng.bit_generator.state, "buf": list(self.buf), "served": self.served,
                "streams": {c: s.state() for c, s in self.streams.items()}}

    def load_state(self, s):
        self.rng.bit_generator.state = s["rng"]; self.buf = list(s["buf"]); self.served = s["served"]
        for c, st in s["streams"].items():
            self.streams[c].load_state(st)
