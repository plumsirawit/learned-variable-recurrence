#!/usr/bin/env python3
"""Programme C reference implementation package (22 Dec 2026, CPU only). Uses the Science TacGen implementation
unchanged (scripts/train_tacgen.py) and writes, under reports/science_v2/programme_c/:

  arms.json              machine-readable configurations of the six arms (+ shared constants)
  reference.json         exact parameter counts (total and per component), analytic formula check, profiler FLOPs per
                         position (forward, forward+backward) at T = 256 / 512 / 1024, R-LN at r = 1..6 and the
                         training expectation under 1 + Poisson(2) capped at 6, init checksums per tensor under the
                         stated seed, depth-sampler sequences, and full-size forward statistics on fixture F1
  fixtures/tiny_<arm>.pt exact parity fixtures at tiny width (d 64, h 4, ffn 128; same family layout as each arm):
                         state dict, input ids, keep mask, logits, loss, every parameter gradient, r used
Usage: pc_reference.py [--no-full]   (CUDA hidden; deterministic CPU fp32)
"""
import hashlib, json, math, os, random, sys
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
REPO = Path(__file__).resolve().parent.parent
sys.argv_saved = sys.argv; sys.argv = [sys.argv[0], json.dumps({"device": "cpu"})]
sys.path.insert(0, str(REPO / "scripts"))
import train_tacgen as TG  # noqa: E402
sys.argv = sys.argv_saved
TG.GOAL_MAX = 1200          # C0 / Programme C context: spec goal_max 1200 (trainer default 768 is NOT the reference)
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from torch.utils.flop_counter import FlopCounterMode  # noqa: E402

torch.use_deterministic_algorithms(True); torch.set_num_threads(16)
OUT = REPO / "reports/science_v2/programme_c"; (OUT / "fixtures").mkdir(parents=True, exist_ok=True)
VOCAB = json.loads(Path("/tmp/lvr-spongn/runs_m4/vocab.json").read_text())       # historical 433-symbol alphabet
NV = len(VOCAB) + 4                                                                 # + PAD, SEP, EOS, UNK
TAC_MAX_P = TG.TAC_MAX + 2                                                         # SEP + tactic + EOS
LOOP = {"pre": 1, "core": 2, "coda": 1, "r": 3, "ln": True}
ARMS = {
    "D4-42M":   {"d": 896, "h": 14, "ffn": 4032, "L": 4, "goal_max": 1200},
    "D8-42M":   {"d": 640, "h": 10, "ffn": 2816, "L": 8, "goal_max": 1200},
    "R-LN-42M": {"d": 896, "h": 14, "ffn": 4032, "loop": LOOP, "goal_max": 1200},
    "G4-42M":   {"d": 896, "h": 14, "ffn": 4032, "L": 4, "gmask": {"band": 16}, "goal_max": 1200},
    "R-LN-21M": {"d": 640, "h": 10, "ffn": 2816, "loop": LOOP, "goal_max": 1200},
    "D8-84M":   {"d": 896, "h": 14, "ffn": 4032, "L": 8, "goal_max": 1200},
}
SHARED = {"vocab_size_embeddings": NV, "alphabet_symbols": len(VOCAB), "specials": {"PAD": 0, "SEP": 1, "EOS": 2, "UNK": 3},
          "goal_max_chars": TG.GOAL_MAX, "tac_max_chars": 192, "norm": "pre-LN LayerNorm (eps 1e-5, affine)", "act": "GELU (exact erf)",
          "attention": "causal SDPA, head dim d/h = 64, RoPE base 10000 on q,k (interleaved pairs)",
          "embeddings": "tied input/output, no output bias", "init": "Linear and Embedding weights N(0, 0.02), biases 0, LayerNorm (1, 0)",
          "loss": "cross-entropy on tactic characters + EOS only (targets after SEP); goal positions unsupervised",
          "rln": "prelude 1 block, core = 2 shared blocks applied r times, carried-state LayerNorm (one shared affine LN) after EVERY core pass incl. the last, coda 1 block, final LN, head; train r ~ 1 + Poisson(2) capped at 6 (Knuth sampler on random.Random(seed + 1000)), eval r = 3",
          "g4": "band-16 character structure mask on goal positions (TacGen.struct_mask): band, innermost bracket group, enclosing openers, line starts, position 0; tactic rows unrestricted; combined with causal and left-pad keep masks; diagonal always allowed"}


def spec(a, d=None):
    s = dict(ARMS[a]); s.update(d or {}); return s


def build(s, seed=0):
    torch.manual_seed(seed)
    return TG.model_from_spec(s, NV, VOCAB)


def counts(m):
    tot = sum(p.numel() for p in m.parameters())
    comp = {"embedding(tied)": m.emb.weight.numel(), "final_ln": sum(p.numel() for p in m.ln.parameters()),
            "blocks": sum(p.numel() for p in m.blocks.parameters()),
            "carried_ln": sum(p.numel() for p in m.loop_ln.parameters()) if hasattr(m, "loop_ln") else 0}
    blk = sum(p.numel() for p in m.blocks[0].parameters())
    return tot, comp, blk


def fixture_ids(B=2, T=96, seed=5):
    """F1: synthetic goal/tactic sequences with brackets, newlines and SEP (exercises the G4 mask)."""
    g = torch.Generator().manual_seed(seed)
    br = [VOCAB[c] for c in "([{⟨)]}⟩\n" if c in VOCAB]
    ids = torch.randint(4, NV, (B, T), generator=g)
    for b in range(B):
        for j in range(0, T, 7):
            ids[b, j] = br[(j // 7 + b) % len(br)]
        ids[b, T // 2 + b] = TG.SEP
        ids[b, -1] = TG.EOS
    tgt = torch.full((B, T), -100, dtype=torch.long)
    for b in range(B):
        s = T // 2 + b
        tgt[b, s:T - 1] = ids[b, s + 1:]
    return ids, tgt


def flops(m, T, r=None, B=1):
    ids = torch.randint(4, NV, (B, T)); ids[:, T * 2 // 3] = TG.SEP
    if r is not None:
        m.r_eval = m.r_now = r
    m.eval()
    with torch.no_grad(), FlopCounterMode(display=False) as fc:
        m(ids)
    fwd = fc.get_total_flops() / (B * T)
    m.train()
    with FlopCounterMode(display=False) as fc:
        m(ids).float().sum().backward()
    m.zero_grad(set_to_none=True)
    return fwd, fc.get_total_flops() / (B * T)


def knuth_r(seed, n=24, rbar=3):
    rng = random.Random(seed + 1000); out = []
    for _ in range(n):
        lam = rbar - 1; k, p, L = 0, 1.0, math.exp(-lam)
        while True:
            p *= rng.random()
            if p <= L:
                break
            k += 1
        out.append(max(1, min(2 * rbar, 1 + k)))
    return out


def tensor_sum(t):
    t = t.detach().double()
    return {"sum": float(t.sum()), "sumsq": float((t * t).sum()), "first": float(t.flatten()[0])}


def main(full=True):
    ref = {"torch": torch.__version__, "python": sys.version.split()[0], "shared": SHARED, "arms": {}}
    lam = 2.0; pr = [math.exp(-lam) * lam ** k / math.factorial(k) for k in range(6)]
    pmf = {min(6, 1 + k): p for k, p in enumerate(pr)}; pmf[6] = pmf.get(6, 0) + 1 - sum(pr)
    er = sum(r * p for r, p in pmf.items())
    ref["rln_train_depth_pmf"] = pmf; ref["rln_train_E_r"] = er
    ref["rln_depth_sequence_seed1"] = knuth_r(1); ref["rln_depth_sequence_seed2"] = knuth_r(2)
    (OUT / "arms.json").write_text(json.dumps({"shared": SHARED, "arms": ARMS}, indent=1) + "\n")
    ids, tgt = fixture_ids()
    for a in ARMS:
        s = spec(a)
        m = build(s, seed=1234)
        tot, comp, blk = counts(m)
        d, f = s["d"], s["ffn"]
        formula_blk = 4 * d * d + 2 * d * f + 9 * d + f
        nblk = len(m.blocks)
        rec = {"spec": s, "n_params": tot, "components": comp, "params_per_block": blk, "unique_blocks": nblk,
               "formula_block_check": formula_blk == blk,
               "formula_total": nblk * formula_blk + NV * d + 2 * d + (2 * d if s.get("loop") else 0),
               "block_apps_eval": m.block_apps(eval_depth=True)}
        assert rec["formula_total"] == tot, (a, rec["formula_total"], tot)
        fl = {}
        rs = [1, 2, 3, 4, 5, 6] if s.get("loop") else [None]
        for T in (256, 512, TG.GOAL_MAX + TAC_MAX_P):
            for r in rs:
                if T != 512 and r not in (None, 3):
                    continue
                fw, tr = flops(m, T, r)
                fl[f"T{T}" + (f"_r{r}" if r else "")] = {"fwd_per_pos": fw, "train_per_pos": tr}
            print(a, T, "done", flush=True)
        if s.get("loop"):
            fl["T512_train_expected_over_r"] = sum(fl[f"T512_r{r}"]["train_per_pos"] * p for r, p in pmf.items())
        rec["flops"] = fl
        if full:
            sd = m.state_dict()
            rec["init_seed"] = 1234
            rec["init_checksums"] = {k: tensor_sum(v) for k, v in sd.items()}
            rec["init_sha256"] = hashlib.sha256(b"".join(v.detach().contiguous().numpy().tobytes() for v in sd.values())).hexdigest()
            m.eval()
            if s.get("loop"):
                m.r_eval = 3
            with torch.no_grad():
                lg = m(ids).float()
            loss = F.cross_entropy(lg.view(-1, NV), tgt.view(-1), ignore_index=-100)
            rec["F1_eval_forward"] = {"loss": float(loss), "logits": tensor_sum(lg), "logit_0_0_:5": lg[0, 0, :5].tolist()}
        ref["arms"][a] = rec
        print(a, tot, flush=True)
    # tiny exact-parity fixtures
    tiny = {"d": 64, "h": 4, "ffn": 128}
    for a in ARMS:
        s = spec(a, tiny)
        m = build(s, seed=7)
        r_train = 4 if s.get("loop") else None
        keep = torch.ones_like(ids, dtype=torch.bool); keep[1, :3] = False         # left padding on row 1
        ids2 = ids.clone(); ids2[1, :3] = TG.PAD
        res = {"spec": s, "seed": 7, "ids": ids2, "keep": keep, "tgt": tgt}
        for mode in ("train", "eval"):
            if mode == "train":
                m.train()
                if r_train:
                    m.r_now = r_train
            else:
                m.eval()
                if r_train:
                    m.r_eval = 3
            m.zero_grad(set_to_none=True)
            lg = m(ids2, keep=keep).float()
            loss = F.cross_entropy(lg.view(-1, NV), tgt.view(-1), ignore_index=-100)
            res[f"{mode}_logits"] = lg.detach().clone(); res[f"{mode}_loss"] = float(loss)
            if mode == "train":
                loss.backward()
                res["grads"] = {k: p.grad.detach().clone() for k, p in m.named_parameters() if p.grad is not None}
        res["state_dict"] = {k: v.clone() for k, v in m.state_dict().items()}
        res["r_train"] = r_train; res["r_eval"] = 3 if r_train else None
        fn = OUT / "fixtures" / f"tiny_{a}.pt"
        torch.save(res, fn)
        ref.setdefault("tiny_fixtures", {})[a] = {"file": fn.name, "sha256": hashlib.sha256(fn.read_bytes()).hexdigest(),
                                                   "train_loss": res["train_loss"], "eval_loss": res["eval_loss"],
                                                   "n_params": sum(p.numel() for p in m.parameters())}
    (OUT / "reference.json").write_text(json.dumps(ref, indent=1) + "\n")
    print(json.dumps({a: (v["n_params"], v["flops"].get("T512") or v["flops"].get("T512_r3")) for a, v in ref["arms"].items()}, indent=1))


if __name__ == "__main__":
    main(full="--no-full" not in sys.argv)
