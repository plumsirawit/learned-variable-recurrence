# Learned Variable Recurrence (LVR)

![](https://github.com/plumsirawit/learned-variable-recurrence/blob/gh-pages/images/lvr-prover-cover.png)

**Can a small neural network prove more theorems by reusing the same layers?**

LVR is an independent research project led by [Sirawit Pongnakintr](https://sirawit.space). We train small Lean 4 theorem provers from scratch and measure how many proofs [Lean](https://lean-lang.org/) accepts for a given amount of computation. Our long-term goal is a competitive, open-weight Lean prover. The architecture and training recipe are still open research questions.

**[Project website](https://plumsirawit.github.io/learned-variable-recurrence/)** · [Results](https://plumsirawit.github.io/learned-variable-recurrence/#results) · [Run the prover in your browser](https://plumsirawit.github.io/learned-variable-recurrence/#prover) · [Research log](https://plumsirawit.github.io/learned-variable-recurrence/#log) · [Models and data on Hugging Face](https://huggingface.co/plumsirawit)

## The idea

A dense Transformer with eight blocks applies eight different blocks to its input. Our recurrent model, **R-LN**, applies one block, then the same two blocks three times with a shared LayerNorm between passes, then one final block. Both run eight block applications, but R-LN learns only four distinct blocks, so it has half the parameters at the same compute.

The original LVR question goes further: could a model learn *how many times* to repeat those blocks for each problem? We first measure fixed repetition counts, so that the effect of weight sharing is known before the model chooses when to stop.

A prover here is a policy that reads a Lean proof state and proposes tactics. [Best-first search](scripts/m4_search.py) expands the most promising states, and Lean checks every tactic. A proof counts only when Lean compiles the whole theorem afresh.

## Where we are (31 December 2026)

| Finding | Evidence |
|---|---|
| **The smallest recurrent model led on miniF2F at every search budget.** We pretrained six architectures (21M–84M parameters, two seeds each) on the same Mathlib proofs. R-LN-21M had the highest verified rate at 8 expansions (18.4% Valid, 18.8% Test) and at 32 expansions (27.9% / 27.4%). It beat the 42M dense model of equal compute on Test at each search seed (+4.5 and +5.3 points; exact McNemar p = 0.014 and 0.0016). | [miniF2F report](reports/science_v2/programme_c/minif2f_pretrained_report.md) · [32-expansion follow-up](reports/science_v2/programme_c/followup_A_test_summary.md) |
| **Not an advantage over a shallow dense model of the same size.** R-LN-42M against D4-42M was mixed (+4.1, +0.4 and +1.0 points across three blocks). The pattern fits "cheap, diverse proposals under search" better than "deeper thinking per step". | same |
| **Search budget pays.** Each doubling of expansions from 8 to 32 added about four points, with no saturation. | same |
| **Deeper loops did not help at this scale.** Training with about 12 passes instead of 3 left development solves unchanged (216 vs 215). Running a 3-pass model at 6 passes cost about 2 points (p = 0.006). At fixed training FLOPs, the loss is lowest at 2–3 passes. | [Pilot 2](reports/science_v2/programme_c/learning_pilot2_report.md) · [depth ablation](reports/science_v2/programme_d/train_depth_ablation_analysis.md) |
| **Short posttraining on verified proofs lifts every model.** 512 updates mixing the models' own Lean-verified proofs with single-step human data took miniF2F Valid from 18.2% to 22.1% and Test from 18.4% to 21.7%, across all six models. | [Posttraining report](https://github.com/plumsirawit/learned-variable-recurrence/blob/fe0c336a93361ddd97dc699b8d3663c0f978da00081bdaebd2c514ef8fb31e54/reports/robert/DEC31_POSTTRAIN.md) |
| **Training on single tactic steps helps.** Splitting human proofs into the steps Lean actually runs gave +1.9 points on development theorems (p = 0.014). | [Pilot 1](reports/science_v2/programme_c/learning_pilot1_report.md) |
| **Negative results are kept.** Expert iteration against a matched control (+5 of 976, p = 0.30), a learned value head for search (−1.4 points, p = 0.035) and searching with stated lemmas (−0.6 points) did not help. | [C1](reports/science_v2/programme_c/followup_C1_report.md) · [F4](reports/science_v2/followons/F4_analysis.md) · [Programme S](reports/science_v2/programme_s/stage1_report.md) |

The miniF2F results are descriptive. They come from one pair of training seeds per architecture, the same 244 problems per panel, and training data that was not screened against miniF2F. The [progress report for 28–31 Dec](reports/PROGRESS_REPORT_2026-12-28_to_31.md) has the full account, caveats included.

## Releases

| Release | What it is |
|---|---|
| [LVR-Prover-v0](https://huggingface.co/plumsirawit/LVR-Prover-v0) | 12 pretrained provers (R-LN-21M, R-LN-42M, D8-42M, D8-84M, D4-42M, G4-42M; 2 seeds each), Apache-2.0 |
| [LVR-Prover-v0-EI](https://huggingface.co/plumsirawit/LVR-Prover-v0-EI) | 6 of them after verified-proof posttraining, fine-tuned from v0 |
| [LVR-FormalMath-v0.6](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.6) | 2.15 billion unique characters of Lean 4.37 tactic supervision across ten configurations, licences recorded per configuration and row |
| Earlier data releases | [v0.3.2](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.3.2) · [v0.4](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.4) · [v0.5](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.5) · [v0.5-clean](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.5-clean) |

The [website demo](https://plumsirawit.github.io/learned-variable-recurrence/#prover) runs LVR-Prover-v0-EI R-LN-42M in the browser, with every tactic checked by sandboxed Lean on our server ([setup](scripts/website_lean/README.md)).

## Next: January 2027

The working plan, not yet final:
- **Pretraining, 6–14 Jan:** a ~165M R-LN model at 3 passes, against same-size and equal-compute dense models, on LVR-FormalMath v0.6 or its successor.
- **Posttraining:** verified-proof posttraining by about 24 Jan.
- **Evaluation:** scored at 32 or more expansions.

Decisions are recorded in [director notes](reports/handoff/notes_from_director/). The January recipe is [here](reports/handoff/notes_from_director/2026-12-30_january_recipe_decisions.md) and [here](reports/handoff/notes_from_director/2026-12-31_january_sizing_and_posttrain_fallback.md).

## How the work is organised

Sirawit sets the research questions, approves every release and reviews results. AI agents (Claude, Codex, Gemini and Mistral Vibe) implement, run and analyse experiments under written briefs. Each agent works on its own branch and host and records its progress in a STATUS log. The project records protocols before results, keeps an [evaluation exposure register](reports/science_v2/exposure_register.md) and reports negative findings alongside positive ones. Human collaborators join under [GOVERNANCE.md](GOVERNANCE.md); see also [Contributing](CONTRIBUTING.md), the [research roadmap](RESEARCH_ROADMAP.md) and [authorship and credit](AUTHORSHIP.md).

There are three tracks:
- **LVR Science:** controlled comparisons of architectures, objectives and search budgets.
- **LVR-Prover (engineering):** training, the Lean interface and evaluation at scale.
- **LVR-FormalMath:** the dataset, developed in the companion repository [proto-lean-corpus](https://github.com/plumsirawit/proto-lean-corpus).

## Join us

We're inviting volunteer collaborators for January 2027. Choose a starting track, bring a question and work across tracks as your interests evolve. [Explore the three roles and apply](https://plumsirawit.github.io/learned-variable-recurrence/join/).

## Repository map

| Path | Contents |
|---|---|
| `lvr/` | Core library: models, data, the Lean REPL interface (`lean_repl.py`), evaluation and the resource guard |
| `scripts/` | Training, search (`m4_search.py`), analysis scripts (pinned before results) and the website's Lean services (`website_lean/`) |
| `configs/`, `benchmarks/`, `tests/` | Run configurations, benchmark manifests and unit tests |
| `track_c/`, `track_d/`, `track_e/`, `ribeiro_pilots/`, `ribeiro_r1/` | Code from finished tracks: the CPU pilot, the 5M–42M Mathlib prover engineering, the first formal-data pipeline and the ribeiro posttraining pilots |
| `reports/science_v2/` | Science preregistrations, reports and results. `programme_c/` holds the miniF2F architecture comparison and its follow-ups; `followons/` holds the F-series and the January follow-up list |
| `reports/handoff/` | Director, science and auditor notes. These are the decision record |
| `reports/track_*`, `reports/prover/`, `reports/ribeiro/` | Engineering reports from each track |
| `reports/v2*`, `reports/preregistration*.md` | The original synthetic braid-rewriting study, from 11–15 Dec |
| `reports/history/` | Material from retired branches |
| [`reports/ARTIFACT_LOCATIONS.md`](reports/ARTIFACT_LOCATIONS.md) | Where the large artifacts live, with checksums |
| [`LVR_AUTORESEARCH.md`](LVR_AUTORESEARCH.md) | The original research protocol |

**Branches.** `main` holds the shared record. `gh-pages` is the website. Agents work on their own branches (for example `prover-euler` and `robert-ei`), which are merged into `main` when their work closes. Retired branch tips are kept as `archive/<branch>` tags.

## Reproducing the research

The [website's reproducibility guide](https://plumsirawit.github.io/learned-variable-recurrence/#reproduce) links every plotted number to its report and revision. Lean experiments need the corresponding datasets, a Lean 4.37.0-rc2 / Mathlib `0c200c9b` environment and GPU compute. The model code for the released provers ships with them on Hugging Face. The commands below cover the original synthetic benchmark.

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

The repository code is available under the [MIT License](LICENSE). Released models and datasets carry their own licences, stated on Hugging Face. Upstream datasets and third-party materials keep their own terms.
