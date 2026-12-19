# R-tok stage 1: tokenization and identifier pointer (FINAL, 19 Dec 08:20)

Status: concluded on dev (NLL + proof search). One seed. S16P is post hoc. No locked test was spent.

## Recommendation
1. **Keep a character-level tactic decoder** for small from-scratch provers (tested at 10.8M; re-check at 30M before scaling). It is best on NLL (0.609)
   and on proof search (84/710 dev, +auto, harness v2).
2. **Do not switch to a subword or lexical vocabulary without a copy route.** Plain BPE16 (63) and lexical seg16 (59)
   are significantly worse on search than chars (p ≤ 0.005). Their deficit is in copying identifiers from the context.
3. **The identifier pointer is the transferable mechanism.** On seg16 it gives NLL 0.695 → 0.662 and search 59 → 73
   (p = 0.08). C vs S16P is 84 vs 73 (n.s.). If you need a shorter output sequence (S16P uses 2.7× fewer decoding
   steps per tactic), use S16P, not S16 or B16.
4. **Portfolio: tested, no gain.** At a matched budget, C k4 + S16P k4 proves 87 vs 84 for C alone (n.s.). The earlier union of 104 mostly reflects sampling noise: related policies differ on about 60 dev theorems per run. Treat dev differences under about 20 proofs as noise.

**Noise note (19 Dec 10:35).** A re-run of the same C model proved 92, against 84 for the first run (46 discordant theorems; union 111). Single dev runs are noisy at about ±5 proofs. Pooled C (R = 2) vs S16P: +15, p = 0.035. The recommendation stands and is now firmer. Practical corollary for engineering: independent re-sampling of the same policy is a strong, cheap baseline (84 → 111 at 2× budget). Compare any representation or architecture change against a budget-matched repeated search.

**Final R = 3 result (19 Dec 16:20, rtok_protocol Amendments 2–3; reports/prover/rtok_rep.json).** Verified proofs per
run on 710 dev theorems: C 84 / 92 / 87 (mean 87.7, pass@3 125); CP (chars + pointer) 81 / 83 / 86 (83.3, 118);
S16P 73 / 68 / 69 (70.0, 100). Sign-flip permutation tests: C − S16P +17.7, p = 0.004; C − CP +4.3, p = 0.46;
CP − S16P +13.3, p = 0.036. Consequences for the recommendations:
- (1) holds, now at R = 3: chars beat seg16 + pointer significantly.
- (3) is narrowed: **the pointer is a repair for subword vocabularies, not an addition to chars.** On chars it gives
  no gain in NLL (0.612 vs 0.609) or search (−4.3, n.s.); the char model already spells context names.
- Do not add the pointer to a char decoder for the sake of accuracy.

## Search evidence (710 dev theorems, +auto, M4 settings, GPU alone)

| arm | verified | vs C (only arm / only C, McNemar p) | search wall (sum over theorems) |
|---|---|---|---|
| C lr1e-3 | **84** | — | 2,979 s |
| S16P lr1e-3 | 73 | 20 / 31, 0.16 | 803 s |
| B16 lr3e-4 | 63 | 15 / 36, 0.005 | 746 s |
| S16 lr3e-4 | 59 | 22 / 47, 0.004 | 509 s |

S16P vs S16 is 35 / 21 (p = 0.08). The subword arms finish faster only because their queues empty sooner: more Lean
errors, so fewer valid children. That is not efficiency per useful step.

## Mechanism
The tactic decoder is a Transformer (d 320, L 4) over [goal + retrieved premises | tactic].
- **Copy keys.** Every identifier in the context has a key at its last token.
- **Gate.** At each tactic position, g = σ(w·h) mixes the routes: p = (1−g)·p_vocab + g·Σ_{keys with identifier x} softmax(q·k).
- **Copy action.** A copy emits the identifier's whole token span at once.
- **Training.** The loss marginalises per identifier span over (copy whole span, generate pieces) using `logaddexp`. It sums only the two canonical paths, so it is an upper bound on the NLL.
- **Decoding.** Decoding uses a joint action space of vocab tokens and copy keys. A copy queues the span's tokens, which are then forced.

The pointer adds about 0.2M parameters (pq, pk: d×d; pg: d→1) and one extra attention read per position.

## NLL evidence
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
