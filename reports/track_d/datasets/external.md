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

### Measured sequence volume

Using the v1 character alphabet and one termination token per row, count exact proof identities after the admission-token exclusion. Include the recorded header and import preamble once per proof, or count just the proof body stripped of outer whitespace and leading by. These are text-only upper bounds. They include repeated material, possible multiple tactics per row, unsuccessful attempts and environment mismatches.

| Source | Remaining attempts | Header + proof tokens | Body p50 / p95 | Bodies ≤128 | Full rows >512 / >2048 |
|---|---:|---:|---:|---:|---:|
| Workbook | 24,786 | 4,730,029 | 37 / 94 | 24,206 | 89 / 0 |
| Numina | 35,688 | 61,122,315 | 876 / 4,173 | 5,461 | 29,953 / 9,657 |
| Goedel SFT shard | 23,810 | 66,156,324 | 1,841 / 6,095 | 61 | 23,541 / 13,247 |

The comparison changes the data plan. The two long-form sources require either packing with continuation across windows for language modeling or extracting authentic state transitions for short action supervision. Simply raising the whole-proof context to 2,048 would still miss 13,247 Goedel examples. A whitespace-normalized post-name signature matched across sources in 98 distinct cases. This is a weak lower-resolution screen that omits imports, theorem names and surrounding namespace context. It cannot certify absence of overlap. The first size audit rejected alternate spacing before by. Retaining source spacing and checking the assignment with a whitespace-tolerant expression fixed the audit.

### Tau Ceti sample

Recover complete subtree inventories from the pinned root instead of using a partial top-level tree. Six purposively chosen subjects (combinatorics, geometry, linear algebra, order, measure theory and topology) contained 20,414 Lean blobs totaling 295,101,625 bytes. Geometry needed more than 2 MB of metadata, so the retry allowed 8 MB per tree with a mandatory completeness check. Sample three ordinary source files per subject in stable hash order after path and 150 kB size exclusions. The 18 downloaded blobs totaled 229,991 bytes, with 170 line-start theorem or lemma headers and no matches to the narrow caution pattern. File contents were checked against the pinned Git blob IDs. This does not establish proof counts, originality or benchmark separation. Keep Apache notices, the release toolchain and pinned Mathlib identity. Start a future pilot by tracing a small dependency-closed module set and measuring port cost. The host release candidate differs.

### Host authorization diagnosis

The host Drive about request succeeded while the supplied folder returned zero children through the same remote. A named child that the connector can see returned directory not found. The existing host OAuth configuration requests [drive.file](https://rclone.org/drive/#drive-file), restricting file access to the app's files. The account identity itself was not confirmed. No changes to authentication or sharing. A separate read-only remote authorized for an account with viewer access would allow a transfer test if needed. Read-only OAuth is account-wide, so use a narrowly shared account for least privilege. The [headless setup](https://rclone.org/remote_setup/) stays between the owner and host. No secrets in artifacts.

### Access restored · 19 December 19:22 UTC

After owner reconfiguration, authenticated host metadata lists four archives totaling 105,725,583,360 bytes and three recovery JSON files. All four expose MD5 metadata. Read the 1,511-byte recovery inventory successfully and validated a 512-byte tar header from Workbook. These establish read access only. Whole-archive checksums have not been recomputed. No PutnamBench contents accessed. No bulk transfer required. The host remote is write-capable and Track D uses it only for reads.

Subsequent read-only range checks inspected the first MiB of each non-benchmark archive in memory. No archive extraction to disk. Workbook and Goedel-Pset contain both unresolved and resolved manifests. The latter list Lean 4.8.0-rc1 with 4,462 project files and Lean 4.9.0-rc1 with 4,644 project files respectively. Their snapshot manifests declare Apache-2.0 and MIT, consistent with the upstream declarations. Neither resolved record identifies Mathlib in the package list by that name. Verify the project file inventory before claiming an equivalent environment. The Numina prefix consisted of environment-project entries and did not establish a matching toolchain. These are small header samples. They establish neither the presence of verified records later in the tar files nor eligibility for training.

### E22 · Tau Ceti leaf module ports

Two of 18 samples had only Mathlib imports. Review those two pinned blobs, keep source bytes intact and append fully qualified axiom queries for every line-start theorem. Use separate non-root, CPU-only offline containers with the E18 limits and pinned local Lean 4.37.0-rc2 and Mathlib 0c200c9b. Rerun each successful module in a new container. Both [lexicographic sums](https://github.com/TauCetiProject/TauCeti/blob/414f5dd11b2b211ceb58bee2c7ee1d37957de700/TauCeti/Order/Sum/Order.lean) and [germ homomorphisms](https://github.com/TauCetiProject/TauCeti/blob/414f5dd11b2b211ceb58bee2c7ee1d37957de700/TauCeti/Order/Filter/Germ/RingHom.lean) compiled twice. Their 9 and 3 named theorem declarations respectively passed both axiom checks. Total wall time 5.16 seconds for 9,279 source bytes and four launches. The 0.21 CPU seconds in the ledger cover the client only.

This estimates a best-case local port path. It excludes all 16 samples that import Tau Ceti, uses two modules from one subject and repeats the same compiler. It neither checks the original environment nor establishes general corpus yield. Preserve approval boundaries and Apache-2.0 provenance. Keep these records quarantined pending training eligibility and contamination checks.
