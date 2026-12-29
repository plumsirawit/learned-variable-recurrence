"""BFS-Prover-V2-7B policy wrapper for the open-weight calibration pilot (director de5fdff7 §3).

Drop-in for the harness's policy object: .dev and .sample(goal, k, temp) -> [(tactic, logprob)],
sorted by descending logprob and de-duplicated keeping the higher logprob (as EvalPolicy does).
Everything else in the harness is unchanged (search.py / driver_py.py / mktemp.py / verifier).

  * prompt: f"{state}:::" (model card), raw text, no chat template; state = the harness's goal text
    (Meta.ppGoal, newline-joined), NOT truncated to 1,200 characters (director 29 Dec: our encoder's
    limit is lifted for this model). If the prompt exceeds the context budget, it is cut from the left
    to 4096 - 256 tokens; the count is reported.
  * sampling: k samples at temperature 1.0 (the card recommends none), pure sampling: top_k = 0,
    top_p = 1.0. max_new_tokens = min(2048, 4096 - prompt_tokens) (generation_config.json: 2048).
  * logprob: sum of token log-probabilities of the generated tactic (normalized logits, T = 1).
  * seeding: one model serves several concurrent searches (threads), so the process-global RNG that
    search.py seeds per theorem cannot isolate streams. Generation is serialized under a lock and seeded
    per call with crc32(f"{seed}|{goal}|{n}") where n counts calls for that goal: deterministic per goal
    state regardless of thread interleaving. Recorded as a pilot-wrapper deviation.
"""
import threading, zlib, torch
from transformers import AutoModelForCausalLM, AutoTokenizer

CTX, MAXNEW, MIN_GEN = 4096, 2048, 256


class BFSPolicy:
    def __init__(self, model_dir, device="cuda", seed=41):
        self.dev = torch.device(device)
        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.m = AutoModelForCausalLM.from_pretrained(model_dir, torch_dtype=torch.bfloat16).to(self.dev).eval()
        self.eos = self.tok.eos_token_id
        self.seed = seed
        self.lock = threading.Lock()
        self.calls = {}
        self.stats = {"calls": 0, "prompt_truncated": 0, "max_prompt_tokens": 0, "max_new_tokens_used": 0,
                      "gen_tokens": 0, "gen_s": 0.0, "hit_token_limit": 0}

    def sample(self, goal, k=8, temp=1.0, **_):
        import time
        ids = self.tok(goal + ":::", add_special_tokens=False)["input_ids"]
        with self.lock:
            self.stats["calls"] += 1
            if len(ids) > CTX - MIN_GEN:
                ids = ids[-(CTX - MIN_GEN):]
                self.stats["prompt_truncated"] += 1
            self.stats["max_prompt_tokens"] = max(self.stats["max_prompt_tokens"], len(ids))
            n = self.calls.get(goal, 0); self.calls[goal] = n + 1
            torch.manual_seed(zlib.crc32(f"{self.seed}|{goal}|{n}".encode()))
            max_new = min(MAXNEW, CTX - len(ids))
            t0 = time.time()
            with torch.no_grad():
                inp = torch.tensor([ids], device=self.dev)
                out = self.m.generate(inp, attention_mask=torch.ones_like(inp), do_sample=True, temperature=temp,
                                      top_k=0, top_p=1.0, num_return_sequences=k, max_new_tokens=max_new,
                                      eos_token_id=self.eos, pad_token_id=self.eos,
                                      output_scores=True, return_dict_in_generate=True)
                lp = self.m.compute_transition_scores(out.sequences, out.scores, normalize_logits=True)
            self.stats["gen_s"] += time.time() - t0
        seqs = out.sequences[:, len(ids):]
        res = {}
        for row, l in zip(seqs.tolist(), lp.float().cpu().tolist()):
            n_tok = len(row)
            if self.eos in row:
                n_tok = row.index(self.eos)
            else:
                self.stats["hit_token_limit"] += 1
            self.stats["gen_tokens"] += n_tok
            self.stats["max_new_tokens_used"] = max(self.stats["max_new_tokens_used"], n_tok)
            text = self.tok.decode(row[:n_tok], skip_special_tokens=True).strip()
            if not text:
                continue
            s = float(sum(l[:n_tok + (1 if n_tok < len(row) else 0)]))
            if text not in res or s > res[text]:
                res[text] = s
        return sorted(res.items(), key=lambda x: -x[1])
