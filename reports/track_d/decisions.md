# Decision value of remaining work

## Prospective ranking at 21:18 UTC on 20 December

The registered queue remains in its original dependency order. Rank by **expected decision value per remaining exclusive GPU-hour**, ignoring sunk cost. For transparency use a judgmental probability of settling the named choice times an impact weight (3 changes the research programme, 2 changes a training recipe, 1 tunes a setting), divided by the midpoint remaining time. These estimates are prioritization judgments, not measured probabilities. Differences within a factor of two are weak guidance. A credible negative can settle a choice.

| Rank | Registered work | Decision and scaling risk | Probability × weight | Remaining GPU h | Points/h |
|---|---|---|---:|---:|---:|
| 1 | [E61](training/fresh.md) | Decide whether a matched EI proposal has measurable supply. Sampling could reverse the greedy verdict. A larger policy might cross the threshold later. | .85 × 3 | .10–.16 | 19.6 |
| 2 | [E57](scaling/deferred.md) | Choose whether to invest in a capacity-by-feedback comparison. Extra breadth may rescue a weaker greedy ranking or wash out a local advantage. | .65 × 3 | .25–.40 | 6.0 |
| 3 | [E58](training/label_control.md) | Determine whether verified replacement labels add value over the same human prompts. Richer procedures could reverse a tie among short actions. | .65 × 2 | .35–.47 | 3.2 |
| 4 | [E53](scaling/exposure.md) | Decide whether to preserve the broader mixture in a demonstrator. A width-by-variety interaction could change with longer training. Essential parent of E57 and E59. | .55 × 2 | .43–.48 | 2.4 |
| 5 | [E59b](scaling/transfer_rate.md) | Retain or change the ordinary AdamW transfer reset. A larger model might be more sensitive to forgetting. One matched control suffices. | .50 × 1 | .65–.80 | .69 |

E59a checkpoint analysis is a high-value CPU-only comparison run beside E53. No ratio is assigned to zero GPU cost. E57 is likely to dominate elapsed time. E47's 1,024 sites imply up to 262,144 calls for eight policies and two restarts at 16 including confirmations per restart, about 233 CPU hours at 3.2 seconds per call before exact reuse. E61 has 32,768 slots, up to 87 CPU hours with triple checks at that rate. E58's four new controls across two seeds have 65,536 eight-way slots. Cache hits and failed parses reduce these bounds. Account for actual CPU work independently and do not open a new experiment while waiting.

## Decisions to stop

* Terminate further fixed eight-name reranking, linear-versus-neural selector variations and unconditioned allocation tricks where inexpensive controls repeatedly match them. Keep the identifier heuristic, symbolic search and linear retrieval controls in comparisons. Reopen only with materially different candidate support, genuine states or capacity.
* End raw snippet length permutations, small architectural retuning, repeated width parameterization sweeps, and optimizing human NLL without verified transfer. Preserve conventional AdamW. A new context representation must improve action coverage or permit a previously impossible proof.
* End repeated cached greedy mining after E54 and raw V3 transcript ingestion. Require fresh yield or independently executable short procedures. Stop lexical-only micro-acquisition as a substitute for new checked supervision. Reopen on verifiable import closures or a new licensed source.
* End additional D0 depth sweeps in this cycle. Defer RLVR, preference optimization and evolution strategies until replayable diversity, reward variation and baseline transfer justify them. Do not keep a GPU occupied while waiting for evidence.

## Priority for a new allocation

First verify that a source can furnish enough **independent, replayable short procedures** for the [same-prompt ablation](training/distillation.md). Prefer training-only human roots with reconstructible teachers. Test student-specific difficulty selection against uniform and difficulty-stratified controls after measuring fresh stochastic reliability. Compare EI only if E61 clears its supply gate. Next, test controlled transfer at a changed scale if the pilot's question cannot be answered by those comparisons. It is legitimate for a bounded capacity change itself to reopen a family. No small-model win over automation is required. Every proposal must satisfy the [decision record](ROADMAP.md) before scheduling.
