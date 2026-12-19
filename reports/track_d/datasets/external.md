# E16 · External corpus survey, 19 December

The owner authorized bounded local acquisition. Keep all artifacts private. [proto-lean-corpus](https://github.com/plumsirawit/proto-lean-corpus/tree/427d89d2de790fbad7bdb7290aea5d2d3b920498) was pinned at 427d89d, original code under Apache-2.0. A separate frozen environment provides the exact source's Arrow schema, foreign-key checks, stable content IDs, reference-aware deduplication and single-fence parser. The survey uses its own deliberately narrow text adapter. The resulting unverified records are for audit only.

## Existing assets

The connected Drive account listed four archives totaling 105,725,583,360 bytes. Sizes in decimal GB were 82.752 Goedel-Pset, 15.587 Workbook, 7.311 NuminaMath-LEAN and .075 PutnamBench. The two small recovery receipts explicitly indicate incomplete, resume-only artifacts. Goedel SFT reported 1,265,184 extraction-cache files and zero verification-cache files. Nemotron reported 1,376,663 extraction-cache and 1,642 verification-cache files. Cache counts do not measure valid proofs. The inventory is a backup listing. No archive was transferred, unpacked or shared. The configured host rclone remote could not resolve the supplied folder. A direct transfer would need a host remote with read access to that folder and a successful child listing. The upstream route is independent.

## Pinned samples

[Machine-readable register](external-v1.json). Three Parquet files and six documentation files, 184,298,015 bytes, took 6.76 s including verification. Compared sizes and Git blob IDs for documentation and SHA-256 LFS identities for data. A first 58-byte download limit could not accommodate redirect handling. The corrected downloader uses a small transfer allowance for metadata while enforcing exact final identities. This sample does not measure sustained bulk bandwidth.

| Dataset and source | Terms or metadata | Decision |
|---|---|---|
| [Goedel Pset](https://huggingface.co/datasets/Goedel-LM/Goedel-Pset-v1/blob/79fc4fbe87b4c694a941bc63ad92dc38d39d41db/LICENSE) | MIT by the pinned LICENSE. The metadata lacks a license tag. | Statement supply, no proof credit. Metadata and documents only. |
| [Workbook](https://huggingface.co/datasets/internlm/Lean-Workbook/tree/2e066e310b2c6d2c27616927ae131f82901c8f1c) | Apache-2.0, Lean and Mathlib 4.8.0-rc1 | 4.60 MB tactic Parquet. Both proved and disproved flags occur. A step need not solve its statement. |
| [Numina](https://huggingface.co/datasets/project-numina/NuminaMath-LEAN/tree/51fa67f1f647ae1ecd81eef9f19306aa8a7b3a94) | Apache-2.0, Mathlib 4.15.0 | 78.43 MB train shard, distinct ground truth and generated fields. |
| [Goedel SFT v2](https://huggingface.co/datasets/Goedel-LM/SFT_dataset_v2/tree/da71b450f771880ea314a8860532ee26bf494753) | Apache-2.0, full closure of dependencies unresolved | Smallest shard, 48 of indices 0–53, 101.25 MB. No arbitrary assistant text execution. |
| [Nemotron](https://huggingface.co/datasets/nvidia/Nemotron-Math-Proofs-v1/tree/3b328da00f8d4884d350fb13ef55750426e990d1) | Card CC-BY-SA-4.0, row-specific license metadata | Single 29.53 GB JSONL. Defer pending row audit, source attribution and share-alike review. |
| [Tau Ceti](https://github.com/TauCetiProject/TauCeti/tree/414f5dd11b2b211ceb58bee2c7ee1d37957de700) | Apache-2.0, AI-authored, Lean 4.37.0, Mathlib b19a33db3379 | Environment metadata obtained. Recursive tree exceeded the 10 MB pilot limit. Avoid treating the local release candidate as equivalent. |
| PutnamBench | Evaluation only | Explicitly excluded. No archive access. |

These are observed upstream declarations. Preserve license files, notices, provenance, environment and any row-specific restrictions before changing use. No redistribution decision. Preserve all locked benchmarks and Track C reserves. Competition data remain outside training because inaccessible held-out statements cannot be exhaustively compared. Only supplied development statements and 244 miniF2F Valid cases entered screening. A metadata regex catches common benchmark references. A 0.9 token-set Jaccard screen is sensitive to notation, binder changes and implicit context. A flag is a possible collision.

## Survey results

| Source | Raw rows | Candidate headers | Unique problem IDs | Aligned attempts | Unique proof IDs | Label / near exclusions |
|---|---:|---:|---:|---:|---:|---:|
| Workbook | 25,214 | 25,212 | 13,516 | 25,212 | 24,786 | 0 / 2 |
| Numina | 104,155 | 97,075 | 97,042 | 48,244 | 48,173 | 370 / 4 |
| Goedel SFT | 32,315 | 24,781 | 24,373 | 3 | 3 | 59 / 0 |

The adapter uses exact single declarations and proof headers modulo whitespace. Unresolved upstream environments keep separate IDs. The three tables round-tripped through Parquet. All attempts remain unverified. Numina includes 12,516 aligned occurrences with admission or prohibited tokens. Goedel's single-block restriction excluded 24,778 ambiguous responses on accepted headers. These counts measure the adapter. They do not establish invalid upstream data. A first parser had overlapping numeric alternatives that could stall. It was interrupted with no accepted results. The bounded replacement completed all three sources in 87.08 seconds.

The proto namespace smoke on a synthetic theorem failed with a user-ID map permission error at the host. No arbitrary external script is run. Full replay needs a compatible isolated environment with the recorded toolchains. The independent local scalar check only accepts a reconstructed, fixed import and a restrictive algebraic token grammar with one predefined tactic. Its results measure a local 4.37.0-rc2 port, separately from source verification.

### Restricted scalar port

The full deterministic subset with exact proof identity, scalar grammar and one dictionary tactic yielded 280 unique Workbook attempts and 43 Numina attempts. Clean Lean verified 139 and 43 respectively twice, using 1,462.49 CPU seconds over 379.37 seconds with four workers. Ring accounted for 106 Workbook successes. The combined 182 successes cost 8.04 CPU seconds each including failures and rechecks. These are selected, short, simple examples under a new import. Do not infer general validity, training suitability or throughput on full proofs. Keep the parent tables unchanged and these independent receipts separate. No competition examples used in E17.

### Goedel SFT extraction sensitivity

Rerun the same shard with `track_d.external fences`. Among 24,781 admitted headers, 24,778 had multiple Lean fences. Of 51,929 blocks, 3,492 failed alignment and 24,359 aligned but contained excluded terms. Require exactly one distinct remaining proof per response. Reject 759 responses with no match and 36 with competing proofs. This recovered 23,989 aligned responses and 23,810 deduplicated proof identities in 52.8 seconds. Preserve the source row and fence index in the alternative tables. These replace the single-block interpretation when estimating potential volume. Do not add the counts together. No result here establishes proof execution, absence of extra commands or compatibility with a pinned environment. All remain unverified.

Host diagnostic on 19 December at 18:38 UTC. A child listing with the supplied Drive root ID returned zero entries through the host remote. This is separate from the connected listing. The cause is unknown. The host command `unshare --user --map-root-user --net --mount --pid --fork /usr/bin/true` failed while writing the UID map with operation not permitted. Unprivileged user namespaces are restricted by the host AppArmor setting. No causal attribution without an administrator audit. Both proto checker modes require isolation. The owner has the minimal reproduction and access requirements. Do not relax isolation to run downloaded proof code.
