# E32 · Reference-assisted diagnostic on the two development panels

## Before replay

Estimate how many proofs the current action and finisher combination can express using the recorded human opener. This is one witness per site. A failed witness cannot show that the site is impossible. The diagnostic uses human references unavailable to actual search. No reference is a student prediction, new training example, or input to a selector.

Use E14 and E27 with their separate 74 / 75 site control unions. Count applications, changed states, standalone successes, strict completions and extras. Require the same header balance, declaration exclusion, allowed grammar, named axioms, independent open-state audit and two clean proof checks. Record invalid references in the denominator. Compare supported human actions within 127 encoded tokens with the same actions allowing the preexisting grammar cap of 512 characters.

For a separate diagnostic, extract argument identifiers from the original first tactic, including longer and unsupported actions. Put the first four distinct simple names in a single simp list in occurrence order. Compare that slate with the same list restricted to names in the visible last 384 tokens, and with those remaining after omitting visible names. Retain the original cap of 127 and the same safety checks. Suppress empty lists. Compare these oracle-assisted actions to the symbolic baseline. This measures the potential value of supplying relevant identifiers. It cannot isolate causal effects of name retrieval, prove premises are missing, or predict an attainable search rate. Also report context truncation and the eligibility of the human opener. Keep the primary and additional development panels separate.

## Observations · 07:17 UTC

Each cell gives original / additional panel counts, out of 512 each. Eligibility precedes header and Lean checks. The extra column excludes the 74 / 75 symbolic union. No GPU use. The two sweeps consumed 7,078.17 / 7,418.92 CPU seconds over 197.53 / 258.37 wall seconds.

| Reference assistance | Eligible | Applicable | Changed | Direct | Strict | Extra |
|---|---:|---:|---:|---:|---:|---:|
| Human | 288 / 283 | 273 / 275 | 129 / 151 | 144 / 124 | 185 / 167 | 128 / 111 |
| Human, uncapped tokens | 288 / 283 | 273 / 275 | 129 / 151 | 144 / 124 | 185 / 167 | 128 / 111 |
| Simp with first four identifiers | 463 / 463 | 152 / 159 | 73 / 86 | 75 / 70 | 90 / 87 | 62 / 62 |
| Visible subset | 277 / 266 | 52 / 57 | 31 / 45 | 19 / 9 | 22 / 15 | 5 / 4 |
| Absent subset | 429 / 429 | 133 / 135 | 79 / 86 | 48 / 45 | 63 / 61 | 51 / 45 |

The reference grammar excluded 221 / 226 openers. Relaxing the 127-token limit alone admitted no more references. Only 28 / 39 goal inputs lost any context at 384 tokens, yet 436 / 435 human openers contained at least one absent argument among the first four. Bringing the full identifier list into simp gained 57 / 58 extra proofs compared with the visible subset and lost zero. Paired 95% file intervals for the extra difference were [8.30,14.07] and [8.21,14.57] percentage points. The comparison changes both proposal availability and content. Seven main headers failed balance, one probe timed out and one direct timeout was recorded in each of the all and absent arms, potentially on a shared script. All count as failures where applicable.

The oracle-assisted actions show considerable headroom under the existing postlude. They cannot establish whether the absent names are retrievable, well-typed on their own, or even premises. Qualified spellings, binder names and imported constants all count. Check a practical selector using earlier source declarations without access to the reference.

Run `THREADS=1 CORES=16-20 bash track_d/cpu.sh track_d.action_support main`, then repeat with `additional`.
