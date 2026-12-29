"""Item D generation (prereg reports/science_v2/programme_s/itemD_teacher_scaffold_prereg.md §3).
Goedel-Prover-V2-8B (pinned rev dfd02e6), HF transformers, bf16, SDPA; one sample per theorem;
temperature 0.6, top-p 0.95 (top-k 20 from the pinned generation_config.json); max_new_tokens 4096.

usage: python scripts/itemD_generate.py SAMPLE_JSONL OUT_JSONL START END [BATCH]
Resumable: skips sample indices already present in OUT_JSONL. Run with PYTHONPATH=/tmp/lvr-spongn/itemD_pylib.
"""
import sys, os, json, time, hashlib
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = "/tmp/lvr-spongn/hf/goedel_v2_8b"
PROMPT = """Here is a theorem from Mathlib (Lean 4) with its original proof:

```lean4
{code}
```

Rewrite this proof so that the main intermediate facts are stated as `have h : T := by …` steps, each with its own proof, followed by the final steps that use them. Keep the same statement. Use at least two `have` steps.

Before producing the Lean 4 code, provide a detailed proof plan outlining the main proof steps and strategies.
The plan should highlight key ideas, intermediate lemmas, and proof structures that will guide the construction of the final formal proof.
End with the complete rewritten theorem in a single ```lean4 code block."""


MATHLIB = "/tmp/lvr-spongn/lean/prover/.lake/packages/mathlib"


def code_of(r):
    """The declaration exactly as in its source file: from the start of decl_line to the end of the `by` block."""
    lines = open(f"{MATHLIB}/{r['file']}", encoding="utf-8").read().split("\n")
    (l2, c2) = r["by_end"]
    txt = "\n".join(lines[r["decl_line"] - 1:l2 - 1] + [lines[l2 - 1][:c2]])
    assert txt.rstrip().endswith(r["proof"].rstrip()), r["file"]
    return txt


def main():
    sample, out, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    bs = int(sys.argv[5]) if len(sys.argv) > 5 else 32
    S = [json.loads(l) for l in open(sample)]
    done = set()
    if os.path.exists(out):
        done = {json.loads(l)["i"] for l in open(out)}
    todo = [i for i in range(a, min(b, len(S))) if i not in done]
    tok = AutoTokenizer.from_pretrained(MODEL); tok.padding_side = "left"
    attn = "sdpa_paged" if os.environ.get("ITEMD_MODE") == "cb" else "sdpa"
    global model
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16, attn_implementation=attn).cuda().eval()
    json.dump({"prompt_template_sha256": hashlib.sha256(PROMPT.encode()).hexdigest(), "prompt_template": PROMPT},
              open(os.path.join(os.path.dirname(out), "prompt.json"), "w"), indent=1)
    t_all = time.time(); ntok = 0
    if os.environ.get("ITEMD_MODE") == "cb":   # continuous batching (HF generate_batch, paged SDPA); bs = chunk size
        return run_cb(S, todo, out, bs, tok, t_all)
    with open(out, "a") as fo:
        for k in range(0, len(todo), bs):
            idx = todo[k:k + bs]
            msgs = [tok.apply_chat_template([{"role": "user", "content": PROMPT.format(code=code_of(S[i]))}],
                                            tokenize=False, add_generation_prompt=True) for i in idx]
            enc = tok(msgs, return_tensors="pt", padding=True).to("cuda")
            torch.manual_seed(20261230 + idx[0])
            t0 = time.time()
            with torch.no_grad():
                g = model.generate(**enc, do_sample=True, temperature=0.6, top_p=0.95, top_k=20, max_new_tokens=4096,
                                   pad_token_id=tok.pad_token_id)
            dt = time.time() - t0
            new = g[:, enc["input_ids"].shape[1]:]
            for j, i in enumerate(idx):
                ids = new[j].tolist()
                n = len(ids)
                while n and ids[n - 1] == tok.pad_token_id:
                    n -= 1
                text = tok.decode(ids[:n], skip_special_tokens=True)
                hit_cap = n >= 4096
                ntok += n
                fo.write(json.dumps({"i": i, "file": S[i]["file"], "decl_line": S[i]["decl_line"], "out": text,
                                     "gen_tokens": n, "hit_cap": hit_cap}, ensure_ascii=False) + "\n")
            fo.flush()
            print(json.dumps({"batch_first": idx[0], "n": len(idx), "sec": round(dt, 1),
                              "prompt_tok": enc["input_ids"].shape[1], "elapsed": round(time.time() - t_all, 1),
                              "gen_tok_total": ntok}), flush=True)


def run_cb(S, todo, out, chunk, tok, t_all):
    from transformers import GenerationConfig
    gc = GenerationConfig(max_new_tokens=4096, do_sample=True, temperature=0.6, top_p=0.95, top_k=20,
                          eos_token_id=[151645, 151643], pad_token_id=tok.pad_token_id,
                          block_size=int(os.environ.get("ITEMD_BLOCK", "128")),
                          num_blocks=int(os.environ.get("ITEMD_NBLOCKS", "0")) or None,
                          max_batch_tokens=int(os.environ.get("ITEMD_MBT", "0")) or None)
    ntok = 0
    with open(out, "a") as fo:
        for k in range(0, len(todo), chunk):
            idx = todo[k:k + chunk]
            ids = [tok.apply_chat_template([{"role": "user", "content": PROMPT.format(code=code_of(S[i]))}],
                                           tokenize=True, add_generation_prompt=True) for i in idx]
            torch.manual_seed(20261230 + idx[0])
            t0 = time.time()
            with torch.no_grad():
                res = model.generate_batch(inputs=ids, generation_config=gc, progress_bar=False)
            dt = time.time() - t0
            byprompt = {}
            for r in res.values():
                byprompt.setdefault(tuple(r.prompt_ids), []).append(r)
            nfail = 0
            for i, p in zip(idx, ids):
                rs = byprompt.get(tuple(p)) or []
                if not rs or rs[0].error:
                    nfail += 1; continue                    # not written: retried on resume
                g = list(rs.pop(0).generated_tokens)
                n = len(g)
                while n and g[n - 1] == tok.pad_token_id:
                    n -= 1
                text = tok.decode(g[:n], skip_special_tokens=True)
                ntok += n
                fo.write(json.dumps({"i": i, "file": S[i]["file"], "decl_line": S[i]["decl_line"], "out": text,
                                     "gen_tokens": n, "hit_cap": n >= 4096}, ensure_ascii=False) + "\n")
            fo.flush()
            print(json.dumps({"chunk_first": idx[0], "n": len(idx), "failed": nfail, "sec": round(dt, 1),
                              "elapsed": round(time.time() - t_all, 1), "gen_tok_total": ntok}), flush=True)


if __name__ == "__main__":
    main()
