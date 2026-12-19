# R-tok stage 1: tokenization and identifier pointer (PRELIMINARY: NLL only, search pending)

Status: preliminary. The dev searches are queued under the GPU lock, about 1 h each in FIFO. Those searches decide this. A final version, `2026-12-19_rtok_pointer.md`, will replace this file. **Do not change production tokenization on this evidence alone.**

**Update 19 Dec 07:40.** Dev search, 710 theorems: chars 84, B16 63, S16 59 verified (C vs subword p < 0.005; rtok_audit §8). Recommendation 1 is now supported by search, not only by NLL. The S16P search is pending, after a loader-bug re-run.

## Recommendation (provisional)
1. **Keep a character-level tactic decoder as the default** for small from-scratch provers (≤10M). On the tactic-NLL metric it is still best.
2. **If you use a subword or lexical vocabulary** (for sequence length, throughput or scaling), **add an identifier copy route.** It is cheap and consistently helps: −0.008 to −0.035 nats/char across a 3-point lr grid. It is the best subword arm.
3. Plain BPE vs our lexical segmentation (seg16) is a wash once the lr is tuned (0.679 vs 0.695). Do not invest in lexer-aware vocabularies without a copy route.

## Mechanism
The tactic decoder is a Transformer (d 320, L 4) over [goal + retrieved premises | tactic].
- **Copy keys.** Every identifier in the context has a key at its last token.
- **Gate.** At each tactic position, g = σ(w·h) mixes the routes: p = (1−g)·p_vocab + g·Σ_{keys with identifier x} softmax(q·k).
- **Copy action.** A copy emits the identifier's whole token span at once.
- **Training.** The loss marginalises per identifier span over (copy whole span, generate pieces) using `logaddexp`. It sums only the two canonical paths, so it is an upper bound on the NLL.
- **Decoding.** Decoding uses a joint action space of vocab tokens and copy keys. A copy queues the span's tokens, which are then forced.

The pointer adds about 0.2M parameters (pq, pk: d×d; pg: d→1) and one extra attention read per position.

## Evidence
Setup:
- 505k (goal, tactic) train records, 30k steps, batch size 64, one seed.
- dev_nll_char = tactic NLL / (chars + 1) on a fixed 2000-example dev sample.
- lr grid 1e-4 / 3e-4 / 1e-3, applied to every arm.

| arm | 1e-4 | 3e-4 | 1e-3 | best | tokens/tactic |
|---|---|---|---|---|---|
| C (characters) | 0.676 | 0.631 | **0.609** | 0.609 | 43.2 |
| S16 (seg16, 17.8k) | 0.772 | 0.695 | 0.697 | 0.695 | 15.9 |
| **S16P (seg16 + pointer)** | 0.746 | 0.687 | 0.662 | **0.662** | 15.9 |
| B16 (byte BPE 16k) | 0.763 | 0.681 | 0.679 | 0.679 | 15.8 |

Diagnosis, from a by-class analysis (reports/prover/rtok_audit.md §6):
- About 70% of the subword deficit vs characters is on **identifiers already present in the context**: C 0.556 vs S16 0.743 nats/char on 27% of characters.
- On symbols, numerals and EOS the subword arms are as good or better.
- Context coverage is matched across arms: identifiers were visible in ≥99% of examples.

Uncertainty:
- One seed.
- S16P was added after the stage-1 freeze, so it is exploratory (protocol Amendment 1).
- NLL is an upper bound for S16P, so the true gain may be larger.
- **NLL has not been shown to predict search success here.**

## Overhead
- Training: S16P took 9.4–10.7 ks for 30k steps vs 6.7 ks for S16. Both arms were co-scheduled with other runs on the L40S under different loads, so the timings are not isolated and the ratio is an upper bound. An isolated throughput benchmark is pending.
- Decoding: about 2.7× fewer steps per tactic than characters, plus one copy-score head per step.

## When it should help, and limits
- It should help most when the tactic reuses hypothesis names and lemma names from retrieved premises.
- It does not help with lemmas absent from the context. Those were 57% of identifier characters, and on them chars ≈ BPE.
- Retrieval recall (gold premise in top-16 for 36% of records) caps the copy benefit.
- Scaling: it is untested above 10.8M. The character model's copy advantage may shrink as subword models grow, so re-check at 30M before committing.

## Reproduce (main)
Training:
```
python scripts/train_tacgen.py "$(sed -n 1p configs/rtok_s1p.jsonl)"   # lr1e-4; lines 2,3 = 3e-4, 1e-3
```
Tokenizers are in /tmp/lvr-spongn/rtok/{seg16,bpe16}. To rebuild them, run `scripts/build_rtok.py`.

Per-class NLL:
```
python scripts/rtok_nll_by_class.py --attach <run_dirs...>
```

Dev searches:
```
NOWAIT=1 STATES=prefix GUARD=true scripts/p2_dev.sh rtok auto:<run>
```
Run them under `gpucoord.py run --isolated`. Code: `encode_ptr`, `ptr_nll`, `TacGen(ptr=True)` in scripts/train_tacgen.py; `_sample_ptr` in scripts/m4_search.py.
