"""Programme I: Can a small prover carry a strategy through a proof?

Stage 0 feasibility modules (CPU-tested, Lean 4.37.0-rc2 / Mathlib 0c200c9b + driver v2):
  - persistence: Discrete local vs persistent strategy mixtures (I3) & deterministic root control
  - memory: 128-d GRU cross-step memory m_t updated on verified transitions
  - explicit_history: Cheap explicit-history control (root + current state + accepted history)
  - branch_search: Immutable per-node branching memory & tree isolation primitives
  - driver_v2: Lean 4.37 + driver v2 (sha256 prefix e7ca8fc10b8d3295) wrapper & cold verifier
  - census_replay: v0.6.1 structural classifier, exclusion filter & cold-replay census harness
  - pillar2_reversals: Counterfactual continuation-reversal feasibility harness
  - pillar3_lemma_oracle: Lemma oracle funnel & driver-v2 reference replay harness
"""
