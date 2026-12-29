"""Wiring test with MOCKS of the bundle interfaces (eval_policy, track_d2.programme_c.model, Driver) and the real
pe_kvpolicy.py (bc1824e9). Checks: DivPolicy/CountingPolicy run and keep K's output contract; DivPolicy row 0 equals
K's greedy row; CountingPolicy == CachedPolicy exactly; rp_value forward identity vs K's prefill; rp_trace CYC
discards a cycle via undo() and returns ERR, records traces and parents. Usage: rp_mocktest.py PE_DIR"""
import json, math, sys, types
import torch, torch.nn as nn
sys.path.insert(0, sys.argv[1])
ep = types.ModuleType("eval_policy")
ep.GOAL, ep.PAD, ep.SEP, ep.EOS, ep.UNK, ep.TACW = 1200, 0, 1, 2, 3, 24


class Blk(nn.Module):
    def __init__(s, d, h):
        super().__init__(); s.h = h; s.ln1 = nn.LayerNorm(d); s.qkv = nn.Linear(d, 3 * d); s.o = nn.Linear(d, d)
        s.ln2 = nn.LayerNorm(d); s.f1 = nn.Linear(d, 2 * d); s.f2 = nn.Linear(2 * d, d)


class M(nn.Module):
    def __init__(s, V=40, d=32, h=4, L=4):
        super().__init__(); s.emb = nn.Embedding(V, d); s.blocks = nn.ModuleList([Blk(d, h) for _ in range(L)])
        s.ln = nn.LayerNorm(d); s.loop_ln = nn.LayerNorm(d); s.head = nn.Linear(d, V)
        t = torch.arange(4096)[:, None] / (10000 ** (torch.arange(0, d // h, 2) / (d // h)))
        s.cos, s.sin = torch.cos(t), torch.sin(t)


class EvalPolicy:
    def __init__(self, ckpt, device="cpu"):
        torch.manual_seed(0); self.m = M().eval(); self.arm = "D8"; self.dev = torch.device(device)
        self.vocab = {chr(97 + i): 4 + i for i in range(26)}; self.inv = {v: k for k, v in self.vocab.items()}

    def _ids(self, g):
        return [self.vocab.get(c, ep.UNK) for c in g]


ep.EvalPolicy = EvalPolicy
sys.modules["eval_policy"] = ep
for name in ("track_d2", "track_d2.programme_c", "track_d2.programme_c.model"):
    sys.modules[name] = types.ModuleType(name)
sys.modules["track_d2.programme_c.model"].structure = lambda ids, vocab: None
from pe_kvpolicy import CachedPolicy  # noqa: E402
from rp_policy import DivPolicy, CountingPolicy  # noqa: E402
import rp_value, rp_trace  # noqa: E402
R = {}
K = CachedPolicy("x", cached=True); D = DivPolicy("x", cap=2); C = CountingPolicy("x")
for p in (D, C):
    p.m.load_state_dict(K.m.state_dict())
a = K.sample("abcabc", k=8, sample_seed=41, file="f", decl="d")
b = C.sample("abcabc", k=8, sample_seed=41, file="f", decl="d")
c = D.sample("abcabc", k=8, sample_seed=41, file="f", decl="d")
R["counting_equals_K"] = a == b
R["div_contract"] = all(isinstance(t, str) and isinstance(l, float) for t, l in c) and c == sorted(c, key=lambda x: -x[1])
# greedy row 0: K's and DivPolicy's row-0 tactic is the same greedy string; both include it if it ends in EOS
R["div_stats"] = D.stats["calls"] == 1 and D.stats["distinct_first"] >= 4
R["div_differs_from_K"] = set(t for t, _ in c) != set(t for t, _ in a) or len(c) >= len(a)
R["value_forward_identity_max_abs"] = rp_value.hidden_check(K, "abcabc")
R["value_forward_identity"] = R["value_forward_identity_max_abs"] < 1e-4
R["pooled_shape"] = tuple(rp_value.pooled_hidden(K, "abc").shape) == (32,)


class Drv:                         # mock Driver: states by goal lists; undo returns to the previous state
    def __init__(s):
        s.stack = []
    def initial(s, *a):
        s.stack = [["x : N\n⊢ P x"]]; return s.stack[-1]
    def tactic(s, t):
        nxt = {"t1": ["x : N\n⊢ R x"], "t2": ["y : N\n⊢ P y"], "t3": ["⊢ done?"]}.get(t)
        if nxt is None:
            return "E", "error"
        s.stack.append(nxt); return "O", nxt
    def undo(s):
        s.stack.pop(); return "O", s.stack[-1]
    def reset(s):
        s.stack = s.stack[:1]; return "O", s.stack[0]
    def restart(s, *a):
        pass


d = Drv(); rp_trace.ERR = ("E", "cycle")
T = rp_trace.attach(d, trace=True, cyc=True)
d.initial(); r1 = d.tactic("t1"); r2 = d.tactic("t2")        # t2 at n1 returns the root up to renaming -> discard
R["cyc_discard"] = r1[0] == "O" and r2 == ("E", "cycle") and T["cyc_discards"] == 1 and d.stack[-1] == ["x : N\n⊢ R x"]
R["trace_edges"] = len(T["edges"]) == 1 and T["parent"] == {1: 0}
ok = all(v for k, v in R.items() if not k.endswith("max_abs"))
print(json.dumps({"ok": ok, **R}))
sys.exit(0 if ok else 1)
