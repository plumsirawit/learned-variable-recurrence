#!/usr/bin/env python3
"""M4 v0: best-first proof search on held-out Mathlib theorems, plus independent file-level verification.

For each selected test file:
1. One Lean REPL runs the file in file mode with allTactics. Each test theorem's initial proof state is the
   proof state of its first tactic, in the right file context; the session stays open.
2. Best-first search per theorem. An expansion samples k tactics from the policy (temperature T, plus greedy) for
   the state's goals. On the atomic track, tactics whose head is not atomic-class are discarded. Each candidate
   runs in the REPL with a timeout. The priority is the cumulative tactic log-probability. Budget: max_exp
   expansions or max_s seconds per theorem.
3. Verification: the original proof (span from the first tactic's pos to the maximal endPos of the
   declaration's tactics) is replaced by the found tactics in a fresh copy of the file. The copy is compiled with
   `lake env lean`. Success requires exit code 0, no error, and no `sorry` warning anywhere in the file.
   (Axiom audit via #print axioms: TODO.)
Policy "none" = untrained baseline over the fixed automation list (portfolio); spec "policy" = run dir of
train_tacgen.py.
Usage: m4_search.py '{"policy": "/tmp/lvr-spongn/runs_m4/tg_atomic_s1", "track": "atomic", "files": 20, ...}'"""
import json
import math
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import os as _os
if _os.environ.get("LVR_CUDA_BLOCKING") == "1":     # Programme S (29 Dec): opt-in, default off. Blocking CUDA sync so
    import ctypes, glob as _glob                     # many shards waiting on one GPU sleep instead of spin; set before
    for _lib in _glob.glob(str(Path(sys.prefix) / "lib/python3*/site-packages/nvidia/cu*/lib/libcudart.so*")):   # any
        try:                                         # CUDA context exists. Results are unchanged (scheduling only).
            ctypes.CDLL(_lib).cudaSetDeviceFlags(4)  # cudaDeviceScheduleBlockingSync
            break
        except OSError:
            pass

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
from lvr.lean_repl import ENV, LEAN, Repl  # noqa: E402
import mathlib_dataset as MD  # noqa: E402
import trace_mathlib as TM  # noqa: E402


def strict_atomic(tac):
    return not (set(re.findall(r"[A-Za-z_][\w?!']*", tac)) & MD.AUTO)

SPEC = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].startswith("{") else {}
MATHLIB = TM.MATHLIB
DS = Path("/tmp/lvr-spongn/mathlib_ds")
PORTFOLIO = ["rfl", "simp", "aesop", "omega", "linarith", "norm_num", "decide", "ring", "exact?", "tauto",
             "positivity", "simp_all", "trivial", "assumption", "exact le_rfl"]


def file_states(R, rel):
    """Run the file in the REPL (allTactics); return ({decl_line: (proofState, first_pos, max_endpos)}, lines)."""
    src = MATHLIB / rel
    r = R._send({"path": str(src), "allTactics": True}, timeout=1800)
    lines = src.read_text().splitlines()
    di = TM.decl_index(lines)
    out = {}
    for t in r.get("tactics", []):
        ln = t["pos"]["line"]
        if ln >= len(di) or di[ln] is None:
            continue
        key = di[ln][2]
        pos, end = (t["pos"]["line"], t["pos"]["column"]), (t["endPos"]["line"], t["endPos"]["column"])
        if key not in out:
            out[key] = [t["proofState"], pos, end]
        else:
            out[key][2] = max(out[key][2], end)
    # keep only declarations whose whole proof is one top-level `:= by` block starting at the first tactic;
    # otherwise the first tactic's state is a subgoal (pattern-matching equations, `fun x => by ...`, `have` terms)
    top = {}
    for key, (ps, pos, end) in out.items():
        head = "\n".join(lines[key - 1:pos[0] - 1] + [lines[pos[0] - 1][:pos[1]]])
        if re.search(r":=\s*by\s*$", head) and not re.search(r"\|\s*[^|]*=>", head):
            top[key] = (ps, pos, end)
    if SPEC.get("states") == "prefix":
        top = prefix_states(R, lines, top)
    return top, lines


PREFIX_OK = set()


SETUP_F = None                                    # append-only setup log (Codex C00 accounting), set in main


def file_states_tx(R, rel, stage="initial", n_sel=None):
    """Codex C00 follow-up (18 Dec): file_states may itself span a REPL restart (e.g. a slow header times out), which
    would mix handles from a dead process with live ones. Build transactionally: if the epoch changes during the
    build, discard everything (incl. PREFIX_OK) and retry once from scratch; on a second failure the file is
    reported unavailable. Every attempt is logged to SETUP_F (one JSON line per setup/rebuild, also on failure);
    STATS is cleared by search(), so it is not the place for setup accounting. Stage "within" is already inside the
    search wall time (do not add it twice)."""
    t0 = time.monotonic(); e_start = R.n_restarts; status, states, lines, err, n_try = "unavailable", {}, [], None, 0
    try:
        for attempt in range(2):
            n_try += 1; e0 = R.n_restarts
            states, lines = file_states(R, rel)
            if R.n_restarts == e0:
                status = "ok"; break
            PREFIX_OK.clear(); states = {}
        return states, lines
    except Exception as e:
        status, err = "error", repr(e)[:300]; PREFIX_OK.clear()
        raise
    finally:
        if SETUP_F is not None:
            SETUP_F.write(json.dumps({"file": rel, "stage": stage, "s": round(time.monotonic() - t0, 2),
                                      "attempts": n_try, "epoch_changes": R.n_restarts - e_start, "selected": n_sel,
                                      "handles": len(states), "prefix": len(PREFIX_OK) if status == "ok" else 0,
                                      "status": status, "error": err}) + "\n")
            SETUP_F.flush()


def prefix_states(R, lines, top):
    """Harness v2 (18 Dec): allTactics proof states lack the file's own earlier declarations (track C finding).
    Re-create each start state in an environment built from the file prefix: elaborate the file chunk by chunk
    (cut at the blank line before each target declaration, so attributes/docstrings stay with their decl), then
    open the declaration header with `:= by sorry` in that environment. Falls back to the v1 state on failure."""
    PREFIX_OK.clear()
    env, prev, out = None, 0, {}
    for key in sorted(top):
        ps1, pos, end = top[key]
        cut = key - 1                                   # 0-based index of the decl line
        while cut > prev and lines[cut - 1].strip() != "":
            cut -= 1
        chunk = "\n".join(lines[prev:cut])
        if chunk.strip():
            req = {"cmd": chunk} if env is None else {"cmd": chunk, "env": env}
            r = R._send(req, timeout=1800)
            if "env" in r:
                env, prev = r["env"], cut
        if env is None:
            out[key] = top[key]; continue
        head = "\n".join(lines[cut:pos[0] - 1] + [lines[pos[0] - 1][:pos[1]]])
        r = R._send({"cmd": head + "\n  sorry", "env": env}, timeout=600)
        sor = r.get("sorries") or []
        errs = [m for m in r.get("messages", []) if m.get("severity") == "error"]
        if sor and not errs:
            out[key] = (sor[0]["proofState"], pos, end); PREFIX_OK.add(key)
        else:
            out[key] = top[key]
    return out


class PtrPolicy:
    """Pointer-generator policy (scripts/train_ptrgen.py): candidates are the top-K retrieved names for the
    current goal plus the goal's local hypotheses."""

    def __init__(self, run, device="cuda"):
        import torch
        import train_ptrgen as P
        import retrieve_premises as RP
        self.torch, self.P = torch, P
        self.sp = json.loads((Path(run) / "result.json").read_text())["spec"]
        self.vocab = json.loads((Path(run) / "vocab.json").read_text())
        self.inv = {i: ch for ch, i in self.vocab.items()}; self.nv = len(self.vocab) + 4
        self.dev = torch.device(device)
        s = self.sp
        self.m = P.PtrGen(self.nv, d=s.get("d", 320), L=s.get("L", 4), h=s.get("h", 8), ffn=s.get("ffn", 1280),
                          maxlen=P.ctx_maxlen(s)).to(self.dev)
        self.m.load_state_dict(torch.load(Path(run) / "weights.pt", map_location=self.dev)); self.m.eval()
        self.ret = RP.Retriever(s.get("retriever", "ret_v0"), device)
        self.ctx = (None, None)
        self.oracle = None                     # optional {(file, decl): [gold names]} for the oracle diagnostic

    def sample(self, goal, k, temp=1.0, maxt=160):
        f, d = self.ctx
        names = self.ret.topk([goal], self.sp.get("K", 32), [f] if f else None, [d] if d else None)[0]
        if self.oracle is not None:
            gold = self.oracle.get((f, d), [])
            names = list(dict.fromkeys(gold + names))[:self.sp.get("K", 32)]
        ex = self.P.encode_example(goal, None, names, self.vocab, self.sp)
        return self.P.sample(self.m, ex, self.vocab, self.inv, self.nv, self.dev, k=k, temp=temp, maxt=maxt)



class TDPolicy:
    """Science v2 / B1: read-only Track D E14 checkpoint (track-d-engineering 77fce70, extracted to
    /tmp/lvr-spongn/td_ref) in our search. Their prompt: alphabet.encode(goal)[-384:] + [SEP]; up to 128 generated
    tokens incl. END; PAD/SEP/invalid UTF-8/missing END = failed proposal. FP32 as in E14. Row 0 greedy."""

    def __init__(self, name, device="cuda", root="/tmp/lvr-spongn/track-d", ref="/tmp/lvr-spongn/td_ref"):
        import torch
        sys.path.insert(0, ref)
        from track_d.model import Config, Decoder
        from track_d.chars import read
        from track_d.train import PAD, SEP, END
        self.torch, self.PAD, self.SEP, self.END = torch, PAD, SEP, END
        z = torch.load(Path(root) / name / "last.pt", weights_only=True, map_location="cpu")
        if z["stats"]["step"] != z["spec"]["steps"] or z["stats"].get("contended"):
            raise ValueError("Track D checkpoint incomplete")
        self.dev = torch.device(device)
        self.m = Decoder(Config(**z["spec"]["config"])); self.m.load_state_dict(z["model"]); self.m.to(self.dev).eval()
        self.alpha = read(); self.ctx = (None, None)

    def sample(self, goal, k, temp=1.0, maxt=128):
        torch = self.torch
        prompt = self.alpha.encode(goal)[-384:] + [self.SEP]
        with torch.no_grad():
            ids = torch.tensor([prompt] * k, device=self.dev)
            lp = torch.zeros(k, device=self.dev); done = torch.zeros(k, dtype=torch.bool, device=self.dev); outs = []
            for _ in range(maxt):
                logits = self.m(ids, last=True).float()
                logp = torch.log_softmax(logits, -1)
                nxt = torch.multinomial(torch.softmax(logits / temp, -1), 1)[:, 0]
                nxt[0] = logp[0].argmax()
                nxt = torch.where(done, torch.full_like(nxt, self.END), nxt)
                lp += torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0])
                outs.append(nxt); done |= (nxt == self.END) | (nxt == self.PAD) | (nxt == self.SEP)
                ids = torch.cat([ids, nxt[:, None]], 1)
                if bool(done.all()):
                    break
            res = {}
            for row, l in zip(torch.stack(outs, 1).tolist(), lp.tolist()):
                if self.END not in row or any(t in (self.PAD, self.SEP) for t in row[:row.index(self.END)]):
                    continue
                try:
                    t = self.alpha.decode(row[:row.index(self.END)])
                except (UnicodeDecodeError, ValueError):
                    continue
                if t and t.strip() and (t not in res or res[t] < l):
                    res[t] = l
            return sorted(res.items(), key=lambda x: -x[1])

class VLLMPolicy:
    """Track B: an open step-level checkpoint served by vLLM (e.g. BFS-Prover-V2-7B, prompt "{state}:::").
    Same interface as Policy: sample(goal, k, temp) -> [(tactic, total log-prob)], deduplicated, best first.
    Runs in /tmp/lvr-spongn/venv_vllm. The checkpoint's training data includes Mathlib: never evaluate it on our
    Mathlib split as if held out (reports/lit/gaps.md section 3)."""

    def __init__(self, path, sep=":::", gpu_mem=0.35, max_tokens=256, max_len=None):
        from vllm import LLM, SamplingParams
        self.SP, self.sep, self.max_tokens, self.ctx = SamplingParams, sep, max_tokens, (None, None)
        self.llm = LLM(model=path, gpu_memory_utilization=gpu_mem, max_model_len=max_len, enable_prefix_caching=True)
        self.tok = self.llm.get_tokenizer(); self.max_len = self.llm.llm_engine.model_config.max_model_len  # model's own limit if None

    def sample(self, goal, k, temp=1.0, maxt=None):
        ids = self.tok(goal + self.sep)["input_ids"]
        if len(ids) > self.max_len - self.max_tokens:          # over-long state: no candidates (counted as failure)
            return []
        outs = self.llm.generate([goal + self.sep], self.SP(n=k, temperature=temp, max_tokens=self.max_tokens, logprobs=0),
                                 use_tqdm=False)[0].outputs
        res = {}
        for o in outs:
            t, l = o.text.strip(), o.cumulative_logprob
            l = float(l) if l is not None else 0.0
            if t and (t not in res or res[t] < l):
                res[t] = l
        return sorted(res.items(), key=lambda x: -x[1])


def F_logsig(x):
    import torch.nn.functional as F
    return F.logsigmoid(x)


class MixPolicy:
    """Budget-matched portfolio (R-tok stage 2, S2a): k1 samples from policy a, k - k1 from policy b; duplicate
    tactic strings keep the higher log-probability. Log-probabilities come from different models, so the merged
    best-first ordering is approximate."""

    def __init__(self, a, b, k1):
        self.a, self.b, self.k1 = a, b, k1

    @property
    def ctx(self):
        return self.a.ctx

    @ctx.setter
    def ctx(self, v):
        self.a.ctx = v; self.b.ctx = v

    def sample(self, goal, k, temp=1.0):
        best = {}
        for t, l in self.a.sample(goal, self.k1, temp) + self.b.sample(goal, k - self.k1, temp):
            if t not in best or l > best[t]:
                best[t] = l
        return sorted(best.items(), key=lambda x: -x[1])


class Policy:
    def __init__(self, run, device="cuda", r_test=None):
        import torch
        import train_tacgen as TG
        self.torch, self.TG = torch, TG
        sp = json.loads((Path(run) / "result.json").read_text())["spec"]
        self.vocab = json.loads((Path(run) / "vocab.json").read_text())
        self.tok = None
        if (Path(run) / "tok.json").exists():               # R-tok runs: tokenizer saved with the weights
            from lvr import rtok
            self.tok = TG.TOK = rtok.load(run); self.vocab = self.tok.vocab
        self.inv = {i: ch for ch, i in self.vocab.items()}
        self.dev = torch.device(device)
        TG.GOAL_MAX = self.goal_max = sp.get("goal_max", TG.GOAL_MAX)
        self.ret, self.prem_k, self.ctx = None, sp.get("prem_k", 16), (None, None)
        if sp.get("retriever"):
            import retrieve_premises as RP
            self.ret = RP.Retriever(sp["retriever"], device)
        self.ptr = bool(sp.get("ptr"))
        self.m = TG.model_from_spec(sp, len(self.vocab) + 4, self.vocab).to(self.dev)   # dense / loop / gmask
        self.m.load_state_dict(torch.load(Path(run) / "weights.pt", map_location=self.dev)); self.m.eval()
        if r_test and self.m.loop:                        # Science v2: test-time depth sweep for family R
            self.m.r_eval = int(r_test)

    def _sample_ptr(self, goal, k, temp, maxt):
        """R-tok pointer arm: at each step choose among vocabulary tokens (x (1-g)) and whole identifiers of the
        context (x g, marginalised over their occurrences); a copy emits the identifier's tokens over the next steps."""
        import math as _m
        torch, TG = self.torch, self.TG
        s, p, ctx, _ = TG.encode_ptr(goal, "", self.vocab)
        prompt = s[:-1]
        idents = list(dict.fromkeys(i for _, i, _ in ctx))
        U = len(idents); uix = {u: n for n, u in enumerate(idents)}
        K = torch.tensor([j for j, _, _ in ctx], dtype=torch.long, device=self.dev)
        grp = torch.zeros(len(ctx), max(U, 1), dtype=torch.bool, device=self.dev)
        toks = {}
        for n, (j, i, a) in enumerate(ctx):
            grp[n, uix[i]] = True; toks.setdefault(i, prompt[a:j + 1])
        V = len(self.vocab) + 4
        with torch.no_grad():
            ids = torch.tensor([prompt] * k, device=self.dev)
            lp = [0.0] * k; done = [False] * k; queue = [[] for _ in range(k)]; outs = [[] for _ in range(k)]
            for _ in range(maxt):
                with torch.autocast(self.dev.type, dtype=torch.bfloat16, enabled=self.dev.type == "cuda"):
                    logits, h = self.m(ids, hidden=True)
                last = h[:, -1].float(); logp_v = torch.log_softmax(logits[:, -1].float(), -1)
                z = self.m.pg(last)[:, 0].float()
                joint = F_logsig(-z)[:, None] + logp_v
                if U:
                    sc = torch.einsum("kd,knd->kn", self.m.pq(last).float(), self.m.pk(h[:, K].float()).float())
                    la = torch.log_softmax(sc / _m.sqrt(last.shape[-1]), -1)
                    lm = torch.logsumexp(la[:, :, None].masked_fill(~grp[None], -float("inf")), 1)
                    joint = torch.cat([joint, F_logsig(z)[:, None] + lm], 1)
                samp = torch.multinomial(torch.softmax(joint / temp, -1), 1)[:, 0].tolist()
                samp[0] = int(joint[0].argmax())
                nxt = []
                for r in range(k):
                    if done[r]:
                        nxt.append(TG.EOS); continue
                    if queue[r]:
                        nxt.append(queue[r].pop(0)); outs[r].append(nxt[-1]); continue
                    a = samp[r]; lp[r] += float(joint[r, a])
                    if a >= V:
                        tk = list(toks[idents[a - V]]); nxt.append(tk[0]); queue[r] = tk[1:]
                    else:
                        nxt.append(a)
                    if nxt[-1] == TG.EOS:
                        done[r] = True
                    else:
                        outs[r].append(nxt[-1])
                ids = torch.cat([ids, torch.tensor(nxt, device=self.dev)[:, None]], 1)
                if all(done):
                    break
            res = {}
            for r in range(k):
                if not done[r]:
                    continue
                t = self.tok.decode(outs[r]) if self.tok is not None else "".join(self.inv.get(i, "") for i in outs[r])
                if t and t.strip() and (t not in res or res[t] < lp[r]):
                    res[t] = lp[r]
            return sorted(res.items(), key=lambda x: -x[1])

    def sample(self, goal, k, temp=1.0, maxt=160):
        """k sampled tactics (row 0 greedy) with their total log-probabilities."""
        torch, TG = self.torch, self.TG
        TG.TOK, TG.GOAL_MAX = self.tok, self.goal_max    # module globals: several policies may share a process (S2a)
        if self.ret is not None:
            f, d = self.ctx
            names = self.ret.topk([goal], self.prem_k, [f] if f else None, [d] if d else None)[0]
            if getattr(self, "oracle", None) is not None:      # diagnostic: gold premises first, shuffled
                import random as _r
                names = list(dict.fromkeys(self.oracle.get((f, d), []) + names))[:self.prem_k]
                _r.Random(0).shuffle(names)
            goal = TG.with_premises(goal, names)
        if self.ptr:
            return self._sample_ptr(goal, k, temp, maxt)
        if getattr(self, "batched", None) and self.m.struct is None:   # 28 Dec: opt-in batched decode server (batched_decode.py)
            import batched_decode as BD, zlib
            if getattr(self, "_bd", None) is None:
                self._bd = BD.Client(self.batched)
            s, _ = TG.encode(goal, "", self.vocab)
            seed = zlib.crc32(f"{getattr(self, 'bseed', 0)}|{getattr(self, 'bcall', 0)}".encode())
            self.bcall = getattr(self, "bcall", 0) + 1
            rows, lps = self._bd.sample(s[:-1], k, temp, maxt, seed)
            res = {}
            for row, l in zip(rows, lps):
                t = "".join(self.inv.get(i, "?") for i in row[:row.index(TG.EOS)]) if TG.EOS in row else None
                if t and t.strip() and (t not in res or res[t] < l):
                    res[t] = l
            return sorted(res.items(), key=lambda x: -x[1])
        if getattr(self, "kv", False) and self.m.struct is None:    # 23 Dec: opt-in KV-cached decoding (kv_decode.py)
            import kv_decode as KV                                    # new runs only: not bit-identical under bf16
            s, _ = TG.encode(goal, "", self.vocab)
            rows, lps = KV.sample(self.m, s[:-1], k, temp, maxt, TG.EOS, self.dev)
            res = {}
            for row, l in zip(rows, lps):
                t = "".join(self.inv.get(i, "?") for i in row[:row.index(TG.EOS)]) if TG.EOS in row else None
                if self.tok is not None and TG.EOS in row:
                    t = self.tok.decode(row[:row.index(TG.EOS)])
                if t and t.strip() and (t not in res or res[t] < l):
                    res[t] = l
            return sorted(res.items(), key=lambda x: -x[1])
        with torch.no_grad():
            s, _ = TG.encode(goal, "", self.vocab)
            ids = torch.tensor([s[:-1]] * k, device=self.dev)
            lp = torch.zeros(k, device=self.dev); done = torch.zeros(k, dtype=torch.bool, device=self.dev); outs = []
            for _ in range(maxt):
                with torch.autocast(self.dev.type, dtype=torch.bfloat16, enabled=self.dev.type == "cuda"):
                    logits = self.m(ids)[:, -1].float()
                logp = torch.log_softmax(logits, -1)
                nxt = torch.multinomial(torch.softmax(logits / temp, -1), 1)[:, 0]
                nxt[0] = logp[0].argmax()
                nxt = torch.where(done, torch.full_like(nxt, TG.EOS), nxt)
                lp += torch.where(done, torch.zeros_like(lp), logp.gather(1, nxt[:, None])[:, 0])
                outs.append(nxt); done |= nxt == TG.EOS
                ids = torch.cat([ids, nxt[:, None]], 1)
                if bool(done.all()):
                    break
            res = {}
            for row, l in zip(torch.stack(outs, 1).tolist(), lp.tolist()):
                if self.tok is not None:
                    t = self.tok.decode(row[:row.index(TG.EOS)]) if TG.EOS in row else None
                else:
                    t = "".join(self.inv.get(i, "?") for i in row[:row.index(TG.EOS)] if True) if TG.EOS in row else None
                if t and t.strip() and (t not in res or res[t] < l):
                    res[t] = l
            return sorted(res.items(), key=lambda x: -x[1])


STATS = {}
GOAL_SEP = "\n\n"    # Programme C (22 Dec): multi-goal serialization. Training goals (allTactics) join goals with "\n";
                     # historical search used "\n\n". Spec "goal_sep": "\n" matches training; default unchanged (B2, C0).
EXTRA_LOG = {}       # B2 (22 Dec): optional per-theorem logs (root candidates, alternative closers); search unchanged


def replay(R, rebuild, tr, goal=None):
    """Restart guard (18 Dec, Codex C00): re-materialize a node's proof state in the current REPL epoch by
    rebuilding the root state and replaying its tactic path. Returns the proof state or None. If `goal` is given and
    the path is non-empty, the reconstructed goal must equal it (C00 follow-up); a mismatch counts replay_mismatch."""
    ep = R.n_restarts
    ps = rebuild(); g = None
    for tac in tr:
        if ps is None or R.n_restarts != ep:
            return None
        r = R.tactic(ps, tac); STATS["replay_calls"] += 1
        if "error" in r or "proofState" not in r:
            return None
        ps = r["proofState"]; g = GOAL_SEP.join(r.get("goals") or [])
    if goal is not None and tr and g != goal:
        STATS["replay_mismatch"] = STATS.get("replay_mismatch", 0) + 1
        return None
    return ps if R.n_restarts == ep else None



def _sample_retry(pol, goal, k, temp, tries=5):
    """pol.sample with GPU-memory hygiene (19 Dec): 16 shards share one GPU and the caching allocator kept each
    shard's peak (up to ~6 GB for pointer sampling), so one shard hit OOM. Release the cache after each call; on OOM,
    release, wait and retry the same call (sampling is unseeded, so a retry is a fresh draw from the same policy)."""
    import torch
    for t in range(tries):
        try:
            out = pol.sample(goal, k, temp)
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            return out
        except torch.OutOfMemoryError:
            if t == tries - 1:
                raise
            torch.cuda.empty_cache(); STATS["oom_retry"] = STATS.get("oom_retry", 0) + 1
            time.sleep(5 * (t + 1))

def search(R, ps0, goal0, pol, sp, tree=None, rebuild=None):
    import heapq
    t0 = time.time(); exp = 0; ctr = 0
    pq = [(0.0, 0, ps0, goal0, [])]
    seen = {goal0}
    STATS.clear(); STATS.update(cand=0, run=0, err=0, dup=0)    # instrumentation only; search unchanged
    STATS.update(restarts=0, replay_calls=0, replay_fail=0)
    EXTRA_LOG.clear()
    ep = {0: R.n_restarts}                       # REPL epoch in which each node's proof state was created
    nodes = [] if tree is not None else None    # optional tree dump (P1): node id == heap counter
    fails, others = [], []                        # others: executed calls that are neither new nodes nor errors
    if nodes is not None:
        nodes.append({"id": 0, "parent": None, "tac": None, "logp": 0.0, "cum": 0.0, "depth": 0, "goal": goal0,
                      "expanded": False})
    while pq and exp < sp.get("max_exp", 32) and time.time() - t0 < sp.get("max_s", 60):
        negl, nid, ps, goal, tr = heapq.heappop(pq); exp += 1
        if rebuild is not None and ep.get(nid) != R.n_restarts:      # stale handle after a REPL restart
            ps = replay(R, rebuild, tr, goal)
            if ps is None:
                STATS["replay_fail"] += 1; exp -= 1; continue
            ep[nid] = R.n_restarts
        if nodes is not None:
            nodes[nid]["expanded"] = True; nodes[nid]["exp_order"] = exp
        if sp.get("reexpand") and pol is not None:     # S3 (19 Dec): node stays expandable, cost + rho per expansion,
            heapq.heappush(pq, (negl + sp["reexpand"], nid, ps, goal, tr))  # so an empty frontier never ends search early
            STATS["reexp"] = STATS.get("reexp", 0) + 1
        if pol is None:
            cands = [(t, 0.0) for t in PORTFOLIO + sp.get("extra", [])] if not tr else []
        else:
            cands = _sample_retry(pol, goal, sp.get("k", 8), sp.get("temp", 1.0))
        if exp == 1:
            EXTRA_LOG["root_cands"] = [t_ for t_, _ in cands]
        for ci, (tac, l) in enumerate(cands):
            STATS["cand"] += 1
            if sp["track"] == "atomic" and MD.cls_of(MD.head_of(tac)) != "atomic":
                continue
            if sp["track"] == "atomic" and sp.get("strict") and not strict_atomic(tac):
                continue
            if any(w in tac for w in ("sorry", "admit", "native_decide")):
                continue
            if rebuild is not None and ep.get(nid) != R.n_restarts:  # previous candidate restarted the REPL
                ps = replay(R, rebuild, tr, goal)
                if ps is None:
                    STATS["replay_fail"] += 1; break
                ep[nid] = R.n_restarts
            if sp.get("max_calls") and STATS["run"] + STATS["replay_calls"] >= sp["max_calls"]:
                STATS["call_cap"] = 1; pq = []; break     # Programme S (29 Dec): opt-in Lean-call budget L
            e0 = R.n_restarts
            tl = time.time(); r = R.tactic(ps, tac); tl = round(time.time() - tl, 3); STATS["run"] += 1
            if R.n_restarts != e0:
                STATS["restarts"] += 1
            STATS["lean_s"] = round(STATS.get("lean_s", 0.0) + tl, 3)
            if "error" in r:
                STATS["err"] += 1
                if nodes is not None and sp.get("log_fail"):      # track C data: failed attempt + Lean message
                    fails.append({"node": nid, "tac": tac, "logp": l, "msg": str(r["error"])[:600], "t": tl,
                                  "seq": STATS["run"]})
                continue
            if r.get("proofStatus") == "Completed" or not r.get("goals"):
                if r.get("proofStatus", "Completed").startswith("Completed"):
                    if sp.get("collect_closers"):              # B2 collection only: try the node's other candidates
                        alts = []                               # (at most k-1 extra Lean calls; search result unchanged)
                        for tac2, l2 in cands[ci + 1:]:
                            if any(w in tac2 for w in ("sorry", "admit", "native_decide")):
                                continue
                            if rebuild is not None and ep.get(nid) != R.n_restarts:
                                break
                            r2 = R.tactic(ps, tac2); STATS["run"] += 1; STATS["alt_calls"] = STATS.get("alt_calls", 0) + 1
                            if "error" not in r2 and (r2.get("proofStatus") == "Completed" or not r2.get("goals")) \
                                    and r2.get("proofStatus", "Completed").startswith("Completed"):
                                alts.append({"path": tr, "tac": tac2, "logp": l2})
                        EXTRA_LOG["alt_closers"] = alts
                    if nodes is not None:
                        tree.update(nodes=nodes, closer={"parent": nid, "tac": tac, "logp": l, "t": tl, "seq": STATS["run"]},
                                    fails=fails, others=others)
                    return tr + [tac], exp, time.time() - t0
                if nodes is not None:
                    others.append({"node": nid, "tac": tac, "logp": l, "kind": "no_goals_incomplete",
                                   "status": str(r.get("proofStatus"))[:200], "t": tl, "seq": STATS["run"]})
                continue
            g = GOAL_SEP.join(r["goals"])
            if g in seen:
                STATS["dup"] += 1
                if nodes is not None:                 # executed call whose result duplicates a seen goal
                    others.append({"node": nid, "tac": tac, "logp": l, "kind": "dup", "goal": g, "t": tl, "seq": STATS["run"]})
                continue
            seen.add(g); ctr += 1
            heapq.heappush(pq, (negl - l, ctr, r["proofState"], g, tr + [tac])); ep[ctr] = R.n_restarts
            if nodes is not None:
                nodes.append({"id": ctr, "parent": nid, "tac": tac, "logp": l, "cum": -(negl - l),
                              "depth": len(tr) + 1, "goal": g, "ngoals": len(r["goals"]), "expanded": False, "t": tl,
                              "seq": STATS["run"]})
    if nodes is not None:
        tree.update(nodes=nodes, closer=None, fails=fails, others=others)
    STATS["frontier"] = len(pq)                # >0: stopped by budget with states left (ordering headroom)
    return None, exp, time.time() - t0


# ---------------------------------------------------------------------------------------------------------------
# Programme S stage 1 (29 Dec 2026, prereg reports/science_v2/programme_s/prereg.md §2, addendum stage1_addendum.md).
# Opt-in only ("ao": "full" | "split"; "restarts": n). Nothing below runs unless the spec asks for it.

HAVE_RE = re.compile(r"^\s*(have|suffices)\s+([^:=\s][^:=]*?\s*)?:\s*(.+?)\s*:=\s*(.+)$", re.S)


def lemma_stub(tac):
    """`have h : T := proof` / `suffices h : T := proof` -> `have h : T` (the stated lemma becomes its own goal).
    Returns None if the candidate does not state a typed proposition with an inline proof."""
    m = HAVE_RE.match(tac)
    if not m or "\n" in m.group(3):
        return None
    name = (m.group(2) or "").strip()
    return f"{m.group(1)} {name + ' ' if name else ''}: {m.group(3).strip()}"


def search_restarts(R, ps0, goal0, pol, sp, tree, rebuild, rel, decl):
    """Claim C3 arm: n independent S3 runs, each with max_calls // n Lean calls; run j > 0 reseeds with
    sample_seed + 1000 * j. Solved if any run returns a proof (the first such proof is returned)."""
    import torch, zlib
    n = int(sp["restarts"]); sub = dict(sp, max_calls=sp["max_calls"] // n); tot = {}; t0 = time.time(); expt = 0
    for j in range(n):
        if j > 0 and sp.get("sample_seed") is not None:
            _sd = zlib.crc32(f"{sp['sample_seed'] + 1000 * j}|{rel}|{decl}".encode())
            torch.manual_seed(_sd); torch.cuda.manual_seed_all(_sd)
        ps = ps0 if (rebuild is None or j == 0) else (rebuild() or ps0)
        proof, exp, _ = search(R, ps, goal0, pol, sub, tree, rebuild); expt += exp
        for k, v in STATS.items():
            tot[k] = tot.get(k, 0) + v if isinstance(v, (int, float)) else v
        if proof is not None:
            break
    STATS.clear(); STATS.update(tot); STATS["restart_runs"] = j + 1
    return proof, expt, time.time() - t0


def search_ao(R, ps0, goal0, pol, sp, rebuild=None):
    """AND/OR goal-decomposition search (opt-in). Each open goal is a goal-search object (GS) keyed by its goal
    text (context + target); a tactic that leaves several local goals creates an AND node whose children are GS
    objects, solved independently and cached across branches. A solved GS stores a flat local tactic list; the
    owner's solution is prefix + tac + sol(child 1) + ... + sol(child m), which is valid in Lean's main-goal order.
    "ao": "full" also turns each typed `have/suffices h : T := p` candidate into the extra candidate `have h : T`
    (a stated-lemma proposal: lemma child T plus continuation). "ao": "split" omits that (AO-split control).
    Budget: sp["max_calls"] Lean calls (run + replay_calls); a cache hit costs no call. The assembled proof is
    replayed once from the root (counted) and then goes to the unchanged full-file verifier."""
    import heapq
    t0 = time.time(); full = sp["ao"] == "full"; rho = sp.get("reexpand", 2.0); k = sp.get("k", 8)
    STATS.clear(); STATS.update(cand=0, run=0, err=0, dup=0, restarts=0, replay_calls=0, replay_fail=0,
                                and_nodes=0, gs=0, cache_hits=0, nonlocal_flat=0, lemma_props=0, lemma_true=0,
                                assembly_fail=0, pick_calls=0)
    EXTRA_LOG.clear()
    cap = sp.get("max_calls") or 10 ** 9
    calls = lambda: STATS["run"] + STATS["replay_calls"]   # noqa: E731
    GS, by_goal, ANDS = [], {}, []
    def new_gs(goal, base, ctx, lemma=False):
        if goal in by_goal:
            STATS["cache_hits"] += 1; return by_goal[goal], False
        g = {"goal": goal, "sol": None, "parents": [], "base": base, "ctx": ctx, "lemma": lemma, "open": True}
        GS.append(g); by_goal[goal] = len(GS) - 1; STATS["gs"] += 1
        return len(GS) - 1, True
    def needed(gi, depth=0):
        g = GS[gi]
        if g["sol"] is not None or depth > 200:
            return False
        if gi == 0:
            return True
        return any(GS[ANDS[a]["owner"]]["sol"] is None and needed(ANDS[a]["owner"], depth + 1) for a, _ in g["parents"])
    def solve(gi, sol, chain):
        GS[gi]["sol"] = sol; chain.append(gi)
        for a, _ in GS[gi]["parents"]:
            A = ANDS[a]
            if GS[A["owner"]]["sol"] is None and all(GS[c]["sol"] is not None for c in A["kids"]):
                solve(A["owner"], A["prefix"] + [x for c in A["kids"] for x in GS[c]["sol"]], chain)
    def run(ps, tac):
        e0 = R.n_restarts; tl = time.time(); r = R.tactic(ps, tac); STATS["run"] += 1
        STATS["lean_s"] = round(STATS.get("lean_s", 0.0) + time.time() - tl, 3)
        if R.n_restarts != e0:
            STATS["restarts"] += 1
        return r
    def state(nd):                                  # proof state of a node, replayed after a REPL restart
        if rebuild is None or nd["ep"] == R.n_restarts:
            return nd["ps"]
        ps = replay(R, rebuild, nd["rtr"], nd["full"])
        if ps is None:
            STATS["replay_fail"] += 1; return None
        nd["ps"], nd["ep"] = ps, R.n_restarts
        return ps
    # node: {gs, ps, ep, rtr (REPL path from root), full (joined goals), others (goal list after the main goal), lp}
    new_gs(goal0, 0.0, None)
    root = {"gs": 0, "ps": ps0, "ep": R.n_restarts, "rtr": [], "full": goal0, "others": [], "lp": []}
    pq, ctr, exp = [(0.0, 0, root)], 0, 0
    lemma_gs = set()
    while pq and exp < sp.get("max_exp", 10 ** 6) and time.time() - t0 < sp.get("max_s", 600) and calls() < cap:
        negl, _, nd = heapq.heappop(pq)
        gi = nd["gs"]
        if not needed(gi):
            continue
        if nd.get("pick") is not None:              # lazily bring a later AND child to the front (pick_goal)
            ps = state(nd)
            if ps is None:
                continue
            r = run(ps, f"pick_goal {nd['pick'] + 1}"); STATS["pick_calls"] += 1
            if "error" in r or not r.get("goals"):
                continue
            nd = dict(nd, ps=r["proofState"], ep=R.n_restarts, rtr=nd["rtr"] + [f"pick_goal {nd['pick'] + 1}"],
                      full=GOAL_SEP.join(r["goals"]), others=r["goals"][1:], pick=None)
        exp += 1
        ps = state(nd)
        if ps is None:
            continue
        heapq.heappush(pq, (negl + rho, ctr := ctr + 1, nd))          # S3 re-expansion
        cands = _sample_retry(pol, nd["full"], k, sp.get("temp", 1.0))   # full REPL goal state, as in S3/training
        if exp == 1:
            EXTRA_LOG["root_cands"] = [t_ for t_, _ in cands]
        STATS["exp"] = exp                          # smoke stop statistic: expansions with >= 1 stated lemma
        if any(lemma_stub(t_) is not None or re.match(r"^\s*(have|suffices)\b[^:=]*:[^=]", t_) and ":=" not in t_
               for t_, _ in cands):
            STATS["exp_with_lemma"] = STATS.get("exp_with_lemma", 0) + 1
        if full:
            ext = []
            for tac, l in cands:
                st = lemma_stub(tac)
                if st is not None and st not in dict(cands):
                    ext.append((st, l)); STATS["lemma_props"] += 1
            cands = cands + ext
        for tac, l in cands:
            STATS["cand"] += 1
            if any(w in tac for w in ("sorry", "admit", "native_decide")):
                continue
            if calls() >= cap or not needed(gi):
                break
            ps = state(nd)
            if ps is None:
                break
            r = run(ps, tac)
            if "error" in r:
                STATS["err"] += 1; continue
            G = list(r.get("goals") or [])
            if (r.get("proofStatus") == "Completed" or not G) and not r.get("proofStatus", "Completed").startswith("Completed"):
                continue
            O, own, lp = nd["others"], gi, nd["lp"] + [tac]
            if O and (len(G) < len(O) or G[len(G) - len(O):] != O):
                # the tactic touched goals outside this goal-search (e.g. a shared metavariable): fall back to a
                # root-level node whose prefix is the actual REPL path, so AO keeps every branch S3 would keep
                STATS["nonlocal_flat"] += 1; O, own, lp = [], 0, nd["rtr"] + [tac]
            Lg = G[:len(G) - len(O)] if O else G
            chain = []
            if not Lg:                                     # this goal-search is solved along this path
                solve(own, lp, chain)
            elif len(Lg) == 1:
                if Lg[0] in by_goal and GS[by_goal[Lg[0]]]["sol"] is not None:   # cached solution
                    STATS["cache_hits"] += 1; solve(own, lp + GS[by_goal[Lg[0]]]["sol"], chain)
                else:
                    full_g = GOAL_SEP.join(G)
                    ctr += 1
                    heapq.heappush(pq, (negl - l, ctr, {"gs": own, "ps": r["proofState"], "ep": R.n_restarts,
                                                        "rtr": nd["rtr"] + [tac], "full": full_g, "others": O,
                                                        "lp": lp, "main": Lg[0]}))
            else:                                          # AND node over the local goals
                STATS["and_nodes"] += 1
                ai = len(ANDS); ANDS.append({"owner": own, "prefix": lp, "kids": []})
                is_lemma = full and tac.lstrip().startswith(("have", "suffices")) and ":=" not in tac
                for j, g in enumerate(Lg):
                    ci, fresh = new_gs(g, negl - l, None, lemma=is_lemma and j == 0)
                    ANDS[ai]["kids"].append(ci); GS[ci]["parents"].append((ai, j))
                    if is_lemma and j == 0:
                        lemma_gs.add(ci)
                    if fresh:
                        ctr += 1
                        heapq.heappush(pq, (negl - l, ctr, {"gs": ci, "ps": r["proofState"], "ep": R.n_restarts,
                                                            "rtr": nd["rtr"] + [tac], "full": GOAL_SEP.join(G),
                                                            "others": G[1:] if j == 0 else None, "lp": [],
                                                            "pick": None if j == 0 else j}))
                if all(GS[c]["sol"] is not None for c in ANDS[ai]["kids"]):
                    solve(own, lp + [x for c in ANDS[ai]["kids"] for x in GS[c]["sol"]], chain)
            if GS[0]["sol"] is not None:                   # assemble + replay once from the root (counted)
                proof = GS[0]["sol"]
                ps_r = rebuild() if rebuild is not None and root["ep"] != R.n_restarts else ps0
                ok = ps_r is not None; left = None
                for x in proof:
                    if not ok or calls() >= cap + len(proof):
                        ok = False; break
                    rr = R.tactic(ps_r, x); STATS["replay_calls"] += 1
                    if "error" in rr:
                        ok = False; break
                    ps_r = rr.get("proofState"); left = rr.get("goals")
                ok = ok and not left
                if ok:
                    used = [g for g in lemma_gs if GS[g]["sol"] is not None and g in _used(GS, ANDS)]
                    STATS["lemma_true"] = sum(GS[g]["sol"] is not None for g in lemma_gs)
                    STATS["lemma_used"] = len(used); STATS["frontier"] = len(pq)
                    return proof, exp, time.time() - t0
                STATS["assembly_fail"] += 1
                for c in chain[1:]:                        # composed (AND) solutions in this chain are invalid;
                    GS[c]["sol"] = None                    # the directly found leaf solution chain[0] is kept
                GS[0]["sol"] = None
            if not needed(gi):
                break
    STATS["lemma_true"] = sum(GS[g]["sol"] is not None for g in lemma_gs)
    STATS["frontier"] = len(pq)
    return None, exp, time.time() - t0


def _used(GS, ANDS):
    """GS ids that contribute to the root's solution (walk solved AND nodes whose owner is used)."""
    used, stack = {0}, [0]
    while stack:
        o = stack.pop()
        for A in ANDS:
            if A["owner"] == o and all(GS[c]["sol"] is not None for c in A["kids"]):
                sol = A["prefix"] + [x for c in A["kids"] for x in GS[c]["sol"]]
                if sol == GS[o]["sol"]:
                    for c in A["kids"]:
                        if c not in used:
                            used.add(c); stack.append(c)
    return used


def verify(rel, lines, pos, end, tactics):
    """Replace the original proof span with `tactics` in a fresh copy of the file; compile with lake env lean."""
    (l1, c1), (l2, c2) = pos, end
    L = list(lines)
    pre, post = L[l1 - 1][:c1], L[l2 - 1][c2:]
    body = ("\n" + " " * c1).join(tactics)
    new = L[:l1 - 1] + [pre + body + post] + L[l2:]
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir="/tmp/lvr-spongn", delete=False) as f:
        f.write("\n".join(new) + "\n"); fn = f.name
    p = subprocess.run(["lake", "env", "lean", fn], capture_output=True, text=True, cwd=f"{LEAN}/prover", env=ENV,
                       timeout=3600)
    Path(fn).unlink()
    out = p.stdout + p.stderr
    region_err = False
    for m in re.finditer(r"\.lean:(\d+):\d+: (error|warning)([^\n]*)", out):
        ln, sev, msg = int(m.group(1)), m.group(2), m.group(3)
        if sev == "error" or "sorry" in msg:               # Mathlib files contain no sorry: any sorry warning rejects
            region_err = True
    return p.returncode == 0 and not region_err, out[:2000]


def main():
    global GOAL_SEP
    sp = SPEC
    GOAL_SEP = sp.get("goal_sep", GOAL_SEP)
    thms = [json.loads(l) for l in open(DS / sp.get("thms", "test_theorems.jsonl"))]   # P1: train/dev lists
    if sp.get("only"):                         # optional subset: jsonl of {"file", "decl_line"} (contention rerun)
        keep = {(d["file"], d["decl_line"]) for d in map(json.loads, open(sp["only"]))}
        thms = [t for t in thms if (t["file"], t["decl_line"]) in keep]
    by_file = {}
    for t in thms:
        by_file.setdefault(t["file"], []).append(t)
    files = sorted(by_file)
    import random
    random.Random(sp.get("seed", 0)).shuffle(files)
    files = files[:sp.get("files", 20)]
    files = files[sp.get("shard", 0)::sp.get("nshards", 1)]
    pol = None
    if sp.get("policy"):
        rspec = json.loads((Path(sp["policy"]) / "result.json").read_text())["spec"]
        import torch
        if rspec.get("pd"):                    # Programme D pilot (23 Dec): register the mom/inj families
            import pd_tacgen  # noqa: F401
        if rspec.get("lp_inj") or rspec.get("lp_K"):   # learning pilot 2 (29 Dec): re-injection / truncated-BPTT family
            import lp_depth  # noqa: F401
        if rspec.get("td"):                    # Science v2 B1: Track D checkpoint via a stub run dir
            pol = TDPolicy(rspec["td"], sp.get("device", "cuda"))
        q3 = (not rspec.get("td")) and bool(rspec.get("ptr")) and any(k.startswith("core.") for k in torch.load(Path(sp["policy"]) / "weights.pt", map_location="cpu"))  # Q3 PtrGen wraps TacGen as .core; R-tok TacGen(ptr) (chars or subword) does not
        if not rspec.get("td"):
            pol = PtrPolicy(sp["policy"], sp.get("device", "cuda")) if q3 else Policy(sp["policy"], sp.get("device", "cuda"), sp.get("r_test"))
            pol.kv = bool(sp.get("kv", False))     # 23 Dec: opt-in KV-cached decoding; default off (frozen runs unchanged)
            pol.batched = sp.get("batched")        # 28 Dec: opt-in batched decode server socket; default off
        if sp.get("policy2"):                  # S2a portfolio: k1 from policy, k - k1 from policy2
            pol = MixPolicy(pol, Policy(sp["policy2"], sp.get("device", "cuda")), sp.get("k1", sp.get("k", 8) // 2))
        if sp.get("oracle"):                   # diagnostic only: gold premises of the human proof put first
            import gzip
            orc = {}
            recs = gzip.open(DS / "test.jsonl.gz", "rt"); labs = gzip.open(DS / "test_premises.jsonl.gz", "rt")
            for r, L in zip(recs, labs):
                r, L = json.loads(r), json.loads(L)
                orc.setdefault((r["file"], r["decl"]), []).extend(n for n in L["thms"])
            orc = {k: list(dict.fromkeys(v)) for k, v in orc.items()}
            pol.oracle = orc
    out = Path(sp.get("out", "/tmp/lvr-spongn/runs_m4/search_" + sp.get("name", "x"))); out.mkdir(parents=True, exist_ok=True)
    rpath = out / f"results_{sp.get('shard', 0)}.jsonl"
    res_f = open(rpath, "a")
    done_keys = set()
    for l in open(rpath):
        try:
            d = json.loads(l); done_keys.add((d["file"], d["decl_line"]))
        except Exception:
            pass
    if sp.get("dump"):
        import gzip
        tree_f = gzip.open(out / f"trees_{sp.get('shard', 0)}.jsonl.gz", "at")   # multi-member gzip, append-safe
    global SETUP_F
    SETUP_F = open(out / f"setup_{sp.get('shard', 0)}.jsonl", "a")
    R = Repl(timeout=sp.get("tac_timeout", 10))
    n = solved = verified = 0
    for rel in files:
        R._start()                                         # fresh process per file
        guard = sp.get("restart_guard", True)
        try:
            states, lines = (file_states_tx(R, rel, "initial", len(by_file[rel])) if guard else file_states(R, rel))
        except Exception as e:
            print(rel, "file error", e, flush=True); continue
        cache = {"epoch": R.n_restarts, "states": states}

        def fresh_states(rel=rel, cache=cache, stage="within"):
            if cache["epoch"] != R.n_restarts:
                try:
                    cache["states"] = file_states_tx(R, rel, stage, len(by_file[rel]))[0]
                except Exception:
                    cache["states"] = {}
                cache["epoch"] = R.n_restarts
                STATS["rebuilds"] = STATS.get("rebuilds", 0) + 1
            return cache["states"]
        for t in by_file[rel]:
            if (rel, t["decl_line"]) in done_keys or t["decl_line"] not in states:
                continue
            if guard and cache["epoch"] != R.n_restarts:            # REPL restarted during an earlier theorem
                fresh_states(stage="between")
            cur = cache["states"] if guard else states
            if t["decl_line"] not in cur:
                continue
            ps, pos, end = cur[t["decl_line"]]
            rebuild = (lambda dl=t["decl_line"]: (fresh_states().get(dl) or (None,))[0]) if guard else None
            if pol is not None:
                pol.ctx = (rel, t["decl"])
            tree = {} if sp.get("dump") else None
            if sp.get("sample_seed") is not None and pol is not None:   # B2 P0.1 (22 Dec): seeded sampling per theorem
                import torch, zlib
                _sd = zlib.crc32(f"{sp['sample_seed']}|{rel}|{t['decl']}".encode())
                torch.manual_seed(_sd); torch.cuda.manual_seed_all(_sd)
                pol.bseed, pol.bcall = _sd, 0      # batched decoding: per-search request seeds (ignored otherwise)
            if sp.get("ao"):                    # Programme S stage 1 (29 Dec): opt-in AND/OR search, default off
                proof, exp, secs = search_ao(R, ps, t["goal"], pol, sp, rebuild)
            elif sp.get("restarts"):            # Programme S: independent S3 restarts sharing the Lean-call budget
                proof, exp, secs = search_restarts(R, ps, t["goal"], pol, sp, tree, rebuild, rel, t["decl"])
            else:
                proof, exp, secs = search(R, ps, t["goal"], pol, sp, tree, rebuild)
            if tree is not None:
                tree_f.write(json.dumps({"file": rel, "decl": t["decl"], "decl_line": t["decl_line"], **tree}) + "\n")
                tree_f.flush()
            rec = {"file": rel, "decl": t["decl"], "decl_line": t["decl_line"], "solved": proof is not None,
                   "proof": proof, "exp": exp, "s": round(secs, 1), "stats": dict(STATS)}
            if sp.get("log_root"):
                rec["root_cands"] = list(EXTRA_LOG.get("root_cands", []))
            if sp.get("collect_closers"):
                rec["alt_closers"] = list(EXTRA_LOG.get("alt_closers", []))
            if SPEC.get("states") == "prefix":
                rec["prefix"] = t["decl_line"] in PREFIX_OK
            if proof is not None:
                ok, log = verify(rel, lines, pos, end, proof)
                rec["verified"] = ok
                if not ok:
                    rec["verify_log"] = log[:500]
            n += 1; solved += proof is not None; verified += bool(rec.get("verified"))
            res_f.write(json.dumps(rec) + "\n"); res_f.flush()
        print(f"{rel}: {n} thms, solved {solved}, verified {verified}", flush=True)
    R.close()


if __name__ == "__main__":
    main()
