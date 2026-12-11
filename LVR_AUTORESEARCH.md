# Learned Variable Recurrence (LVR)
## Autonomous experimental research specification

**Version:** 1.0 — 11 December 2026  
**Research owner:** Sirawit Pongnakintr  
**Target:** I-MATH UZH `ribeiro` (expected single NVIDIA L40S, 48 GB VRAM; verify on host)  
**Initial window:** 12–13 December 2026 (shared weekend access, Europe/Zurich)  
**Continuation window:** 14–31 December 2026, during confirmed reservation periods only  
**Status:** Proposed protocol; no experiments have yet been executed.  
**Agent:** Any authorized coding/research agent. No dependence on Codex, Claude Code, Gemini, or a particular API.

---

## 0. Mission and operating contract

You are the autonomous research engineer for LVR. Starting from this document and an otherwise empty repository, implement, test, train, evaluate, analyze and document a small-scale study of learned input-dependent recurrent computation. The owner wants to spend his attention on other research, including algebraic geometry; do not require routine decisions from him.

**Core question:** Can a small neural network acquire the computational capabilities of a much larger model by learning to reuse its parameters an input-dependent number of times? Do sequentially composed recurrent modules, and then hierarchical modules, improve this trade-off further?

This is a scientific experiment, not a request to produce a positive result. A rigorous negative or inconclusive result is acceptable. The goal is useful evidence about architectures, not a benchmark record. Implement and attempt all three gates, even if an earlier gate fails; record why a gate cannot be evaluated if genuinely blocked. The term *gate* denotes an architecture family, not a requirement that preceding results be positive.

### Immutable constraints

- Main student models have approximately **2M total learned parameters** (target 2,000,000, tolerance ±5%; absolute hard ceiling <10,000,000). Count every learned component, including embeddings, encoder, decoder, controller, merger, normalization and auxiliary heads used during inference. Report training-only learned parameters separately and include them in training accounting. No hidden teacher, external reasoning engine or symbolic solver at student inference.
- Use one GPU at most; do not assume exclusive ownership, especially on weekends. Never interfere with anyone else's jobs or circumvent quotas, permissions, reservation systems or local policies.
- No scaling-law project now. Treat cross-scale transfer of architecture rankings as an **untested working assumption motivating cheap experiments**, not a finding. A single small-size experiment says nothing definitive about 1B models. Do not spend the run on parameter sweeps. Width adjustments for matching parameters are allowed.
- Keep the primary benchmark, split hashes, scoring, architecture labels, and evaluation protocol fixed after preregistration. Debug on separate toy/dev samples. No training or tuning on locked test/OOD cases, including using an agent to inspect individual failures and then modify models.
- No paid model APIs, remote compute, credential extraction, policy overrides, unattended privilege escalation, public posting, or actions outside the assigned repo and authorized local resources. No automatic external data upload. Use local git commits; only push if explicitly authorized and configured by the owner.
- No Lean proving, large LLM pretraining, formal universal computation claims or speculative architecture expansions in the core run. A future transfer study can follow from the findings.
- Do not silently discard failed runs, replace negative seeds, or claim simulated/estimated metrics are measurements. Preserve configs, logs and resource consumption for failures. Any departures from this protocol must be recorded before a new run and labeled exploratory.

## 1. Hypotheses and decision hierarchy

Let teacher T be an untied Transformer trained on the same algorithmic tasks, and let each student S have approximately P=2M parameters. Let A(S) be macro exact-match accuracy over the fixed primary validation or locked test tasks (as appropriate), and let C(S) be mean actual logical inference compute in FLOPs per example. Measure wall-clock and accelerator memory separately.

- **H1a (reuse):** Fixed-depth weight sharing beats an untied student at equal parameter count, with the cost of additional computation explicitly reported. Also compare at matched inference FLOPs where attainable.
- **H1b (variable recurrence):** The upfront depth predictor in Gate I improves the accuracy/compute trade-off relative to fixed-depth and random-depth controls on the same recurrent backbone. More loops alone are not evidence for H1b.
- **H1c (distillation):** An LVR student absorbs teacher behavior more efficiently than a parameter-matched untied student under the same supervision and training budget. Compare teacher–student accuracy gap, teacher-agreement, and KD-vs-ground-truth improvements. A teacher that is not materially stronger is not a valid test of capability compression.
- **H2 (sequential modules):** Gate II improves upon Gate I at matched total parameters and inference budget, and benefits from independently controlled stage depths relative to its own fixed-stage control.
- **H3 (hierarchical modules):** Gate III improves upon Gates I/II at matched total parameters and inference budget, particularly on compositional tasks, and benefits from variable depths relative to its own fixed-tree control. A hierarchy-specific claim additionally requires a topology/merge control (Section 6).
- **Generalization question:** Does any advantage persist on held-out computational depths and compositions? Report negative transfer and overthinking (decreasing accuracy with more iterations).

Primary estimand: paired macro exact-match difference at matched parameter and average inference FLOP budgets on the locked IID suite, under matched *realized* training compute. Prespecified companion results: OOD suite, data-matched training comparison, depth curves, and teacher-distillation comparison. Scores per million parameters are secondary (rank equivalent to accuracy when P is equal). Do not conflate training FLOP and data matching: recurrent networks may process fewer examples for the same compute.

### Practical success criteria

Report estimates, uncertainty and costs rather than a binary verdict alone. For each gate, classify as `supported`, `negative`, `inconclusive`, or `blocked`. A practically meaningful win is ≥2 percentage points macro accuracy at matched compute (±10% mean logical FLOPs; actual parameters within tolerance), or ≥15% less mean inference FLOPs at matched accuracy (within 1 percentage point), with a paired interval excluding no improvement for the respective metric and direction consistent across at least three independent seeds for a confirmed claim. These thresholds are design choices, not mathematical constants. If only one seed or unmatched resources exist, label provisional. Use held-out development data for model selection, not the locked test suite. Avoid interpreting a failure to reject as proof of equivalence. Treat other contrasts as secondary; report multiple comparisons and use Holm correction for confirmatory gate comparisons if formal p-values are provided.

## 2. Hardware, scheduling and shared-resource etiquette

L40S hardware nominally has 48 GB memory and BF16 tensor cores; actual device count, drivers, available memory, CPU, RAM, disk, reservations and policies are **unknown until verified locally**. Do not assume the machine has the same resources as other UZH or ETH hosts. Confirm host, `nvidia-smi`, CUDA/PyTorch support, `lscpu`, cgroup/affinity limits, `free -h`, `df -h`, quota, and local guidance. Save non-sensitive environment summaries to `reports/environment.md` (omit other users' identities and paths). The owner's claimed reservation is not a substitute for checking access conditions.

### Conservative shared profile (default, especially weekend 12–13 Dec)

- One GPU process, sequential experiments. Start with ≤12 GiB *peak observed* VRAM including overhead; target 8–10 GiB. Reserve at least 12 GiB of device free memory for others, and only increase local batch size within this profile if policy permits. `torch.cuda.set_per_process_memory_fraction` may be an additional guard, not a guarantee of total VRAM. Check allocated and reserved peaks and `nvidia-smi` utilization.
- CPU threads/workers across the entire job: at most `min(8, max(1, floor(available_logical_CPUs/4)))`; count main process and libraries, not just DataLoader workers. Set OMP/MKL/OpenBLAS and PyTorch thread counts accordingly. Use 0–2 data workers initially. RAM target ≤min(16 GiB, 25% of effective RAM limit) subject to measured available memory. Stream synthetic samples, no giant dataset cache.
- Use lower CPU and I/O priority where permitted (`nice -n 15`, `ionice -c 3` if supported). These **do not lower CUDA scheduling priority**. Prefer small bounded microbatches and periodic cooperative yielding. No GPU exclusivity, persistence mode changes, clock/power changes, device resets, or killing other users' processes.
- Poll utilization, free memory and local reservation/job status at least every 60 seconds or between short chunks. If someone else needs the GPU, policy changes, other GPU work begins competing, free memory falls below the reserve, or the job exceeds its resource cap: checkpoint and release the GPU promptly, then wait without a GPU context, or stop. If another GPU workload is already present, default to deferring unless policy and actual contention permit cooperative use. Never monopolize the node just because it was initially idle. Use only idle CPU capacity for lightweight work while waiting; avoid busy polling.
- User-accessible `STOP` sentinel in repo root: check at least every 60 seconds and before every run, save and exit cleanly. Handle SIGINT/SIGTERM, and use chunk timeouts. A `PAUSE` sentinel may checkpoint and release resources until manually removed; do not remove either sentinel yourself. Avoid spawning detached processes the owner cannot inspect. If approved, a single named tmux session is sufficient; never arrange self-restart, cron, system services or persistent remote access.

### Confirmed reservation profile (14–31 Dec)

Only when current local reservation and institute policy actually allow prioritized use, switch explicitly to `reserved` profile. Start with a VRAM target ≤32 GiB (hard stop for this study at 36 GiB observed), ≤75% of effective CPU cores and RAM, at least 8 GiB RAM headroom if available. Still one GPU job, checkpointable, and honor other users and any local policy. Revert to shared profile whenever reservation is not confirmed (including weekends). All caps may be lowered on contention or local policy; do not raise the caps autonomously. End the work at the earlier of the actual reservation end and **31 December 2026, 18:00 CET**, unless the owner explicitly changes this deadline. Do not keep jobs alive just to consume an allocation.

### Engineering time/compute budgets

These are upper bounds and priorities, not predictions of wall-clock completion. Measure throughput first, extrapolate pessimistically, and reduce optional work as needed.

| Stage | Initial GPU-active budget | Priority |
|---|---:|---|
| Preflight + unit tests + pilots | 1 h | P0 |
| Teacher and untied baseline | 4 h | P0 |
| Gate I and matched controls | 6 h | P0 |
| Gate II and matched controls | 5 h | P0 |
| Gate III and matched controls | 6 h | P0 |
| Preliminary diagnostics + report | 2 h | P0 |
| Replications and budget matching | up to 30 h additional | P1 |
| Distillation factorial and ablations | up to 25 h additional | P1 |
| Optional external datasets / teachers | up to 8 h additional | P2 |

Weekend hard cap: 24 GPU-active hours total, and stop by 13 Dec 23:59 CET or earlier per policy. Cumulative cap through December: 90 GPU-active hours including the weekend; budgets are not entitlements. Allocate dynamically, reserve 10% of each window for evaluation/checkpointing, and finish minimal evidence on all gates before spending on extensive tuning. If feasibility is poor, shorten pilots equally, checkpoint incomplete runs and label them. CPU-only smoke tests should always be possible, not a substitute for GPU results. If the agent runs out of context/credits, leave a restartable checkpoint and clear handoff. Do not invent a way to continue without an active authorized agent.

## 3. Repository and reproducibility

Use Python 3.11/3.12 (or existing supported version), PyTorch with CUDA (prefer installed compatible build), NumPy, PyYAML, pytest, matplotlib; SciPy/pandas optional. Prefer pure PyTorch SDPA, no custom CUDA kernels or distributed training initially. Use a local virtualenv or an approved container; no sudo. Lock actual versions and record torch/CUDA/driver/GPU, git commit and config hash. Do not install speculative dependencies system-wide. Local filesystem logging only; no W&B unless explicitly authorized. Set HF/torch caches in approved storage if used. Use `safetensors` or own trusted checkpoints; never execute downloaded remote Python code.

Suggested structure (agent can improve implementation without changing the protocol):

```text
LVR_AUTORESEARCH.md             # this document, immutable
README.md                       # reproducible setup/run/resume commands
pyproject.toml / requirements.lock
configs/{base,teacher,untied,gate1,gate2,gate3,controls}/
lvr/{data,models,heads,training,evaluation,compute,resources}.py
scripts/{preflight,freeze_benchmark,run_matrix,evaluate,report}.py
tests/
benchmarks/manifest.json        # versioned splits + hashes; test access isolated
runs/<run_id>/{config.yaml,metrics.jsonl,summary.json,checkpoints/}
reports/{environment.md,preregistration.md,experiment_ledger.tsv,STATUS.md,FINAL_REPORT.md}
reports/figures/
```

Every run gets immutable ID/config, status, parent checkpoint hash if applicable, data seed, init seed, git commit, training objective, params, wall/active time, peak memory, examples, tokens, cumulative logical training FLOPs, validation metrics and chosen stopping rule. Save optimizer/scheduler/scaler states, Python/NumPy/torch RNGs, sampler cursor, stage, config, and resource time counters every ≤10 minutes or 500 updates and on orderly interruption. Use atomic writes. Keep best and latest plus a small number of milestone checkpoints; default disk cap 15 GiB for core study, adjust downward if quota requires. Never delete user data; delete only regenerable project artifacts within explicit retention policy. Gitignore weights, caches, credentials, raw bulky logs and environment secrets. Keep summaries and small plots versioned. Document all commands; one command should launch/resume a queued run matrix, one should regenerate report from saved measurements.

Seeds: data seed family 20261211 (split derivation via stable hash), initialization seeds 17, 29, 43; seed 17 for pilots, all three for confirmation. Separate tuning seeds (e.g. 101) if required. Record determinism settings and operations that are nondeterministic. Use consistent data ordering across models for example-matched runs.

## 4. Fixed synthetic reasoning benchmark (LVR-Synth v1)

Use procedurally generated tasks with exact symbolic labels, not a language-model-generated corpus. The exact solver is for dataset generation and metrics only. No answer computation, oracle depth, ground-truth traces or solution hints in the model's input. The architecture must discover computation from data. All models share a common structured token interface, no natural-language tokenizer overhead. Train a multitask model to share representations; per-task results are required. Separate difficulty metadata for reporting only unless explicitly present in the task definition.

### Tasks (all four primary)

**T1. Pointer chasing (sequential dependency).** A random function on N=32 labeled vertices with a start vertex and requested hop count h. Predict f^h(start). Generate random permutations of vertices as functions with random relabeling; optionally a separate stress set with general functions. Input is a canonical ordered table of (vertex, successor), start, and h. Hold N and padded length constant while varying h. Train h uniformly 1–8; IID same range; OOD h=9–16 (uniform). Include h=1 controls. Short cycles and identity coincidences may make some examples easy; record cycle length, optionally separate long-cycle subset as predeclared diagnostic. Hop count is explicit input, so this task tests computation allocation with observable difficulty, not inference of unknown difficulty.

**T2. Permutation word evaluation (composition).** N=8, with random input permutation sigma and word w over alpha (rotate positions by +1), beta (swap positions 0 and 1). Apply operations left-to-right to the array and output all eight entries. Fix exact action conventions and unit-test against direct composition. Generate words of lengths 1–8 train/IID, 9–16 OOD, with fixed padding to 16. Sample uniformly and track reduced/effective difficulty (cancellations, rotations). Secondary held-out composition split may use predetermined motifs absent from training. No requirement that shortest word length equals nominal length. This tests application of primitives, not group membership or learning to sort.

**T3. Modular expression trees (hierarchical composition).** Binary expressions over F_17 with leaves uniformly in 0–16 and internal operations `+`, `-`, `*`. Represent as fully parenthesized prefix or prefix with explicit arities; decoder predicts root value. Train maximum tree depth 2–3 (uniform by depth), IID same, OOD maximum depths 4–5, using fixed input padding (max 63 nodes at depth 5). Generate shape from recursively branching with a forced spine guaranteeing requested max depth and random side branches, ensuring depth/shape distribution is recorded; include balanced and skewed OOD subsets. Depth 1 is a separate small sanity-check set, not part of primary split (its finite support is too small for the proposed sample counts). Avoid constant-expression dominance; report identities/zero cases as diagnostic, don't change benchmark post hoc. No pre-evaluation or tree reduction in encoder. This directly stresses hierarchy but does not reveal a particular solution decomposition to the model.

**T4. Terminal pointer chasing (latent difficulty).** N=32, start vertex, table of successors or terminal marker; predict terminal vertex. Plant a chain from start to a terminal of length h (number of edges), randomize all labels, and fill unused vertices with independently generated transitions ending in terminals or cycles not reachable from start. Only the reachable chain is guaranteed acyclic. Train/IID h=1–8, OOD h=9–16. No h token; same padded shape and noise statistics across h where possible. Ensure non-chain transitions don't reveal chain membership through trivial distribution artifacts: use multiple distractor paths/terminals with comparable local degree distributions; record generator diagnostics and test shortcut baselines. This is the main test of upfront difficulty prediction versus online halting.

### Dataset and split commitments

- Per task: streaming training pool of up to 250,000 unique examples (1M across suite), deterministic train IDs. Development validation: 2,048 IID and 2,048 OOD examples per task. Locked test: 4,096 IID and 4,096 OOD examples per task. Use disjoint seeds and canonical input hashes; deduplicate across splits and within each test. For finite small subspaces (e.g. small expressions), draw globally without replacement where feasible, otherwise enumerate distinct cases or use a documented stratification adjustment **before freeze**. Avoid leak via equivalent representations; record collision/overlap checks, template and relabel invariance tests. OOD depth range is known at design time, examples/labels locked. Training never uses OOD-depth examples in the core experiment. Dev OOD is available only for explicitly exploratory tuning, not core model selection.
- Mix training tasks uniformly (round-robin or stratified batches), difficulty uniformly by task. Store fixed evaluation arrays and metadata or deterministic manifests plus hashes; make `freeze_benchmark` refuse overwriting an existing manifest. Preregister exact generation and data before core runs. Test scoring script should only export aggregate metrics unless doing post-freeze analysis. Because a local autonomous agent can technically access all files, this is a procedural holdout, not cryptographic blinding; disclose this limitation. Keep a fresh owner-run replication split as optional future confirmation.
- Encode with shared fixed vocabulary (target ≤128, may extend to ≤256 before freeze) and task/role tokens. Include distinct PAD, task, QUERY, operation, number and terminal symbols. Use learned token embeddings plus deterministic sinusoidal or rotary positional encodings, padding mask and fixed layout. No gold-dependent features. Append task-agnostic output query slots (8 for all tasks, unused slots masked in loss); no output tokens given as input. Encoder sees full input bidirectionally, decoder reads query slots and uses common categorical output projection. All tasks fit ≤160 tokens; choose exact bound from generator unit tests before freeze. Use same vocabulary, representation, masks and output heads across students and teacher. Do not bucket batches by hidden difficulty in core.
- Exact-match per example: all required output positions correct, even if invalid permutation; invalid or malformed counts as failure. Macro accuracy averages four task exact-match rates equally, separately IID and OOD. Secondary token accuracy, NLL, per-depth accuracy, chance/majority/shortcut baselines, teacher agreement. No pass@k sampling, reranking, or test-time solver in core. Deterministic argmax outputs.
- Independent reference solvers and generator invariants: brute checks for small graphs/words/trees, relabeling invariance, forward-vs-inverse convention tests, reproducibility, split disjointness, padding invariance, no input/label leakage. Unit test against hand-calculated examples before freeze. Audit input metadata channels. For T4, train a cheap non-iterative bag/linear shortcut diagnostic; report if it succeeds.

**Optional extension, only after primary results:** permutation sorting (N=8, distinct values, predict sorted original position indices; beware trivial constant sorted values), and synthetic equational proof construction with a checker. Use separate versioned suite; never substitute it for primary. An external benchmark such as the algorithmic tasks from Looped Transformers for Length Generalization may be used if license/code/data are verified and revisions pinned, with its original evaluation documented. Do not fetch large corpora for this phase.

## 5. Model specification

All main architectures are encoder–decoder in the broad sense, operating on the same token sequence with appended output queries. Latent state z has shape [batch, sequence, width]; no mandatory single-vector bottleneck. Padding mask is carried through every operation. Use pre-norm residual Transformer blocks: LayerNorm or RMSNorm (choose once), bidirectional multi-head self-attention with PyTorch SDPA, FFN expansion 4, GELU, residuals, no dropout initially (or uniformly tuned from {0, 0.05}), final normalization. No learned step embeddings in the canonical gates: each recurrent map is literally the same function at each iteration. Encoder and decoder may each be one untied block, decoder followed by query readout. Encoder embeddings and output heads are shared within each model across tasks, not across separately trained models. H sees masked mean of non-padding latent tokens and output-query pooled features, then a two-layer MLP with hidden width about d/2 and categorical logits. Keep step cost positive and finite. No oracle difficulty metadata in heads.

**Sizing algorithm:** search widths divisible by 8 or 16 (e.g. d=128,144,160,176,192,208,224,256), with head dimension 32 where possible or a suitable integral head count (4 or 8 heads). Choose the architecture-specific width and block count nearest 2M parameters while honoring architecture semantics, tie rules and ±5% tolerance; record exact values before first training. Approximate starting point: d=192, E and D one block each, two core blocks (untied or tied as specified); a block is about 12d² weights. Gate III can use narrower width to account for three core blocks and learned merges. Adjust FFN widths slightly if needed; don't pad counts with unused weights. If no feasible match, select a common reachable budget below 10M, document before freeze, and rerun all families at it. For within-backbone fixed/random controls retain H in the model for matching accounting, report its inactive status and also effective used parameter count; don't artificially inflate a competing model's count to claim a win. Prefer genuinely comparable fixed controls trained with the same backbone. Teacher: d≈384, 16–20 total independent blocks (including E,D), target 25–40M; if throughput is insufficient use 12–20M and report changed teacher capacity, not as a student scaling study. Use identical token interface.

### Untied baseline U and teacher T

```
z = E(x)
for B in independent_blocks:
    z = B(z)
return D(z)
```

U is parameter matched, teacher is intentionally larger. Train both on true labels. U receives the same KD treatment as recurrent students in distillation comparisons. Also train a compute-matched untied baseline using narrower/deeper blocks, if feasible; report its parameter count and don't confuse this with the parameter-matched U. Width/depth trade-offs can confound architecture effects: report latent widths, block sizes and both comparison types.

### Gate I: single learned variable recurrence (LVR-I)

Canonical mathematical definition:

$$z=E(x),\quad k=H_1(z)\in\{1,\ldots,K\},\quad y=D(R_1^k(z)).$$

R_1 is one shared stack of two Transformer blocks initially. K=8 core applications for primary training, with max 16 individual block evaluations. H_1 is an *upfront* predictor, not an online stopping policy. Keep the actual recurrence integer at inference (argmax or a validation-fixed budget offset as defined later). Do not give the recurrence counter to R_1. Use static `forward_at_depth` for forced-depth controls. A stochastic categorical policy is permitted during training, not mandatory at inference.

```
z0 = E(x)
p = softmax(H1(z0))
k = choose_integer(p)
z = z0
for t in range(k):
    z = R1(z)
return D(z)
```

### Gate II: sequential learned variable recurrence (LVR-II)

$$z_0=E(x),\quad k_i=H_i(z_{i-1}),\quad z_i=R_i^{k_i}(z_{i-1}),\quad y=D(z_m).$$

Primary m=2, one Transformer block each, independent learned weights R_1 and R_2; each k_i in 1..8. Maximum 16 individual block evaluations. Each head observes the actual output from previous stage. Fixed order, distinct modules, no external routing or semantic specialization imposed. Do not replace by an ordinary loop of the concatenated stack. Record joint depth histogram, head entropy, per-stage forced-depth ablations and whether specialization emerges. A diagnostic may swap R_1/R_2 with their associated heads only at evaluation, clearly labeled OOD intervention. Gate II is not arbitrary word generation; selecting arbitrary module order is a separate future variant.

### Gate III: hierarchical learned variable recurrence (LVR-III)

Canonical fixed rooted ordered tree S_1=(2,3), S_2=S_3=empty. Each node has one independent Transformer block R_i and its own upfront H_i. Leaf k_i∈1..5; root k_1∈1..6; total maximum 16 individual block evaluations. Each child sees exactly the same input z in the canonical design; each head sees its node input before child evaluation. The root merge is ordered and trainable, with no hidden extra reasoning steps.

$$
A(z,i)=\begin{cases}
R_i^{H_i(z)}(z) & S_i=\varnothing,\\
R_i^{H_i(z)}\big(L_i(A(z,j_1),\dots,A(z,j_m))\big) & S_i=(j_1,\dots,j_m).
\end{cases}
$$
$$y=D(A(E(x),1)).$$

```
def A(z, i):
    k = choose_integer(H[i](z))
    if children[i]:
        a = [A(z, j) for j in children[i]]
        z_next = L[i](concat(a, dim=-1))
    else:
        z_next = z
    return repeat(R[i], z_next, k)
```

Use L_1(a,b)=LayerNorm(W[a;b]+bias+(a+b)/2), tokenwise, ordered concatenation, learned projection 2d→d. Mask padding consistently. Do not give oracle subproblem decomposition, gold parses or per-branch targets. Count both branches' work even if parallelized. Use sequential branch execution in shared mode for memory predictability. Record root and leaf depths, branch representation similarity, merger ablations and possible specialization. Gate III has fixed topology; no learned S_i or unbounded structural recursion. A deeper 7-node tree, distinct learned child projections, or dynamically selected tree are optional after core comparison only, with matched parameters and costs, clearly separate. Finite caps and finite state mean these experiments cannot establish Turing completeness.

## 6. Required matrix and controls

All runs use the same train/validation data, output target, tokenizer, inference scoring, initialization scheme (where relevant), and declared training budget. Inference comparisons are performed by constructing a validation-selected accuracy/compute frontier, not just comparing maximum loop counts. Three seeds for final confirmatory runs if available. The weekend target is one-seed preliminary coverage of every canonical gate and its same-topology control.

| ID | Family | Control policy / objective | Required status |
|---|---|---|---|
| T | Large untied teacher | CE | P0 |
| U | Small untied | CE | P0 |
| I-F | Single shared stack | fixed/sampled depth training; fixed inference | P0 |
| I-A | Gate I | upfront learned depth | P0 |
| II-F | Sequential modules | fixed stage depths | P0 |
| II-A | Gate II | upfront learned stage depths | P0 |
| III-F | Fixed tree | fixed node depths | P0 |
| III-A | Gate III | upfront learned node depths | P0 |
| I-R / II-R / III-R | Corresponding trained backbone | input-independent randomized schedules | P0 evaluation controls, no new training required |
| U-KD / I-A-KD / II-A-KD / III-A-KD | Same students | teacher KD plus CE | P0 for U and I if teacher qualifies; P1 for II/III |
| I-F-KD / II-F-KD / III-F-KD | Same fixed controls | KD plus CE | P1 |
| I-Online | Single shared stack | online halting, sees current z_t | P1 |
| II-3 | Three sequential modules | match III parameters and per-module caps as possible | P1, required for a strong hierarchy-specific claim |
| III-Mean | Tree | replace learned ordered merger with parameter-accounted symmetric mean control | P1 |
| U-C | Untied | inference compute matched, parameter count reported | P1 |

Important: a fixed policy control must be competitive. Train I-F at sampled depths uniformly over 1..8 with deep supervision or a prespecified fixed depth, select the best fixed depth on validation; evaluate several fixed depths. II-F / III-F train using sampled legal schedules or a prespecified fixed schedule, evaluate validation-selected static schedules. Warm-start adaptive gates from these same-topology checkpoints. Include an equal-additional-training control: continue the fixed model for the same further training FLOPs/data as adaptive fine-tuning. Head-only experiments on a frozen backbone can also be compared directly against the very same backbone with fixed and shuffled policies. For random controls shuffle predicted depth schedules across examples (within task, across difficulties) to preserve depth distribution without targeting individual examples; additional global shuffle tests task allocation. For Gate II where later heads depend on earlier states, store whole realized schedule and replay it on a different example. Report mean FLOPs, not just identical total loops when width differs. Random policy seeds frozen.

For matched comparisons choose one or more anchor budgets from the intersection of validation-attainable mean FLOP ranges (suggested 4, 8, 12 individual-block equivalents at reference width, with encoder/decoder overhead counted). Select before locked test evaluation. If no intersection, report Pareto frontiers with no matched claim. No interpolation presented as a measured point; if interpolation is useful, label explicitly. Never claim a gain just because I-A uses more computation. Compare same-backbone heads also at matched mean number of loops.

## 7. Training and discrete control optimization

### 7.1 Common training

Use AdamW (betas 0.9, 0.95, weight decay 0.01, grad clip 1.0), BF16 autocast on supported GPU with FP32 loss/reductions, FP32 optimizer states. LR 3e-4 initially, warmup 3% then cosine to 10% initial LR; effective batch 128 examples via microbatch 16 or 32 and gradient accumulation. Adjust microbatch without changing effective batch if possible. No FP8 or activation compression in the core. Start eager; compile static shapes only after profiling; include compile time separately. Activation checkpointing if necessary. Track gradient norms, NaN/Inf, saturation and hidden state norms by depth. Use the same initialization family (e.g. standard truncated normal std 0.02 or framework default, decide and record). If recurrence unstable, test pre-norm/residual initialization and shared residual scaling on dev; no step-conditioned weights in canonical run.

Pilot: 200–500 optimizer updates per family; target ≤10 minutes per pilot after profiling, abort broken pipelines. Main budget anchor: U trained up to 6,000 optimizer updates at batch 128 (768,000 examples); measure its actual logical train FLOPs B. Primary training is matched to B across students (±10%), including warmup, auxiliary-depth losses, distillation work on student side, and head fine-tuning. A separate data-matched run/checkpoint at 768k examples is required for finalists if feasible, even if it costs more compute. Use intermediate checkpoints to avoid redundant retraining where possible; report if differing LR schedules affect comparison. Teacher receives up to 12,000 updates or allocated wall budget; use validation patience 5 checks, with checks every 250–500 updates. Teacher generation/cache cost is separate and included in full pipeline accounting. Fit B downwards based on pilot estimates and weekend time before core launch, uniformly; record original and realized targets. If <500 steps feasible, report pilot evidence only. No hidden extra training for one family. Prefer a small predeclared dev LR sweep {1e-4, 3e-4, 1e-3}, at most 3 short trials per family, with equal per-family tuning FLOP allowance. Do not tune test metrics. Record all tuning costs. If resources allow later, expand uniformly, not only for preferred model.

### 7.2 Ground-truth and teacher supervision

CE is mean token cross-entropy over required output slots, then mean over examples (so T2 doesn't dominate). KD: train own larger untied T on generated tasks, freeze, and cache teacher logits for the same train IDs when economical, otherwise compute under no_grad in chunks. Never use teacher test outputs for training. Evaluate teacher independently. Only proceed with core capability-compression claim if teacher exceeds U by ≥5 percentage points on IID dev (or has a clearly larger OOD advantage, reported separately); otherwise mark teacher weak, improve within budget or skip KD claim. Synthetic exact labels remain authoritative.

$$\ell_k=(1-\eta)\,CE(y,q_k)+\eta\,\tau^2\,KL(q_T^{(\tau)}\Vert q_k^{(\tau)}),$$

with η=0.5, temperature τ=2, equal slot masking. Report CE-only, KD+CE and optionally KD-only ablation (not required). No teacher traces or hidden-state matching in core; optional trace supervision is a distinct task and must apply to all baselines. Cache logits in FP16 with metadata/hash, verify tolerance. If using a fixed teacher across seeds, disclose that uncertainty is conditional on this teacher. On later runs replicate teacher if budget permits. No claim of compressing a teacher merely because the student matches easy ground-truth labels: compare agreement on cases where teacher and U differ, train CE-only student, assess gap and error transfer. Report total pipeline cost and teacher parameter count even though teacher isn't used at inference.

### 7.3 Gate I: exact expected categorical objective

Let p_k=softmax(H(z)/temperature)_k. Compute trajectory z_1,...,z_K and all decoded costs ℓ_k. Train with

$$J=\sum_{k=1}^K p_k(\ell_k+\lambda c_k) + \mu\frac1K\sum_{k=1}^K\ell_k - \gamma\,\mathcal H(p),$$

where c_k is logical core compute normalized to the maximum (or total cost normalized by a fixed reference; choose once). Auxiliary μ and entropy γ prevent starvation. Start with fixed/sampled-depth warmup (roughly first 60% of budget) with uniform coverage; then head-only training on frozen trajectories (next 15%); then joint fine-tuning (last 25%), with μ=0.2, γ=0.01 annealed to 0, λ initial 0.1. Stage fractions measured in FLOPs, not steps. Use validation λ grid {0,0.02,0.05,0.1,0.2,0.5} via cheap frozen-head trials or Pareto policy bias, capped by budget. Exact expectation computes all depths and decoder costs during training; count all of that compute and avoid claiming adaptive training savings. If memory limited, use gradient accumulation/checkpointing or sampled policy alternative labeled separately. In head-only mode detach losses and encoder features. Per-head logit gradient of expectation is p_j(c'_j-E_p[c']), c'_j=ℓ_j+λc_j, useful unit test. Head must not see decoded outputs or ground-truth difficulty at inference. Add no explicit recurrence labels in canonical training.

### 7.4 Gates II/III: avoid exponential path enumeration

Gate II exact expectation over K^m schedules is potentially expensive; Gate III has a Cartesian product of node decisions. Do not pretend single-path backprop is the gradient through integer decisions. Implement a common stochastic policy gradient routine:

1. Sample each legal k_i from its actual conditional categorical policy (temperature 1). Execute hard integer recurrence. Group batch elements by selected depth or masked updates; record logical and physical work separately.
2. Compute per-example cost J_sample=ℓ+λc. For each sampled decision log probability, use detached advantage `J_sample - b` with b a running per-task exponential moving average (decay 0.95) independent of the current sample's action. Alternatively use a learned state-value baseline in a labeled ablation; count learned parameters. Minimize `mean(loss + stopgrad(J_sample - b)*sum(log_prob_i) - gamma*sum(entropy_i))`. The sign is positive because we minimize cost; do not negate twice. Gradients through continuous chosen-path states are retained for task loss. Cost is non-differentiable and enters the score-function term. Detach advantage, not log-probability. Test on tiny enumerable schedules against exact expectation (MC gradient mean should converge within statistical tolerance). If policy inputs depend on earlier differentiable states, preserve gradients through those inputs; no accidental second gradient through reward.
3. Warm up with uniformly sampled independent schedules and full task loss (60% budget). Freeze backbone, fit controller (15%), then joint train (25%). Entropy coefficient 0.01 annealed toward 0; λ same normalized grid as I. Add auxiliary random-schedule batches in joint training (e.g. 20%) if collapse persists, account budget and use equal baseline training. Log effective sample sizes and entropy. Training cost includes all sampled and auxiliary paths.
4. For debugging or head-only calibration, enumerate small schedules (II: depths {1,2,4}; III: {1,2} each) and compute oracle frontier. Can train on best-of-enumerated schedule as a labeled supervised-routing variant, not silently replace policy gradient. Beam/dynamic programming approximations, Gumbel-softmax or straight-through estimators are optional after primary experiments. Soft mixtures of states are not equivalent to hard composition, and must be evaluated with hard routing.

This training methodology differs between gates by necessity. For a fair architecture-vs-optimizer comparison, also run I with the same sampled policy-gradient routine if budget permits, and report whether the training objective drives differences.

### 7.5 Inference policies and matched budgets

Primary inference: argmax of each head, exact hard recurrence; no label access. To trace budget frontiers, allow an additive bias `logit_k - beta * normalized_step_cost(k)` selected solely on dev; one global beta per model for primary, per-stage beta exploratory. Use grid β∈{-4,-2,-1,0,1,2,4,8}, record actual mean cost. H2 stage policies depend on intermediate state; H3 children independent conditional on initial state but all costs count. Static controls choose schedules from a prespecified legal grid (I all depths; II {1,2,4,8}² plus balanced neighbors; III leaf {1,2,3,5}, root {1,2,3,6}); evaluate on dev only for selection. Full grid may be downsampled deterministically if costly, record before viewing scores. Oracle picks minimum-cost correct depth/schedule with gold labels, or best loss plus cost retrospectively; it is **not a deployable result**. Evaluate I oracle across 1..8; II/III restricted oracle grid with explicit coverage. Compute oracle success upper bound and budget-constrained oracle (allocate schedules with mean cost cap; report method). Compare controller opportunity vs realization.

I-Online variant: at each iteration use H(z_t) to predict stop probability, forced stop at cap, PonderNet-style expected halting loss plus cost; same total parameter budget, compare upfront vs online for T4. No gate may claim genuinely input-dependent computation if all examples select a single schedule or if gains disappear with shuffled schedules. Report per-task and within-task depth variance, conditional on nominal difficulty, not just global variation. To assess extrapolation, force I depths beyond training cap (12,16 core applications), and analogous extended II/III schedules, exploratory only; compare overthinking, stability and computation. Do not train new out-of-range head categories in core.

## 8. Compute accounting and statistics

Implement a transparent analytic FLOP estimator calibrated against profiler measurements. For a standard dense Transformer block at sequence length L and width d with FFN expansion r, forward MACs approximately `(4+2r)*L*d*d + 2*L*L*d`; FLOPs≈2 MACs, plus normalization, softmax, embeddings, heads, projection and merge where meaningful. Record whether using actual unpadded or fixed padded L; actual kernels may process padding. Include encoder/decoder, all executed branches, head costs, repeated decoder evaluations at train time and recomputation from checkpointing. Backward approx 2× forward FLOPs for dense trainable matmuls (total training ≈3× forward), with frozen components treated separately; label this an estimate and use profiler samples to sanity check. Do not use 6PD blindly for variable recurrence. Track teacher/cache generation cost separately and full end-to-end cost. No fabricated FLOPs if profiler unsupported; report analytic assumptions and limitations.

Report both:
- **Logical executed FLOPs** for genuinely selected per-example depth, and **physical batched work** (padding/masking, inactive examples, decoder intermediates) actually performed. A masked dense batch that runs all depths has no actual compute savings even if logical depth is small. Implement hard grouped or compacted execution for deployment timing, compare outputs to masked reference. Time batch=1 and a fixed batch=32 or safe common size with warmup 20 runs, CUDA synchronization, ≥100 repetitions or enough samples for stable estimates, median/p95. Under contention label wall times unreliable; use logical FLOPs as primary and rerun timing when quiet. Report memory peak and throughput. Do not rely on `nice` for GPU priorities.
- Accuracy per million learned parameters = macro percentage points / (P/1e6) (also report solved examples per million if desired; denominator and dataset size fixed). Absolute accuracy always reported. Plot accuracy vs FLOPs and parameter-matched comparisons, not misleading mixed-size leaderboards.

Use paired bootstrap on examples stratified by task and difficulty (e.g. 2,000 replicates, fixed bootstrap seed) for paired macro accuracy differences; report 95% intervals. Report per-seed results and mean/std, and where feasible bootstrap over seeds and examples; three seeds is modest and cannot support strong population-wide claims. Avoid pooling seeds as independent test examples. A locked test suite is evaluated only after selecting configurations, budgets, and primary checkpoints using IID dev. Exploratory runs after test disclosure get a new held-out confirmation split or explicitly labeled exploratory results; do not reuse locked test as a tuning signal. Keep test and OOD per-task metrics including depth slices, not just aggregate. Do not infer true algorithmic complexity from nominal generated depth; shortcuts and cancellations exist.

## 9. Autoresearch execution protocol

The owner authorizes bounded autonomous engineering and scientific decisions within this document. Use whatever agent harness is available, but all actual work must be inspectable, resumable and constrained. Do not ask for routine choices; document your decisions. Ask only for required permissions, policy ambiguity that prevents safe execution, credentials (never expose them), or a major scope change. No endless speculative loops. Do not treat this document as permission to bypass host/agent guardrails.

### Phase 0 — preflight and preregistration (P0)

1. Confirm resources and policy; choose shared profile unless confirmed otherwise. Create repo skeleton and clean env, record baseline git commit.
2. Implement and test data generators, architecture forwards, parameter counts, discrete head gradients, fixed-vs-loop equivalence, padding, checkpoint/resume, score and cost calculations, and STOP behavior. Overfit a tiny fixed training set (e.g. 128 examples; target near-perfect or explain) for each family; run CPU/GPU smoke tests. Tests must catch accidental unshared weights, off-by-one recurrence and leaf/merge errors. Verify H sees only permitted latent state. Verify hard grouped vs reference forward parity and no hidden teacher calls at evaluation.
3. Freeze benchmark and preregistration: dataset hashes, architecture config table, budgets from measured throughput, exact metrics and gates, controls, resource profile, allowed tuning. Commit them. Record any necessary initial protocol adjustments (e.g. finite combinatorial split) before freeze.

### Phase 1 — baseline and all three gates (P0)

Train teacher and U; if teacher is slow, train U and the gate pilots first so no teacher blocks architecture testing. Build I-F and I-A, then II-F/II-A, III-F/III-A with budget-matched controls. For each, save training curves, dev IID/OOD aggregates (OOD not used for selection in core), depth histograms and oracle diagnostics. Perform shuffled controls. If teacher qualifies, U-KD and I-A-KD are the first KD experiments; otherwise report blockage and proceed CE-only. Do not wait for I to succeed before attempting II/III. Run per-stage resource/throughput checks. If models fail to learn, use a separate toy task to localize implementation failure rather than silently changing benchmark. If needed use a single uniformly applied repair (LR, normalization or training budget) recorded as a new protocol version and rerun affected controls. Keep the original results.

### Phase 2 — confirmation and distillation (P1)

Complete all required controls and three seeds for the most informative preregistered contrasts, including negative comparisons (avoid winner-only reporting). Complete KD factorial across all gates when teacher qualifies. Match inference/training budgets, compare CE versus KD, policy variants, hierarchy controls, and data-matched finalists. If necessary prioritize H1b/H2/H3 with one seed each before further replication, then replication in that order with available budget. Evaluate fixed protocol on locked test only once selected; if weekend work is incomplete keep locked test unopened until continuation, report dev results as preliminary. Do not optimize by looking at test.

### Phase 3 — bounded exploration (P2, optional)

Only after core gate results are secured, consider one or two clearly motivated follow-ups: I online halting on T4; sampled-gradient I for optimizer matching; dynamic routing (select R_i and k_i; hard global cap and halt); deeper fixed hierarchy; child projections; trace-supervised auxiliary training; optional external dataset or teacher. Each follow-up has a stated hypothesis, single-variable control and capped compute (≤2 h initial GPU-active each, extend only within global cap). Do not let P2 displace missing core baselines or seed replication. If no remaining budget, write recommendations instead.

### Optional open-weight teacher / external data policy

The synthetic task-trained teacher is the default because it gives aligned logits, avoids huge pretrained-data confounds and fits one L40S comfortably in principle. No external model is required. If time remains, optionally evaluate a publicly accessible small instruction model such as Qwen2.5-1.5B-Instruct (or a similarly licensed ≤3B model) using a frozen revision, explicit license verification and local inference only. Confirm availability and checksum; use `trust_remote_code=False`, no secrets, BF16 or supported quantization and capped context ≤512 tokens, batch starting at 1, no concurrent teacher/student GPU processes. Adapt synthetic prompts with deterministic serialization, answer parser and exact checker. Use at most 10,000 training examples for exploratory sequence-level KD and retain only verified answers, with coverage/selection bias logged. Its token distribution is not directly comparable to student's categorical logits; do not KL-match incompatible vocabularies. Since the exact synthetic labels are already available, teacher answers alone may add no information; a useful variant would train on verified intermediate traces and give the same traces to baselines. This is an extension, not primary evidence, and should be skipped if no clear information gain. Do not download multi-gigabyte weights on shared storage without checking quota and policy. No data contamination or benchmark scraping for answers. External datasets likewise need verified license, fixed revision, split audit, and separate evaluation protocol. No Lean corpus or large-scale teacher inference this run.

### Experiment loop (bounded)

For each queued item: state one hypothesis and comparison; record exact config, intended budget and success/failure criterion; execute within resource profile; validate logs and checkpoint; compare dev metrics and diagnostics against controls; commit small reproducible summaries and append ledger; update `STATUS.md` with next job and blockers. If run fails, record failure and attempt at most two targeted repairs (each justified, no broad blind sweep). Keep all attempt metadata. If no GPU available, do tests, analysis or report on CPU within policy; otherwise exit rather than polling forever. Use at most three tuning attempts per family in core unless a reproducible implementation bug invalidates prior runs. Maintain a time budget file; do not reset counters on restart. Do not chase interesting unrelated ideas (diffusion, Lie-group latent geometry, formal proof, scaling laws) in this repo until primary results are delivered.

## 10. Outputs and owner handoff

By end of authorized active work, provide:

1. `README.md`: commands to setup, reproduce smoke tests, freeze benchmark, run/resume experiments, and regenerate report. Exact environment and checkpoint paths. No credentials.
2. `reports/preregistration.md`: immutable protocol commitments and amendments, including why any assumption or metric changed.
3. `reports/experiment_ledger.tsv`: one row for every attempted run (including aborted, failed and negative). Include IDs, gate, seed, param count, data/training/inference compute, actual hardware time, dev score, test score only if finalized, status, commit, config and artifact path.
4. `reports/STATUS.md`: one-screen current status, total compute consumed and remaining, which gates attempted, whether locked test has been opened, active process/session if any, blockers, next reproducible command, reservation profile, last update. Update at least at each completed chunk/run. If interrupted, this is the handoff document.
5. `reports/FINAL_REPORT.md`: 1-page executive summary, methods, teacher results, matched-compute accuracy table (all seeds), CE/KD ablation, control comparisons, OOD results, uncertainty, architecture limitations, resource usage, failed attempts and recommendations. State explicitly which hypotheses are supported/negative/inconclusive/blocked, which evidence is only dev/pilot, and what a future experiment would falsify. Include a subsection **What we did not establish**: scaling from 2M to 1B, Lean transfer, universal expressivity, genuine speedups absent actual timings, and novelty claims. No invented results, no marketing. Save machine-readable summary JSON and CSV.
6. Figures: training curves vs examples and FLOPs, inference accuracy–FLOP Pareto curves, per-task exact match with paired differences, per-depth generalization curves, depth allocation histograms/heatmaps, oracle vs learned vs shuffled, teacher–student gap and costs. Clearly distinguish IID/OOD, dev/test, logical/physical compute, and actual/estimated FLOPs. Include raw underlying aggregates.

### Minimal useful weekend outcome

A running reproducible codebase, frozen benchmark, unit tests, parameter counts, a teacher/baseline pilot, a one-seed preliminary attempt for I/II/III and fixed controls, a ledger and a short honest report. A GPU availability blocker is acceptable if recorded. No requirement to finish every full training run over the weekend. Continue from checkpoints only during authorized time. A completed negative result is preferable to an impressive-looking but uncontrolled chart.

### Future bridge to automated mathematical reasoning (not this run)

If any gate yields a robust advantage, the next project can replace categorical synthetic outputs by Lean proof-state action prediction or proof generation, with exact verifier feedback and retrieval counted consistently. Preserve the fixed-budget comparison. Only after demonstrating useful small-model capabilities should the owner revisit the cross-scale hypothesis. Do not implement this next phase autonomously.

## 11. Reading and conceptual precedents

These references motivate the study; they do not prove that LVR succeeds at 2M parameters, that all three gates are new, or that a large teacher is compressible. Read abstracts and relevant methods if needed; don't spend the initial window reproducing entire papers. Verify any additional literature cited in reports against actual sources.

- Graves, *Adaptive Computation Time for Recurrent Neural Networks* (2016): https://arxiv.org/abs/1603.08983 — learned computation budgets.
- Dehghani et al., *Universal Transformers* (2018/ICLR 2019): https://arxiv.org/abs/1807.03819 — shared depth recurrence and adaptive computation.
- Banino et al., *PonderNet: Learning to Ponder* (2021): https://arxiv.org/abs/2107.05407 — differentiable expected halting objectives.
- Giannou et al., *Looped Transformers as Programmable Computers* (ICML 2023): https://proceedings.mlr.press/v202/giannou23a.html — hand-constructed computational expressivity, not a learnability guarantee.
- Fan et al., *Looped Transformers for Length Generalization* (ICLR 2025): https://arxiv.org/abs/2409.15647 — algorithmic tasks and recurrent generalization.
- Geiping et al., *Scaling up Test-Time Compute with Latent Reasoning: A Recurrent Depth Approach* (2025): https://arxiv.org/abs/2502.05171 — recurrent latent inference compute.
- Bae et al., *Mixture-of-Recursions* (2025): https://arxiv.org/abs/2507.10524 — adaptive token-level depth and sharing; differs from LVR's per-example upfront heads.
- Jolicoeur-Martineau, *Less is More: Recursive Reasoning with Tiny Networks* (2025): https://arxiv.org/abs/2510.04871 — small recurrent reasoning networks on puzzle tasks.
- Reed and de Freitas, *Neural Programmer-Interpreters* (2015/ICLR 2016): https://arxiv.org/abs/1511.06279 — modular neural programs and execution-trace supervision.
- NVIDIA L40S specifications: https://www.nvidia.com/en-us/data-center/l40s/ — nominal device specifications, not confirmation of the host or local access policies.

---

**Instruction to the agent:** Begin with Phase 0, then execute the P0 matrix within the available authorized resources. Make progress autonomously, not by repeatedly asking the owner. Stop when the scientific budget, host policy, owner sentinel or authorized time limit requires it. Preserve the evidence whether favorable or unfavorable. The purpose is to discover whether learned recurrence is useful, not to prove the owner right.
