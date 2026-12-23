# Contributing to LVR

Can a small neural network prove more theorems by reusing the same layers? We welcome help testing that question, including results that challenge our assumptions.

LVR is an independent, voluntary, unpaid research project. We plan to welcome our first collaborators in January 2027. You can switch tracks as you learn what interests you.

## Choose a first question

| Track | A small contribution you can make with public material |
| --- | --- |
| LVR-FormalMath | Take a public Lean proof you wrote. Show how another person could reproduce it from its source revision, dependencies and Lean version. |
| LVR-Prover | Trace a failed tactic in the [proof walkthrough](https://plumsirawit.github.io/learned-variable-recurrence/#prover). Turn it into a minimal test for the [Lean interface](lvr/lean_repl.py). |
| LVR Science | Read the [recurrent model comparison](reports/science_v2/rln_search_report.md). Propose a control that could separate weight sharing from extra computation. |

## Get involved

For ongoing collaboration, [join us](https://plumsirawit.github.io/learned-variable-recurrence/join/) or email [Sirawit](mailto:work@sirawit.space). Introduce yourself, choose a starting track and describe one question you would like to investigate. A link to prior work is optional. Send applications privately.

For a small public fix, open a focused pull request from a topic branch. Explain the problem, the change and how you checked it. For larger experiments, discuss the hypothesis, baseline, data split and compute budget before running anything. Check the [roadmap](RESEARCH_ROADMAP.md) for related work.

## Make the result reviewable

- Include the code revision, environment, seeds, commands, metric and relevant resource costs. Explain what failed or remains uncertain.
- Document where data came from and what uses are permitted. Keep held-out examples out of training and tuning.
- Keep private data, credentials, large artifacts and individual application details out of Git. Use synthetic examples for public bug reports.
- If you use AI tools, review their output and explain how you verified it. Only use resources and data you have permission to access.

See [governance](GOVERNANCE.md) and [authorship](AUTHORSHIP.md) for how the founding team plans to make decisions and give credit.
