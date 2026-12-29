"""prep.py encoding (bundle anc12/prep.py, same logic as pe_c1_finetune.encode_rows): goal = '\\n'.join(goals)
last 1,200 chars, tactic stripped, 192-code-point chunks, SEP between, EOS on the final chunk only."""
import numpy as np
GOAL, TACW, SEP, EOS, UNK = 1200, 192, 1, 2, 3


def lut(vocab):
    t = np.full(0x110000, UNK, dtype=np.int32)
    for ch, i in vocab.items():
        t[ord(ch)] = i
    return t


def ids_of(s, table):
    if not s:
        return np.empty(0, dtype=np.int32)
    return table[np.frombuffer(s.encode("utf-32-le"), dtype="<u4")].astype(np.int32)


def encode_pair(goals, tactic, table):
    """-> list of (ids, p) windows; p = first label position."""
    g = "\n".join(goals) if isinstance(goals, (list, tuple)) else goals
    t = tactic.strip()
    g_ids = ids_of(g[-GOAL:] if len(g) > GOAL else g, table)
    t_ids = ids_of(t, table)
    K = max(1, (len(t_ids) + TACW - 1) // TACW)
    out = []
    for k in range(K):
        chunk = t_ids[k * TACW:(k + 1) * TACW]
        ex = np.concatenate([g_ids, np.array([SEP], np.int32), chunk,
                             np.array([EOS], np.int32) if k == K - 1 else np.empty(0, np.int32)])
        out.append((ex, len(g_ids) + 1))
    return out
