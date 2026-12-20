# Prospective 100–150M pilot assessment

## Interim judgment

**Defer. No larger pilot is authorized.** [E20](pretrain.md) confirmed a formal curriculum effect at both widths after calibrating ordinary AdamW. On seeds 29 and 41, increasing pretrained capacity gave eight and 11 more applicable actions. Strict proofs changed by −2 and +6. Exactly one additional strict proof count beyond automation per seed came at 2.29× the fitting time. At the original .001 peak, 38M C beat the lower-rate selection on overall coverage for seed 29 but contributed fewer proofs outside controls. [E19](../training/density.md) separately showed a cost to repeating a smaller pool. Improve distinct training supply and evaluate multistep yield before funding the next size.

This decision does not require beating symbolic automation outright. A useful reason to investigate more capacity would be repeatable improvement in confirmed open transitions or incremental multistep coverage that still grows with increased distinct data, even with weak greedy completion. First examine paired E19–E23 evidence, both selected AdamW widths, comparable training compute and added proof coverage under independent attempts or search. Require a recoverable stable schedule, measured throughput, a prospective evaluation and a new owner decision before launch. Do not promote a recipe on NLL alone.

## Candidate if a later pilot becomes justified

* Fix the character alphabet, RoPE, pre-norm dense decoder, tied embeddings and BF16 causal attention, 512 positions per block. A possible 16-layer model with width 768, 12 heads of dimension 64 and SwiGLU hidden 2,048 has **113,688,576** trainable parameters by arithmetic, including 417,024 embedding weights. No larger model was instantiated. Use ordinary AdamW with clipping at one, 5% warmup and cosine decay to 10% within each stage, retaining the stage reset. Transfer a validated width-aware recipe only if E21 improves the relevant endpoints at the same tuning effort. Pilot the first few hundred steps for clipping, throughput, memory, resume and step-to-weight ratios before committing the full budget.
* Start with a target of **at least 100–125M distinct screened dense positions** before 250M next-token predictions, limiting the average reuse to 2–2.5 passes. This is an engineering target for a short pilot, not a compute-optimal estimate. Use screened Lean source and packed goal trajectories with provenance and no exact visible goal reuse in the supervised stage. Set the mixture using the smaller-scale evidence. Current disjoint evidence supports only 48.97M positions, which would require 5.1 passes. Retain the smaller comparison until real supply improves. Locked competition sources remain ineligible. Follow with 12,000 supervised updates at batch 32, or 384,000 draws from the 223,421-example v2 pool if unchanged. Rebuild the prompt exclusions against the longer tail. The longer schedule will leave fewer candidate pretraining rows. Label counts and matched source availability must be measured again.
* Pair two seeds with a newly trained 38.24M control at the same data and scheduling choices. Use an equal-budget rate screen and retain the alternative 38M longer-trained control if the comparison is intended to isolate capacity at equal compute. Pre-register fresh development support and paired comparisons before any readout. Include exact replay, symbolic and name baselines, independent diverse draws and a fixed Lean-call multistep budget. No locked test readout.

## Order-of-magnitude cost

At fixed padded shape, E17 C measured 545,297 and 237,832 positions/s. Approximate sustained 6ND throughput was 37.1 and 54.6 TFLOP/s. At the same arithmetic efficiency the proposed size would yield about 54–80k positions/s. This extrapolates from smaller models. Attention, optimizer, data movement, memory pressure and activation recomputation can all change it. An actual larger-model throughput or peak-memory measurement does not exist.

| Work | Padded positions | Approximate training FLOPs | Loop hours | Reserve including 30% |
|---|---:|---:|---:|---:|
| 113.69M single fit | 446.61M | 304.65 PFLOP | 1.55–2.30 | 2.02–3.00 h |
| 38.24M matched-data fit | 446.61M | 102.46 PFLOP | .52 | .68 h |
| Two seed pairs | 1.786B | 814.21 PFLOP | 4.14–5.64 | 5.4–7.4 h |

This table assumes 250M dense positions plus a fixed padded tail of 196.608M positions. It excludes acquisition, evaluation and tuning. A separate 38M fit at matched approximate compute would need about 1.328B positions per seed, about 2.0 exclusive hours per seed including reserve. That much repetition on a small pool changes the scientific comparison. Budget two extra 10%-length rate probes per size at around .6–.8 hours combined, a further 1–2 GPU hours for bounded inference, and initially 12–20 CPU hours for greedy checks and controls. With two seeds × two sizes × 512 sites × eight attempts, 16,384 slots at 2–5 CPU seconds each add roughly 9–23 CPU hours before successful replays, reduced by exact caching. Set aside a separate Lean-call budget for multistep work. The initial matched-data campaign would therefore need roughly **7–11 exclusive GPU hours** before a compute-matched extension, or approximately the same elapsed training and inference time on uncontended Ribeiro (11–17 hours if a 65% share returns). Add the [corpus acquisition and verification budget](../datasets/next_cycle.md) separately. These projections create no reservations and confer no authorization.

## 20 December · Data constraint after E31b

Keep the larger pilot deferred. With a 12,000-step action stage the existing pool could provide only **75.17M** distinct dense input positions even after including rendered kernel proofs, documentation and definitions, using every formal block and relaxing component proportions. The [paired tail audit](../datasets/definitions.md) measured approximately 104.1M with 3,200 steps and 89.2M with 6,400. A 250M prediction schedule on the longer-tail pool averages 3.33 passes. The 100–125M planning target needs another 25–50M eligible positions, more if the renderings or docs fail an effectiveness test. With that shortfall, first compare fewer dense updates or a shorter action stage at the smaller widths. Avoid optimizing for a token threshold by discarding useful supervision. E21b did not justify changing AdamW, E28 demonstrated deterministic recovery, and E24 did not establish a reliable pretrained proof advantage for 38M.

## 20 December · After matched compute and the kernel pilot

The E29b interaction favored width on applicable actions. Additional proof counts over automation were variable and the larger model did not consistently benefit from including the new text at all. The 11M model with longer exposure to E23 broad gained slightly on raw verified counts at approximate padded compute parity but consumed about 49% more device time. Neither result warrants a 100–150M launch. E34's fixed-slate ranking is a more promising near-term use of these models. Compare ranking against stronger controls and the cost of simply making more Lean calls before increasing scale.

## 20 December · Verified alternative supervision

Defer a 100–150M run. [E37](../training/local_policy.md) used 925 audit-passing goals. On a new 256-site panel, 33 of 37 possible first-slot wins and 7 of 8 possible wins beyond automation were already available to a cheap exact-spelling rule. Neither the [linear ranker](../training/pair_control.md) nor any of the 16 adaptations improved on the 33. Larger models had higher in-sample pair accuracy. No width advantage in proof yield appeared. The proposal set limits this diagnostic. Continuing to optimize these same 8-name lists as the primary outcome would have little power to resolve scaling. Measure access to nonlocal names, multiple action types and viable proof trajectories next. Preserve the E30 repeated-exposure contrast as a separate question.

## E52 · Arithmetic update after E50

**Design only.** The current cap of 50M is enforced by the decoder before allocation. Run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.pilot_projection` for the no-allocation projection. Read four completed fit summaries per width, both E23 broad and E29b expanded, using the median throughput including checkpoint saves. All figures below are conditional planning estimates. They confer no authorization.

For the 113,688,576-parameter configuration above and paired 38M controls use 15,259 dense steps (250,003,456 predictions) followed by 12,000 action steps (196,608,000 padded slots). The combined exposure is about 304.65 PFLOP per candidate using 6ND. The action stage may provide only 14.4M actual labels. [E50](../datasets/subterms.md) raises the available dense ceiling to 210.85M at seed 29, so one pass through every block plus 19% repetition could supply that dense stage. That would place excessive weight on intermediate proof terms without evidence of utility. Use 100–125M or more distinct screened positions in a mixture validated first at the authorized sizes. Recheck individual source repetition and actual action-tail exclusions. Avoid treating 210.85M as independent information.

| Future component | From 11M arithmetic efficiency | From 38M arithmetic efficiency |
|---|---:|---:|
| Candidate padded positions per second | 53,152 | 78,800 |
| Approximate peak allocation, GiB | 14.59 | 12.49 |
| Two 113.69M fits, GPU hours | 4.67 | 3.15 |
| Two matched-data 38M fits | 1.06 | 1.06 |
| Short learning rate screens and recovery | 0.44 | 0.32 |
| Core subtotal | 6.17 | 4.53 |
| Optional additional 38M matched-6ND pair | 3.15 | 3.15 |

The estimates assume similar arithmetic efficiency within each reference column. Peak scales the observed non-parameter allocation by width times depth and adds 16 bytes per parameter for FP32 weights, gradients and two optimizer moments. Data residency, fusion, attention kernels and allocator behavior can change this. The candidate state is approximately 1.27 GiB. Allow 2.97 GiB per candidate run for an old and temporary optimizer state plus the saved first stage. Retain at least 24 GiB of free scratch for paired checkpoints and diagnostic runs on top of corpus storage.

If separately approved, start with the AdamW reference. Compare three 1,200-update rates per width around the smaller validated peak with a matched selection rule and a 600-update recovery allowance per width. This allowance covers a short uninterrupted control and the same trajectory split at interruption. Repeat the E28b deterministic test including optimizer, RNG and phase-boundary identity before the full schedule. Abandon or revise the projection if unstable, if peak exceeds the configured process limit, or if measured speed cannot support paired evaluation. Preserve at least 20% timing headroom. Allow three additional GPU hours for paired generation and feedback, then reassess after measured E47 costs. This gives a provisional **9–11 GPU hours** for the core study. Equal-6ND controls at 81,050 steps each would add roughly 3.15 hours before headroom. Plan CPU verification separately. The resource forecast alone is insufficient to start.
