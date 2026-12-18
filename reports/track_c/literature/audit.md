# Independent novelty audit · 18 December 2026

This register complements [Ribeiro's catalogue](../../lit/papers.jsonl). Each row links to a primary source checked for this cycle. **A** means abstract, **P** means targeted sections of the full paper, **I** means repository documentation inspected. No paper is marked read end to end, and external results were not independently reproduced. Counts, model releases and claims of priority in abstracts require further verification.

## What changes the ranking

The question “can a prover learn from its mistakes?” is already well populated. PropLogic trains on failed paths. OProver trains on trajectories with retrieval and compiler feedback. A Lean cost router explicitly uses failed attempts to choose continuation or restart. Even stopping and resuming solver processes under learned control predates LLMs. Together these narrow the opportunity to identifying **what information changes which decision**, using verified outcomes for both continuations from the same initial state. Replaying a deterministic closed menu allows that comparison. Extrapolating it to an open generator requires a new test.

A successful tactic can leave a useless subgoal. A valid proof can cost more than the alternative portfolio. A low average cost per attempt can arise simply by dropping valuable long attempts. Track C should compare whole success-versus-resource curves and charge the work that produced each observation. With a fixed menu the probability of solving with any member is a coverage objective. Estimating individual success probabilities can fill the top positions with equivalent actions. Greedy marginal coverage is a necessary control. At one choice it agrees with greedy success ranking.

## Feedback and allocation

| Work | Check | What matters for the experiment |
|---|---|---|
| [Dynamic Strategy Priority](https://ceur-ws.org/Vol-2162/paper-06.pdf) | P, scheduler algorithm | Vampire strategies can be suspended and resumed based on predicted promise. Learned scheduling alone is old. |
| [Contextual submodular prediction](https://proceedings.mlr.press/v28/ross13b.html) | A | Learn ordered lists with diminishing returns. The C01 static list is a strong alternative explanation to sequential memory. |
| [TacticToe](https://arxiv.org/abs/1804.00596) | A | Learns tactic choice from HOL4 proofs and combines it with search. This motivates learned retrieval over past proof situations. |
| [COPRA](https://arxiv.org/pdf/2310.04353) | P, example prompts and A | Explicit wrong steps, error messages and backtracking belong in a full generator comparison. |
| [Learn from Failure](https://arxiv.org/abs/2404.07382) | A | Lean intuitionistic propositional trial-and-error data directly precedes learning from failed branches. Generalization to library proofs remains separate. |
| [3D-Prover](https://arxiv.org/pdf/2410.11133) · [code](https://github.com/sean-lamont/3D-Prover) | P, Tables 6–7 and I | Learns predicted responses, diversity, applicability and runtime. The repo separates ReProver and InternLM environments. A cheaper applicability filter alone would replicate an established premise. |
| [OProver](https://arxiv.org/pdf/2605.17283) | P, Table 3 and A | The paper ablates compiler feedback and retrieval in an iteratively trained workflow. Compares bundled repair contexts, leaving room for a fixed-candidate test of residual reuse. |
| [Optimizing the Cost-Quality Tradeoff](https://arxiv.org/pdf/2606.04883) | P, Figure 5 and Table 3 | Failed proofs inform whether to keep a breakdown. The authors report 24.1% mean cost-AUC reduction against fixed steps, 95% CI 19.0–29.2%, and compare repeated-error and cost limits. Match those controls before claiming learned routing. |
| [VERITAS](https://arxiv.org/abs/2606.19399) | A | Reuses checked partial proofs and routes search with a critic. Treat partial progress and text feedback as separate channels. |
| [JEPA for Lean](https://arxiv.org/abs/2609.32908) | A | Ranking valid successors better can still lead to fewer finished proofs. Test completion before investing in a transition model. |
| [Repair, Retry](https://arxiv.org/pdf/2610.22698) | P, copying cases and A | Failed code can anchor further attempts. Wrong-problem controls separate harmful self-copying from useful diagnosis. Text conditioning on frozen models does not decide the latent-memory question. |
| [Fix, Not Just Resample](https://arxiv.org/pdf/2610.26942) | P, Figure 4, Table for transfer | Bounded repair can help at fixed elapsed budgets. A trained repair model consuming a diagnostic differs from repeatedly prompting a frozen prover. Reproduce the one-repair baseline. |
| [LEVER](https://arxiv.org/abs/2610.11862) | A | Predicted remaining costs enter AND/OR proof search. Completion cost depends on the entire open frontier. |
| [BudgetPV](https://arxiv.org/abs/2611.26906) | A | Heterogeneous solver choice with feedback overlaps any claim about deploying costly solvers only when useful. |
| [Learning How Hard to Think](https://arxiv.org/abs/2410.04707) | A | Estimate marginal benefit for each input. Compare against a static goal-only budget allocator. |

## Search, supervision and representation

| Work | Check | Implication |
|---|---|---|
| [AlphaZero](https://arxiv.org/abs/1712.01815) · [Lean statement curriculum](https://arxiv.org/abs/2202.01344) | A | Search as a teacher precedes our EI results. A theorem has potentially many sufficient proofs and branching obligations. |
| [HTPS](https://arxiv.org/pdf/2205.11491) | P, critic target ablation | Internal nodes labelled via search values beat some hard labels. Censoring by a budget is not a proof of impossibility. |
| [LeanDojo](https://arxiv.org/pdf/2306.15626) | P, split and retrieval design | Premises absent from training make a stronger shift than a random file. Separate inaccessible names from weak ranking. |
| [Graph2Tac](https://arxiv.org/abs/2401.02949) | A | Both online nearest neighbours and definition embeddings exploit Coq library locality. Freeze online adaptation and measure file leakage. |
| [Kimina](https://arxiv.org/abs/2504.11354) · [DeepSeek-Prover-V2](https://arxiv.org/abs/2504.21801) | A | Formal reasoning patterns and recursively assembled subgoal solutions provide different training signals. Their inference tokens and initialization prevent a clean comparison with short tactics. |
| [Goedel-Prover-V2](https://arxiv.org/abs/2508.03613) | A | Scaffolding, self-correction and model averaging change simultaneously. Separate these from architecture. |
| [BFS-Prover-V2](https://arxiv.org/pdf/2509.06493) | P, §2.4.3 | Multi-agent inference shares subgoal solutions. The step checkpoint in another harness omits planner and cache. |
| [AlphaProof](https://www.nature.com/articles/s41586-025-09833-y) · [paper copy](https://rupak.pages.mpi-sws.org/sv2025/assets/pdfs/AlphaProof.pdf) | P, extended data on variants | Problem-specific training uses related statements. Adaptation data and generation cost must be charged separately from a single search. |
| [Nazrin](https://arxiv.org/pdf/2602.18767) | P, atomization and evaluation | Only about 58% atomized under the 3,000-step cap. Conditioning on successful decomposition can remove the hardest examples. Report all eligible goals. |
| [NanoProof](https://arxiv.org/pdf/2610.11605) · [repo](https://github.com/Kripner/nanoproof) | P, evaluation and limitations, I | 50.8% miniF2F-test pass@16 is a system figure. The authors flag limited ablations. The repo documents checkpoint evaluation and sweeps. A compatible downloadable checkpoint was not verified here. |
| [Matched-budget EI and GRPO](https://arxiv.org/abs/2612.08936) | A | Similar full-budget results under matched search tokens motivate a plain verified-imitation control. Token matching alone leaves verifier cost open. |

## Computation and reusable programs

| Work | Check | Implication |
|---|---|---|
| [ACT](https://arxiv.org/abs/1603.08983) · [Universal Transformers](https://arxiv.org/abs/1807.03819) · [recurrent depth](https://arxiv.org/abs/2502.05171) | A | Halting, parameter sharing and extra test depth are distinct interventions. Include fixed, random and oracle depth, plus an untied compute control. |
| [Neural Turing Machines](https://arxiv.org/abs/1410.5401) · [Mamba](https://arxiv.org/abs/2312.00752) | A | External addressing and selective recurrent summaries are candidate memory mechanisms. Compare each to storing exact discrete events. Short logs offer little reason to expect sequence-efficiency gains. |
| [Option-Critic](https://arxiv.org/abs/1609.05140) · [DreamCoder](https://arxiv.org/abs/2006.08381) | A | Learning termination and compressing programs are established. Measure transfer of learned slots and termination under changed argument bindings. |
| [CLRS](https://arxiv.org/abs/2205.15659) | A | Structure intermediate supervision and test size separately. Local reasoning over aligned objects may fail when matching is latent. |
| [Compute-optimal training](https://arxiv.org/abs/2203.15556) | A | Vary training data with capacity at matched computation. Language-model exponents do not give an ATP scaling law. |

Priority for deeper review is the routing paper's counterfactual assumptions, OProver's exact training controls and 3D-Prover's timing harness. No exhaustive novelty search or theorem of independence is implied.

## Later searches in the same cycle

| Work | Check | Implication |
|---|---|---|
| [Neural-guided bidirectional program search](https://arxiv.org/pdf/2110.11536) | P, discussion and A | Exploiting inverse semantics for program synthesis precedes C03. The comparison concerns direction selection in a shared classifier with strictly reversible actions. |
| [Learning Equational Theorem Proving](https://arxiv.org/pdf/2102.05547) | P, action appendix and A | 3SIL and environment-supplied legal actions are precedents. Masking invalid actions cannot itself count as a learned algorithm. |
| [INT](https://arxiv.org/abs/2007.02924) | A | Vary distribution shift explicitly. An unseen length with familiar operators differs from a new axiom system. |
| [Reap](https://arxiv.org/pdf/2611.02678) | P, replay and scoring sections | Replay verification before producing training examples is an important precedent for C00's proposed join. |
| [POMO](https://arxiv.org/abs/2010.16011) | A | Exploit alternative starts and symmetric presentations. C05 compares them under fixed scoring and legal rewrites. |
| [Search on the Replay Buffer](https://arxiv.org/abs/1906.05253) · [Front-to-Attractors](https://arxiv.org/abs/2606.07047) · [subgoal learning](https://proceedings.mlr.press/v235/zhao24h.html) | A | Search over remembered states, meeting targets and subgoal learning are precedents. C07 asks whether learned targeting of a current failed trajectory beats checking all exact intersections in a fixed retry. |
| [MaLeS](https://arxiv.org/abs/1308.2116) · [regularized Spider schedules](https://arxiv.org/abs/2403.12869) | A | Tuning and combining solver strategies is well established in ATP. C09 needs the exact best global portfolio at the actual call budget. |
| [Read et al.](https://arxiv.org/abs/1211.2190) | A | Modeling label dependence and finding better joint decisions are distinct. Compare pair and marginal choices from the very same fitted predictor. |

## Protocol checks after the first readouts

Further targeted PDF inspection, still no full replication.

- [OProver, Table 3 and interaction formulation](https://arxiv.org/pdf/2605.17283) uses the latest attempt and feedback. Its feedback ablation retains 32 first-round candidates and omits refinement. That changes both access to feedback and the opportunity to act again. An equal-number-of-retries control with an unrelated diagnostic is still needed for a causal memory claim.
- [Cost-Quality, §4.1](https://arxiv.org/pdf/2606.04883) sweeps fixed steps and compares to stopping after repeated errors and fixed breakdown budgets. The area comparison interpolates over a shared range and charges effective parameters times generated output tokens. The oracle gets target success probabilities but still routes through an estimator. Neither its cost units nor that oracle match C02's measured verifier-work bound.
- [3D-Prover, §3.1 and Table 2](https://arxiv.org/pdf/2410.11133) samples tactic subsets via a determinantal point process, uses a modified LeanDojo environment with a 600-second proof-attempt timeout and trains one transition model on miniF2F-valid. The comparison is relevant to choosing a diverse set. Timeout and training-source differences limit quantitative transfer to first-step library portfolios.
- [Spider schedules, Algorithm 1](https://arxiv.org/pdf/2403.12869) treats additional time for an existing strategy as an available action, scoring extra coverage per extra time. This full-paper section upgrades the abstract check above. A menu with one fixed timeout per tactic rules out that adaptive action, so the C02 ceiling does not extend to the more general schedule.

- [FrugalML](https://people.eecs.berkeley.edu/~matei/papers/2020/neurips_frugalml.pdf), introduction and selection examples (P). Cost-constrained adaptive predictor selection is established. C11 asks whether a learned policy exceeds all goal-independent mixtures of fixed lists using paired Lean outcomes.

## C15 follow-up

| Source | Check | Constraint on interpretation |
|---|---|---|
| [SATzilla2012](https://ml.informatik.uni-freiburg.de/wp-content/uploads/papers/12-SATzilla-solver-description.pdf) | Opening description | Explicit cost-sensitive selection predates this project. |
| [Hydra-MIP](https://www.cs.ubc.ca/~kevinlb/papers/2011-MIP-HYDRA.pdf) | P, §2.1 | Pairwise forest classifiers can penalize errors according to their actual cost. C15 tests a different factorization of a single solver's incremental yield. |
| [Spider](https://arxiv.org/pdf/2403.12869) | P, §5 | Solver outcome matrices permit offline schedule construction. Conditional selection can fragment scarce training data. |

## C16 follow-up

| Source | Check | Constraint on interpretation |
|---|---|---|
| [Autord and Dehornoy](https://dehornoy.lmno.cnrs.fr/Papers/Dhx.pdf) | P, pp. 6 and 11 | Crossing names and the geometry of local braid relations underlie combinatorial distance bounds. Reduced expressions do not cover arbitrary repeated crossings. |
| [The subword reversing method](https://dehornoy.lmno.cnrs.fr/Papers/Dia.pdf) | P, pp. 33–36 | Repeated occurrences and sparse families support selected optimality certificates. This does not supply a general greedy solver. |
| [NeuRewriter](https://proceedings.neurips.cc/paper/2019/hash/131f383b434fdf48079bff1e44e2d9a5-Abstract.html) | A | Learned local rewriting with region and rule policies already exists. |

## C18 follow-up

| Source | Check | Constraint |
|---|---|---|
| [Felner, Korf and Hanan, Additive Pattern Database Heuristics](https://tzin.bgu.ac.il/~felner/2004/jairpdb.pdf) | A | Exact costs of independent operator effects can be added. C18 needs its own proof of the cost partition. |
| [Learning to Rank for Synthesizing Planning Heuristics](https://arxiv.org/abs/1608.01302) | A | Better state ordering and lower regression error are distinct goals. |
| [Avoiding Errors in Learned Heuristics in Bounded-Suboptimal Search](https://cdn.aaai.org/ojs/21804/21804-77-25847-1-2-20220717.pdf) | A | Learned preferences can affect search without replacing its guarantee. C18 preserves the exact f ordering. |

[Gagliolo and Schmidhuber](https://sferics.idsia.ch/pub/juergen/gagliolo-amai837.pdf) (A) already learn online shares in dynamic algorithm portfolios. C20 asks about first-action complementarity with complete offline feedback and a two-call cap.

## Protocol checks after C21 · 19 December

These targeted paper sections upgrade the earlier abstract checks. The controls below are recommendations for future studies. No current outcome has been reselected.

| Primary source and inspection scope | What the authors actually varied | Consequence for Track C |
|---|---|---|
| [Graph2Tac, appendix L and Fig. 13](https://arxiv.org/pdf/2401.02949) · P | Six Coq nearest-neighbour variants cross access to recent proofs with a limit of 1,000 recent tactics. Earlier proofs in the current file were particularly useful. The short window did poorly when the current file was unavailable. | Compare same-file success lookup against a memory trained on failed attempts. Give both the same prefix, including identical previous theorem availability. Exclude later proofs. Disable cross-goal state for the first failure-only comparison. |
| [Goedel-Prover-V2, Fig. 7](https://arxiv.org/pdf/2508.03613) · P | At pass@32 the revision study separately removes compiler messages and prior reasoning text. The extended study permits five revisions and a 128k context. | The general question of whether error messages help already has a direct ablation. Test the incremental value of a learned event state over equally available messages. Include a matched-length wrong-message control. |
| [DeepSeek-Prover-V2, Fig. 3 and recursive resolution](https://arxiv.org/pdf/2504.21801) · P | Constructs local problems from intermediate assertions. Earlier subgoals may become premises. The training pipeline can select successful decompositions of problems the smaller prover could not initially solve directly. | Count decomposition attempts and premise production. Report failures to extract a type-correct subproblem. Separately evaluate composition when the premises are supplied. |
| [Kimina-Prover Preview, §3.1 and preceding RL details](https://arxiv.org/pdf/2504.11354) · P | Describes format filters, stochastic omission of some negative updates, eight benchmark corrections, independent draws and a server caching environments by import headers. | Pin theorem hashes before comparing pass rates. Report cold and warm setup separately. C21 fresh compilation for every distinct claim is deliberately expensive. Its time curve need not describe a shared server. |
| [Learning How Hard to Think, §3.2](https://arxiv.org/pdf/2410.04707) · P | A batch optimizer uses predicted incremental rewards. An offline version bins held-out queries by predictions and assigns a common budget within each bin. | C21 also looks up an allocation. Its bins count constants and its outputs choose distinct tactics with different costs. Neither conditional budgets nor table lookup are novel. The evidence concerns a measured, verified Lean comparator under file-density shift. |

The [matched-budget EI/GRPO report](https://arxiv.org/abs/2612.08936) remains A. Its abstract explicitly warns of a single run per comparison and different rankings from cheap evaluation. The PDF and code could not be inspected on this pass. For [BudgetPV](https://arxiv.org/abs/2611.26906) and [Lean JEPA](https://arxiv.org/abs/2609.32908) the full papers were also unavailable on this pass. Treat the earlier entries as discovery-level evidence only.
