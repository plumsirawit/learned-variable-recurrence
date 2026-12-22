#!/usr/bin/env python3
"""Programme C portable parity fixtures (JSON only, synthetic alphabet, no historical vocabulary or pickles).

Writes reports/science_v2/programme_c/portable/:
  alphabet.json            synthetic alphabet -> ids (specials PAD 0, SEP 1, EOS 2, UNK 3) and G4 structure ids
  encode_cases.json        loader/encoder cases: raw (goal, tactic) -> kept?, ids, prompt length (incl. truncation at
                           goal_max 1200, UNK, tactic strip-after-length-filter, empty tactic, 193-char tactic)
  fixture_<layout>.json    per layout (dense L4, dense L8, R-LN, G4) at d 32, h 2 (head 16), ffn 64:
                           spec, parameters (name -> shape, flat float32 values), ids, keep, tgt,
                           train (r = 4 for R-LN): logits, loss, gradients; eval logits/loss at r in {1, 3, 6} for
                           R-LN (r = 3 primary), single eval for dense; G4: the boolean structure mask
  MANIFEST.json            sha256 of every file, generator commit-independent description
Values are float32 written as decimal (Python repr of the float32 value: exact round trip).
Usage: pc_portable_fixtures.py   (CPU, deterministic, < 1 CPU-min)"""
import hashlib, json, os, sys
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"] = ""
REPO = Path(__file__).resolve().parent.parent
sv = sys.argv; sys.argv = [sv[0], json.dumps({"device": "cpu"})]; sys.path.insert(0, str(REPO / "scripts"))
import train_tacgen as TG  # noqa: E402
sys.argv = sv
import torch, torch.nn.functional as F  # noqa: E402
torch.use_deterministic_algorithms(True); torch.set_num_threads(2)
TG.GOAL_MAX = 1200
OUT = REPO / "reports/science_v2/programme_c/portable"; OUT.mkdir(parents=True, exist_ok=True)
CHARS = list("abcdefxyzn01+=<→⊢∀∃:,. ") + ["\n"] + list("([{⟨⦃)]}⟩⦄")
VOCAB = {ch: i + 4 for i, ch in enumerate(CHARS)}; NV = len(VOCAB) + 4
LOOP = {"pre": 1, "core": 2, "coda": 1, "r": 3, "ln": True}
TINY = {"d": 32, "h": 2, "ffn": 64, "goal_max": 1200}
LAYOUTS = {"dense_L4": {"L": 4}, "dense_L8": {"L": 8}, "rln": {"loop": LOOP}, "g4": {"L": 4, "gmask": {"band": 16}}}
ARM_OF = {"dense_L4": ["D4-42M"], "dense_L8": ["D8-42M", "D8-84M"], "rln": ["R-LN-42M", "R-LN-21M"], "g4": ["G4-42M"]}


def fl(t):
    return [float(x) for x in t.detach().float().flatten().tolist()]


def write(name, obj):
    p = OUT / name; p.write_text(json.dumps(obj, separators=(",", ":")) + "\n"); return p


def ids_fixture(B=2, T=40, seed=5):
    g = torch.Generator().manual_seed(seed)
    ids = torch.randint(4, NV, (B, T), generator=g)
    br = [VOCAB[c] for c in "([{⟨\n)]}⟩"]
    for b in range(B):
        for j in range(1, T, 5):
            ids[b, j] = br[(j // 5 + b) % len(br)]
        ids[b, 24 + b] = TG.SEP; ids[b, -1] = TG.EOS
    keep = torch.ones(B, T, dtype=torch.bool); ids[1, :3] = TG.PAD; keep[1, :3] = False
    tgt = torch.full((B, T), -100, dtype=torch.long)
    for b in range(B):
        s = 24 + b; tgt[b, s:T - 1] = ids[b, s + 1:]
    return ids, keep, tgt


def main():
    files = []
    st = TG.struct_ids(VOCAB, 16)
    files.append(write("alphabet.json", {"alphabet": CHARS, "vocab": VOCAB, "specials": {"PAD": 0, "SEP": 1, "EOS": 2, "UNK": 3},
                                         "n_embeddings": NV, "struct_ids": st}))
    # encoder / loader cases
    cases = []
    raw = [("x : n\n⊢ x = x", "rfl"), ("⊢ a + b = b + a", "  simp [add_comm]  "), ("a" * 1300 + "\n⊢ b", "exact c"),
           ("⊢ ζ = ζ", "rfl"), ("⊢ a", "   "), ("", "rfl"), ("⊢ a", "x" * 192), ("⊢ a", "x" * 193), ("⊢ a", " " + "x" * 191 + " ")]
    for g, t in raw:
        kept = bool(t.strip()) and len(t) <= TG.TAC_MAX and bool(g.strip())      # train_tacgen.load: length on RAW tactic
        rec = {"goal": g, "tactic_raw": t, "kept": kept}
        if kept:
            s, p = TG.encode(g, t.strip(), VOCAB); rec.update(ids=s, prompt_len=p, tactic_stripped=t.strip())
        cases.append(rec)
    files.append(write("encode_cases.json", {"goal_max": TG.GOAL_MAX, "tac_max": TG.TAC_MAX,
                                             "rule": "keep iff tactic.strip() nonempty and len(raw tactic) <= 192 and goal.strip() nonempty; "
                                                     "ids = vocab(goal[-1200:]) + [SEP] + vocab(tactic.strip()) + [EOS], unknown -> UNK 3; "
                                                     "prompt_len = len(goal ids) + 1; loss targets = ids[prompt_len:] predicted from positions prompt_len-1 .. len-2",
                                             "cases": cases}))
    ids, keep, tgt = ids_fixture()
    for lay, extra in LAYOUTS.items():
        spec = dict(TINY); spec.update(extra)
        torch.manual_seed(7); m = TG.model_from_spec(spec, NV, VOCAB)
        rec = {"layout": lay, "arms": ARM_OF[lay], "spec": spec, "init_seed": 7, "ids": ids.tolist(), "keep": keep.tolist(),
               "tgt": tgt.tolist(), "forward_call": "logits = model(ids, keep=keep)  (keep masks padded KEYS; diagonal always allowed)",
               "loss": "cross_entropy(logits.view(-1, V), tgt.view(-1), ignore_index=-100, reduction='mean')",
               "parameters": {k: {"shape": list(v.shape), "values": fl(v)} for k, v in m.state_dict().items()}}
        m.train()
        if m.loop: m.r_now = 4
        lg = m(ids, keep=keep).float(); loss = F.cross_entropy(lg.view(-1, NV), tgt.view(-1), ignore_index=-100); loss.backward()
        rec["train"] = {"r": 4 if m.loop else None, "loss": float(loss), "logits": fl(lg),
                        "grads": {k: fl(p.grad) for k, p in m.named_parameters()}}
        m.eval(); rec["eval"] = {}
        for r in ([1, 3, 6] if m.loop else [None]):
            if r: m.r_eval = r
            with torch.no_grad():
                le = m(ids, keep=keep).float()
            rec["eval"][str(r) if r else "default"] = {"loss": float(F.cross_entropy(le.view(-1, NV), tgt.view(-1), ignore_index=-100)),
                                                       "logits": fl(le)}
        if m.struct is not None:
            rec["struct_mask"] = m.struct_mask(ids).int().tolist()
        files.append(write(f"fixture_{lay}.json", rec))
    man = {"generator": "scripts/pc_portable_fixtures.py", "torch": torch.__version__, "dtype": "float32 CPU",
           "acceptance": "max|Δ| <= 1e-5 on logits and grads, |Δloss| <= 1e-6 (fp32 CPU); exact equality of ids, prompt_len, struct_mask",
           "files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    write("MANIFEST.json", man)
    print(json.dumps(man, indent=1)); print({p.name: p.stat().st_size for p in files})


if __name__ == "__main__":
    main()
