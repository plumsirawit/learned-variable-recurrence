# LVR-Prover research homepage

This branch contains the public website only. The [research repository](https://github.com/plumsirawit/learned-variable-recurrence/tree/main) and [engineering experiments](https://github.com/plumsirawit/learned-variable-recurrence/tree/track-d-engineering) have separate working branches. Do not merge the static site into those branches.

Serve this directory with `python3 -m http.server 8000` and open http://localhost:8000. There is no build step. GitHub Pages serves the root of `gh-pages`.

## Updating the snapshot

* Choose a reviewed report revision. Check the dataset split, units, attempts, controls and uncertainty. Link to that revision in the page and record the snapshot date.
* Edit `results.json` for the interactive figures. Each study has an array of variants. Within each variant, rows correspond to the series labels and columns to the two methods in `names`. Set a common axis maximum across all variants in a study.
* Check all switches, theme, small-screen navigation, the prover demo and external links. Keep the static summary in index.html useful when JavaScript or the data file is unavailable.
* Update only the website branch. The site never imports run logs or unreviewed experiment outputs automatically.

Monospace text uses Fira Code 6.2 (SIL OFL 1.1, `fonts/FiraCode-OFL.txt`), self-hosted like Fira Sans and DM.

The trefoil is a procedural illustration drawn in Canvas. Rotation starts automatically unless the visitor prefers reduced motion. It pauses offscreen and can be controlled by mouse, touch or keyboard. Code is MIT licensed. The DM Sans and [Fira Sans](https://github.com/google/fonts/tree/main/ofl/firasans) subsets use the SIL Open Font License. See fonts/OFL.txt and fonts/FiraSans-OFL.txt.

## Prover demo

Section 3 runs R-LN-21M (Programme C, training seed 1, pass-4 checkpoint) in the visitor's browser. Nothing loads until the visitor asks.

* `model/lvr-model.js` is a plain JavaScript forward pass. In Node its logits agree with the PyTorch model to within 1e-5, and greedy decoding matches exactly.
* `model/worker.js` downloads the weights, checks their SHA-256 against `model/rln21m-s1.json` and samples tactics off the main thread. `model/demo.js` drives the page. `model/lean-input.js` gives the custom-goal box Lean's backslash input (`\N` → ℕ, `\le` → ≤), using the abbreviation table `model/abbreviations.json` from [vscode-lean4](https://github.com/leanprover/vscode-lean4) (Apache-2.0, commit ae9dcd79).
* `model/rln21m-s1.f16.bin` holds the weights in float16 (43 MB), with the architecture, vocabulary and tensor layout in `model/rln21m-s1.json`. The weights are released under the Apache License 2.0 (`model/LICENSE`), Copyright 2026 Sirawit Pongnakintr. This is an early export ahead of the official model release. The model was trained on LVR-FormalMath v0.3.2, which is derived from Mathlib (Apache-2.0).
* `model/demo.js` runs best-first search live, as in `scripts/m4_search.py` (S3): priority is the cumulative log-probability, each expansion samples k = 8 tactics at temperature 1 and deduplicates them, the budget is 8 expansions, and an expanded state is pushed back with cost + 2. Candidates containing `sorry`, `admit` or `native_decide` are never sent to Lean, and states already seen are not added again. A proof counts only when Lean accepts the whole theorem with no goals left. With “Pause after each expansion” (remembered in the browser's local storage), the loop waits for the visitor after each Lean answer and names the state it will expand next. The search itself is unchanged. Sampling is seeded per run (shown on the page), but browser arithmetic and random numbers differ from the GPU runs, so a run here does not reproduce an evaluation run.
* `model/examples.json` lists the handwritten theorems with their root states as Lean prints them.
* Lean checks every tactic on our servers (`https://sirawit.vsos.ethz.ch/lean/check`), one request per expansion. The request holds only the statement, the tactics that led to the state and up to eight candidates. A small queue on the web server hands each job to a worker on a compute host, which checks it in a network-less, read-only sandbox with Lean v4.37.0-rc2 and Mathlib 0c200c9, the versions the model was trained on. Each candidate is checked as a whole theorem file. Commands such as `#eval` are refused. Each client gets at most 1,000 tactic runs per minute. Jobs are not stored.
* "Open in the Lean playground" opens the current state in [lean4web](https://github.com/leanprover-community/lean4web) (Apache-2.0, commit 65748d82) at `https://sirawit.vsos.ethz.ch/playground/`, with the same Lean and Mathlib, styled to match this site (palette, fonts and header; patch in the main repository under `scripts/website_lean/`). Each session is sandboxed the same way and capped at 8 GB, 2 cores and one hour. A visitor can hold at most three sessions at once.
* The theorems are handwritten, not benchmark problems. Each run samples afresh, so the outcomes illustrate behaviour and do not measure accuracy.

## Join Us

Until 1 January 2027, `join/index.html` redirects to the homepage. The working form is preserved in commit `76aee770`.

The recruitment page posts applications to Web3Forms with JavaScript. Each track link selects the track and moves to the form. The original email links remain available when JavaScript is disabled.

The form access key is a public submission identifier. Keep account credentials, inbox contents and applicant data out of the repository. The verified destination and retention period are managed in the Web3Forms dashboard. Review those settings before changing the form owner.

For local checks, mock the submission endpoint before submitting. Test track selection, required fields, email and link validation, the spam trap, duplicate clicks, successful submission and failures. A failed or unconfirmed request should preserve all answers. Avoid logging application data or sending test applications to the real inbox.
