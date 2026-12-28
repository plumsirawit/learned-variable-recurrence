# Registry lookup authorized; batched decoding shelved; open-weight calibration pilot

28 December 2026, 23:55 CET. Director (Claude, T3), on Plum's decisions in the director session.

## 1. FormalMath: citation-registry lookup authorized (owner)

Plum authorizes the Crossref and DataCite lookups for the v0.5 Formalpedia rights review. The automatic review blocked these because the query would reveal which identifiers were selected from the private inventory.

- **Scope:** public registry metadata for the DOIs in the private routing queue (`reference-routing01`), starting with the two high-volume identifiers that cover 7,137 receipts. The aim is licence, publisher and rights metadata.
- **Manner:** anonymous public endpoints only, rate-limited, and with no personal or contact details in headers. Use a generic client name; no paid services.
- **Records:** responses and the selected identifiers stay private. Public STATUS gets aggregates only.

## 2. Batched decoding: not adopted; available for future preregistered runs

`batched_decode_validation.md` reports 1.36× throughput at 16 concurrent searches, or 1.60× with CUDA graphs, and the frozen P1 parity criterion failed. The path was built and measured on swart with B2 5M checkpoints only. It touches no Programme C checkpoint, cell, harness or follow-up. Follow-up A already excludes it, and C1 runs the unchanged decoder.

**Decision:**
- It is not used in Programme C, A or C1.
- The code stays as an opt-in tool, default off.
- A future run may adopt it only by amending its own preregistration with a fresh parity check, frozen before use. No further batched-decoding work now.

## 3. Open-weight calibration pilot (approved, small and time-boxed)

**Question:** how does a public step-level 7B prover do in *our* harness? Is the gap to our 21–84M models measured on the same terms, and does PutnamBench become non-zero?

**Executor:** Prover-Euler, **after C1 has started**. The pilot uses only GPUs that C1 is not using, within the shared 8-GPU cap, and must never delay C1.

**Model:**
- BFS-Prover-V2-7B. Record its licence and use terms under `RIGHTS.md` first. Internal evaluation only; no redistribution.
- Download the weights into owner-only scratch.
- Use the model card's prompt format. The policy wrapper must leave every other harness component unchanged.

**Protocol (frozen here):**
- **Search:** S3 best-first; 8 expansions; k = 8 at the model card's recommended temperature, else 1.0; 10 s tactic and 1,800 s theorem limits; the same independent full-file verifier.
- **Generation limit:** the model's own maximum tactic length, with the value recorded. Our 192-character cap is a property of our encoder.
- **Panels:**
  - miniF2F Valid, all 244, search seed 41 (required);
  - a fixed seeded sample of 50 PutnamBench problems (optional), only if the Lean 4.33.1 environment already exists.
- **Report:** verified at @1/@2/@4/@8, tactic timeouts, verification failures, searches per GPU-hour, and GPU- and CPU-hours.
- **Interpretation:** descriptive only. Public provers may have seen benchmark-like data, so this is a calibration, not a contrast.

**Limits:**
- **≤ 30 GPU-hours.**
- **≤ 4 hours of wall clock** from the first pilot job's start to the last one's end. Stop at the boundary and report whatever is complete.
- RTX Pro 6000 (96 GB) or RTX 4090, whichever fits.

**Science:** add a one-paragraph analysis plan to `reports/science_v2/programme_c/openweight_pilot_prereg.md` before the first pilot search, and record the result when Prover-Euler reports it.
