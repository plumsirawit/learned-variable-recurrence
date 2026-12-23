# Learned Variable Recurrence (LVR)

![](https://github.com/plumsirawit/learned-variable-recurrence/blob/gh-pages/images/lvr-prover-cover.png)

**Can a small neural network prove more theorems by reusing the same layers?**

LVR is an independent research project led by [Sirawit Pongnakintr](https://sirawit.space). We build small neural theorem provers and measure how many proofs [Lean 4](https://lean-lang.org/) accepts for a given amount of computation.

**[Visit the project website](https://plumsirawit.github.io/learned-variable-recurrence/)** · [Explore results](https://plumsirawit.github.io/learned-variable-recurrence/#results) · [Try the proof walkthrough](https://plumsirawit.github.io/learned-variable-recurrence/#prover) · [Read the research log](https://plumsirawit.github.io/learned-variable-recurrence/#log)

## Why reuse layers?

Imagine giving a model eight steps to decide its next move. A dense Transformer can use eight different blocks. A recurrent Transformer can use one block to read the input, apply the same two blocks three times, then use a final block to produce its prediction. Both perform eight block applications, but the recurrent model has only four distinct blocks to learn.

The original LVR idea goes one step further. Could the model learn **how many times to repeat** those blocks for each problem? We study fixed repetition counts first so we can measure the effect of sharing weights before asking the model to choose when to stop.

## From a goal to a checked proof

Suppose we know that both `P` and `Q` hold and want to prove them in the opposite order.

```lean
example (P Q : Prop) (h : P ∧ Q) : Q ∧ P := by
  constructor
  · exact h.right
  · exact h.left
```

Here, `constructor` splits the goal into two smaller goals. The next two tactics pick the appropriate parts of `h`. You can [try other moves in the interactive walkthrough](https://plumsirawit.github.io/learned-variable-recurrence/#prover), which uses prepared proof states.

In our [proof search implementation](scripts/m4_search.py), a neural network proposes tactics and Lean checks each one. Search can follow a promising branch or backtrack. We count a solution only after Lean checks the complete proof. This gives us two places to spend extra computation — more passes through the network before proposing a move, or more moves explored by search.

## What we've learned

- **Sharing weights can save parameters.** We compared models on 710 development theorems from Mathlib, Lean’s mathematics library. A recurrent model with layer normalization (R-LN, 5.07M parameters) averaged **132.75** verified solves across four runs. The eight-block dense model (D8, 10.0M parameters) averaged **133.75**. The one-theorem gap was smaller than the variation between runs. This [development study](reports/science_v2/rln_search_report.md) leaves open whether recurrence improves proof success.
- **Learning from checked solutions can help.** In a [synthetic braid rewriting experiment](reports/v2D2b_conclusions.md), a model trained on 128 demonstrations found a shortest proof in **61.3%** of six-step cases. After additional training on its own verified solutions, it reached **97.7%**. The benefit varied with proof length. Translating that gain to Lean is a separate research question.

## Three parts of LVR

| Area | Research focus | Where to start |
| --- | --- | --- |
| **LVR Science** | Compare architectures, training objectives and search budgets under controlled conditions. | [Experiment reports](reports/science_v2/) · [Larger comparison plan](reports/science_v2/programme_c/protocol_prereg_draft.md) |
| **LVR-Prover** | Train a model from scratch on formal mathematics and connect it to Lean proof search. | [Lean interface](lvr/lean_repl.py) · [Search protocol](reports/prover/s3_reexpand_protocol.md) |
| **LVR-FormalMath** | Build a corpus of formal statements and proofs with records of origin, verification and permitted uses. | [Data project](https://github.com/plumsirawit/learned-variable-recurrence/blob/track-e-formal-data/reports/track_e/README.md) |

Our long-term goal is an open-weight Lean prover with roughly one billion parameters. The experiments here investigate which ideas are worth scaling. The model and dataset are still in development.

## Join us

We're inviting volunteer collaborators for January 2027. Choose a starting track, bring a question and work across tracks as your interests evolve. [Explore the three roles and apply](https://plumsirawit.github.io/learned-variable-recurrence/join/).

[Contributing](CONTRIBUTING.md) · [Research roadmap](RESEARCH_ROADMAP.md) · [Governance](GOVERNANCE.md) · [Authorship and credit](AUTHORSHIP.md)

## Reproducing the research

Sirawit sets the research questions and reviews the findings. Claude and Codex assist with implementation, experiments and analysis. We preserve the [original protocol](LVR_AUTORESEARCH.md) alongside [amendments](reports/preregistration.md) and an [evaluation history](reports/science_v2/exposure_register.md). The [research reports](reports/) and [working notes](reports/STATUS.md) include negative and inconclusive results.

The [website's reproducibility guide](https://plumsirawit.github.io/learned-variable-recurrence/#reproduce) links plotted data to the original reports. Full Lean experiments require the corresponding datasets, Lean environments and compute. The commands below cover the original synthetic benchmark.

<details>
<summary><strong>Synthetic benchmark setup, storage and run commands</strong></summary>

These historical instructions describe the original research machine. Check current permissions and resource limits before running jobs on shared hardware.

### Storage layout

The original setup uses `/tmp/lvr-spongn` for large files because the home directory has a small quota. A reboot can erase this directory, including local backups. The owner copies `/tmp/lvr-spongn/backups/*.tar.gz` to a laptop for recovery.

```
/tmp/lvr-spongn/venv/              Python venv (rebuild: see Setup)
/tmp/lvr-spongn/bench/lvr-synth-v1 benchmark arrays (regenerated deterministically, verified by hash)
/tmp/lvr-spongn/runs/<run_id>/     checkpoints/, metrics.jsonl, status.json, eval_dev.json
/tmp/lvr-spongn/profile.json       current resource profile written by the guard
/tmp/lvr-spongn/guard.log          profile transitions; orchestrator.log: chunk scheduling
/tmp/lvr-spongn/backups/           tar.gz archives of non-regenerable results
```

### Setup (from scratch, also after /tmp is wiped)

```bash
python3 -m venv /tmp/lvr-spongn/venv
/tmp/lvr-spongn/venv/bin/pip install -r requirements.lock
/tmp/lvr-spongn/venv/bin/python scripts/freeze_benchmark.py --verify   # regenerates + verifies arrays
/tmp/lvr-spongn/venv/bin/python -m pytest -q tests                     # unit tests (CPU ok)
```

To restore run artifacts after a wipe, extract the latest backup into `/tmp/lvr-spongn/`
(`tar -xzf <archive> -C /tmp/lvr-spongn`).

### Running and resuming experiments

Background jobs use the `lvr-jobs` tmux session. The owner uses `lvr` for interactive work.

```bash
tmux new-window -t lvr-jobs -n guard  'nice -n 19 python3 scripts/guard.py'                  # resource guard
tmux new-window -t lvr-jobs -n matrix 'python3 scripts/run_matrix.py --queue configs/queue_p0.txt'
```

* `touch STOP` in the repository root tells jobs to checkpoint and exit. The marker stays in place.
* `touch PAUSE` tells jobs to checkpoint and release the GPU until the file is removed.
* To resume, rerun the same `run_matrix.py` command. It skips finished runs.
* Run smoke and overfit tests with `python scripts/overfit.py --device cuda --updates 400`.
* Evaluate one development run with `python scripts/evaluate.py --run I-A-s17`.
* Regenerate the report from saved measurements with `python scripts/report.py`.

### Resource profiles

The original [resource guard](lvr/resources.py) and [preregistration](reports/preregistration.md) describe the shared weekend limits of 12 GiB VRAM and eight threads. The original 75% profile required 30 quiet minutes on weekends or an approved reservation (14–31 December 2026, until 18:00). These settings are specific to that experiment.

</details>

## License

The repository code is available under the [MIT License](LICENSE). Upstream datasets and third-party materials retain their own terms.
