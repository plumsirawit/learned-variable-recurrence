# Track D0/D1 archive and Zahedi handoff

**21 December 2026 · Archive only.** The owner accepted the [final closeout](FINAL.md). Experiments remain stopped. No D2 work, replay, benchmark access or model loading is authorized by this handoff. The next agent owns D2 under a separate brief. This document records preservation of the closed Ribeiro workspace and a procedure for private recovery.

## Start here

* Use the private owner Drive folder `lvr-prover-artifacts/D0-D1-20261221-15d592d`. Use the account's authenticated Drive connection. Never make a link public or put authentication material into Git. The private link is in the owner's closeout message.
* Keep the **recovery key** separately. Its location on the shared account is `$HOME/.lvr-d01-15d592d/archive.key` (directory 0700, regular file 0600, 65 bytes including the final newline). Back it up to an owner-controlled secrets vault outside this Drive folder. The encrypted backup alone cannot recover a lost key. Never print or paste the key into a message or command argument. If the home mount differs on Zahedi, privately provision that file and set `LVR_ARCHIVE_KEY` to its path.
* Source-of-record on Ribeiro is `/tmp/lvr-spongn/track-d/` with the independent clone in `repo/` at research closeout commit `15d592d713ede3509f91eaa742ffa59b2671d9169fb4ded6a51c201da322fa47`. The migration commit adds documentation and recovery aids only. Keep the original root and its STOP file intact. Local archive preparations live separately at `/tmp/lvr-spongn/d01-archive-15d592d/`. Neither temporary path is a durable backup.
* For metadata only download **meta** and **accounting**. For the current reference add **receipts-00** and **ckpt-longfit-00**. Use the [ciphertext digest index](migration/ciphertext.sha256) from the engineering branch. The [offline recovery helper](migration/restore.sh) checks each requested part and leaves a fresh stopped copy. It does not run a model or a Lean process.

## Storage and route decision

Ribeiro's local ZFS temporary filesystem reported about 4.9 TiB free. ZFS reported no explicit dataset, reference or account quota on that filesystem. The 3 GiB shared home had only 396 MiB free. Its only new persistent payload for this archive is the tiny recovery key. Leave the existing E14 handoff in place. The shared NFS scratch temporary area reported about 132 TiB available, but its per-user quota service was unavailable and retention is unconfirmed. No data was staged there. A private empty directory was provisioned during checks.

Noninteractive SSH from Ribeiro to Zahedi failed authentication with strict host-key verification. No server configuration was changed. Zahedi's disk capacity, quota, mounts, library availability and GPU have **not** been verified. Drive reported 4,712,229,822,661 free bytes before upload. The owner authorized a private backup there. Using the Drive copy avoids a host-to-host login dependency. The folder and child were created under My Drive with owner-only access. The archive keys are separate from the uploaded data.

Before copying to Zahedi, choose a private directory on local storage outside home. Check `hostname`, `df -h`, `df -i`, the applicable per-user quota and retention policy for the chosen path. If quota is unavailable do not rely on filesystem capacity alone. Start with metadata only. The full copy needs space for both compressed ciphertext and extracted files, including filesystem overhead for nearly 884k small files. Budget 160 GiB free and at least 1.1 million free inodes **before** a full download. A 20 GiB local allowance suffices for the selective reference example below including the helper's safety margin. Archive storage and any future D2 working allocation are independent.

## Private recovery procedure

These commands are for a future authorized operator in a clean engineering clone. Install GnuPG 2, zstd, GNU tar and coreutils, Bash, awk and rclone. The local recovery helper never connects to the network. If Drive is accessed through another authenticated channel, supply the original encrypted files with their exact names. Do not use a sync command that could remove files. The example assumes that the owner has configured the same `gdrive:` remote on the receiving machine. A shared home directory alone does not establish that.

```bash
set -euo pipefail
umask 077
hostname
df -h /tmp "$HOME"
df -i /tmp
if command -v quota >/dev/null; then quota -s; fi
rclone about gdrive:
remote='gdrive:lvr-prover-artifacts/D0-D1-20261221-15d592d'
rclone lsf "$remote" --files-only
```

After validating the storage target and remote, use the following in the same shell. Replace /tmp if another private local filesystem has been approved. This example restores metadata, receipts and the eight E53 final and eight phase-boundary checkpoints. For metadata only omit both optional names from the array.

```bash
base=$(mktemp -d /tmp/lvr-d01-receive.XXXXXXXX)
mkdir -m 700 "$base/download"
parts=(receipts-00 ckpt-longfit-00)
printf '%s.tar.zst.gpg\n' meta accounting "${parts[@]}" > "$base/wanted.txt"
rclone copy "$remote" "$base/download" --files-from-raw "$base/wanted.txt" \
  --immutable --checksum --transfers 2
bash reports/track_d/migration/restore.sh "$base/download" "$base" "${parts[@]}"
```

Use the printed private recovery path. A valid run ends with `RESTORED` listing the selected groups. Keep the encrypted input if interrupted and use a fresh output directory. If a transfer failed, retrieve the affected part again into a new directory and verify it against Git. Do not replace an existing file in the original archive. Disregard incomplete extraction trees. The helper checks pinned ciphertext SHA256 before decrypting, compares accounting and rechecks every selected non-meta payload against its individual checksum. The two STOP copies must agree. It does not verify available quota, authenticate Git or grant permission to use restricted inputs. Review permissions before making the historical tree read-only. Never point a D2 writer at it.

For a full recovery, derive the optional names from the authenticated index in a trusted clone. In the previous example replace the array declaration with the following and keep the rest unchanged. Restoring all groups is unnecessary for a normal handoff.

```bash
mapfile -t parts < <(awk '{print $2}' reports/track_d/migration/ciphertext.sha256 |
  sed 's/\.tar\.zst\.gpg$//' | grep -vxE 'meta|accounting')
```

After full extraction, from the recovered directory run the following integrity checks. They read files only.

```bash
(cd artifacts && sha256sum --quiet -c ../meta/files.sha256)
(cd artifacts && sha256sum --quiet -c ../meta/artifacts.sha256)
(cd accounting && sha256sum -c CHECKSUMS)
```

## Inventory and preservation priorities

The encrypted archive contains 29 parts totaling 53,465,391,524 bytes (49.79 GiB). The four-part reference example downloads 3,126,971,126 bytes. The 27 payload groups contain **883,588 regular files, 72,371,824,029 logical bytes**. The index and accounting are separate encrypted groups. No original data was deleted. Exact file membership, logical sizes and digests live in the private index. A file name is not sufficient to identify a checkpoint.

| Priority and group | Contents and reconstruction limits |
|---|---|
| Essential · meta | `parts.tsv` gives group, member count and logical bytes. `checkpoints.tsv` gives part, relative path, bytes, SHA256 and presence in the historical manifest. `files.sha256` covers every payload file. Also includes per-part manifests, the ledger and reconciliation, STOP, package inventories, Lean pins, the exact engineering and private proto source snapshots and checker patch. |
| Essential · accounting | All 188 Codex GPU tickets copied from the shared history with the original fields, omitting other operators. Match against the immutable ledger and reconciliation. No scheduler state or live lock needs to travel. |
| Essential · receipts-00 | 1,865 files including primary reports, receipts, source identities, root-level logs, `alphabet.json`, `pairs.json`, STOP and files pinned in the historical digest register. Full provenance and replay also need the underlying evidence groups. |
| Essential · ckpt-* | 259 files named `last.pt`, 53,421,386,205 bytes. This includes 76 phase-one images and eight E14 inference exports. The remaining 175 include several trainer formats. Preserve exact weights, optimizer moments, random states and counters where present. Retraining need not reproduce them. |
| Essential · evidence-00 | 879,502 files of original outputs, script receipts, generation shards, negative results, verification caches and other small records. Historical timing, failed paths and sampling cannot be recreated exactly. Extract only to a filesystem with enough inodes. |
| Rebuildable with exact inputs · bundles-00 through -03 | Twenty tensor bundles totaling 13,386,415,311 bytes. These encode data order, masks, schedules, eligibility and component pools. Rebuilding depends on the precise extraction and exclusion chain. Preserve them for exact comparison. |
| Rebuildable in principle · kimina-00 | Distill and RL 0.6B snapshots with tokenizer and config. Pinned upstream revisions and checksums are in the [D0 audit](baselines/kimina.md). The sampled answers and verifier outputs remain indispensable. |
| Restricted · quarantine-00 | Third-party samples, versioned manifests, notices, Goedel V3 training shards, Tau Ceti samples, porting and rejection records. No new training approval. Never execute shell histories or other embedded tool calls. Do not treat upstream claims as local proof certificates. |
| Supplementary · e14-00 | Only the E14 export alphabet. The eight inference-only models themselves are under `e14-science/` inside **ckpt-other-00**. Use both groups and the [E14 register](../handoff/engineering_to_science/e14-inference.sha256) relative to that subdirectory. |

The 1,331 distinct historical files all matched their original hashes during preservation. The new register also includes ten previously unlisted phase-one files and eight separately listed E14 exports. Newly recorded digests establish snapshot identity at archival time. The original ledger, accounting and manifests remain unchanged. The historical medium-scale balance was 17.1898 of 28 exclusive GPU hours, 31.5723 GPU hours across all categories, 669 ledger rows and three entries without CPU measurements. These are frozen accounting figures. The archival work used storage, network and CPU only.

### Selective restore map

| Objective | Parts in addition to meta, accounting and receipts-00 |
|---|---|
| Reference E53 broad 11M seed 29, all E53 parents and E57 search policies | ckpt-longfit-00. The reference is `longfit-pilot-29-broad/last.pt` at step 27,259, SHA256 `48672b450b8c49bd38dccb7c6ab9d8ddbd23bad39064511aa504573a25a20f18`. Its 543-symbol alphabet is `fb519c2c88a3e2427a21a0c90e200450b96d4a7c72f99260877723b3c7d4acf8`. Both E53 exposure bundles live in bundles-01. |
| E59 lower-rate controls | ckpt-tailfit-00 plus ckpt-longfit-00 for inherited dense parents. Subtract inherited counters when charging the branch. |
| E46 retrieved-name models and E61 policy sources | ckpt-contextgen-00. Add ckpt-labelpolicy-00 for the E58 same-prompt and uniform controls and bundles-00 for context data. |
| E20 parent pool | ckpt-pretrain-00 and -01. Use individual rows of checkpoints.tsv to resolve reused runs across other families. |
| E28 recovery comparisons | ckpt-recovery-00 and ckpt-recoverydet-00. The exact deterministic result was conditional on that build and backend. |
| Earlier controls, kernel and mixed curriculum | ckpt-early-00 through -02 and ckpt-other-00 through -06. Check metadata first to avoid overfetch. |
| Full recorded decisions and fine-grained cost audit | evidence-00 plus the group for the relevant model. Do not infer permission to rerun evaluation from restored data. |

## Data and provenance

The original artifact root is the parent of the engineering checkout. The parent of that root, `/tmp/lvr-spongn/`, contains shared infrastructure from Science. The archive intentionally does not copy that entire tree.

* **Training.** `pairs.json` and `trace_manifest.json` are v1. The v2 equivalents live under `data-v2/` with the source identities. The [v2 record](datasets/mathlib-v2.json) has 242,041 screened pairs from 3,760 modules. The private metadata package contains `selected-train-traces.tar`, which has only the 3,760 compressed inputs selected by the union of v1 and v2. Their raw bytes matched the original manifests. The source archive uses the original flattened relative names from the shared `traces/` directory. For recovery, unpack it separately into a new private directory and run `sha256sum --quiet -c /absolute/path/to/meta/selected-train-traces.sha256` from there. Retain [Mathlib attribution and exclusions](datasets/README.md).
* **Formal training data.** Use E16 and [E23](scaling/joint.md) for source and action eligibility, [E29](datasets/kernel_text.md) for proof terms, [E31](datasets/definitions.md) for definitions and [E50](datasets/subterms.md) for typed subterms. Check the hash of the whole training bundle and prompt exclusions for the exact supervised tail. The extended E53 schedule is [specified separately](scaling/exposure.md). Changes in tokenization, context or draw order can invalidate earlier identity checks.
* **Evaluations.** The archive preserves existing Track D measurements. It omits shared global theorem lists, protected partition sources, unused benchmark roots and raw shared caches. Do not bulk-copy the shared project tree to compensate. Keep miniF2F Test, locked Mathlib, PutnamBench, 501 C21 reserves and 516 unused development roots closed. Both previously used 512-site panels and miniF2F Valid are exposed. [Reserve provenance](../handoff/engineering_to_science/2026-12-20_reserve_provenance.md) and [independent confirmation design](confirmation.md) apply. An archived trajectory does not establish uncontaminated supervision.
* **External inputs.** Preserve the [Goedel V3 audit](datasets/goedel_v3.md), [corpus register](datasets/external.md) and their source licenses. The encrypted quarantine part contains only the bounded local investigation materials. Original large Drive archives remain in their existing locations. No claim that every public dependency or upstream corpus has a local mirror.
* **Deliberately omitted from transfer.** Virtual environments, package caches, local account configuration, credential stores, Git administrative directories, notification messages, host job controls and lock files. Existing originals on Ribeiro were left in place. The historical engineering and proto Git archives supply tracked source without local remotes, reflogs or credentials. Live coordination files must never be restored into another machine's scheduler. The isolated research STOP is included.

## Environment and reusable engineering

The [D0/D1 runbook](../../track_d/README.md) is historical. For any independently approved new phase, rebuild dependencies in a new workspace before evaluating compatibility. No experiments were used to validate this migration.

| Area | What to carry forward | Pitfall |
|---|---|---|
| Host | Ribeiro had one L40S, EPYC 7763, 64 physical cores and about 503 GiB RAM. Measure Zahedi separately. | `cpu.sh` and `lean_workers.py` assume a particular affinity map, reserved cores, 54 worker profile and memory floor. Never copy those limits blindly. |
| Python | Python 3.12.3, torch 2.14.0, Transformers 5.25.1, NumPy 2.3.5, Triton 3.8.0, tokenizer package 0.23.3, safetensors 0.8.0. See private `meta/main-packages.txt`, `corpus-packages.txt` and `proto-packages.txt`. | The original `env` read a shared Python environment via `readonly.pth` pointing to `/tmp/lvr-spongn/venv_vllm/lib/python3.12/site-packages`. The versions are an observed inventory. Verify driver and wheel compatibility. The repository requirements alone do not replicate all three environments. |
| Lean | Lean v4.37.0-rc2, Mathlib 0c200c9b54fe785fbaeea52be8f47c60245788bc, REPL 7cd717a51e67c03a812db605c9a3478b3c1d6bce. The private index has the Lake manifest and toolchain file. | Rebuild compatible packages under a separate prefix. The historical code hardcodes `elan/toolchains/` and `lean/prover/.lake/packages/` beneath the shared root. Matching versions alone does not reproduce a proof-state harness. |
| External checker | The private `proto-a90c328.tar` is the tracked tree of proto-lean-corpus branch track-d-ribeiro-checker at a90c3288676901bb5856f711320e2e17f0f2dd08. The accompanying patch is relative to 427d89d2de790fbad7bdb7290aea5d2d3b920498. | Ribeiro refused unprivileged user-namespace UID mapping. [Checker notes](datasets/checker.md) describe the isolated Docker alternative for untrusted code. Docker access on Zahedi is unknown. Native Lean was used for trusted project inputs. Never directly replay external agent shell histories. |
| Decoder | [Model](../../track_d/model.py), [recipe training](../../track_d/recipe_fit.py), [long fits](../../track_d/long_fit.py) and [recovery evidence](scaling/recovery.md). Ordinary AdamW control, tied embeddings, RMSNorm, RoPE, SwiGLU, BF16. | Expect per-family specifications. In the long trainer, full saves carry model, optimizer, statistics, CPU/CUDA RNG and spec. Phase images omit optimizer and RNG. E14 exports are inference only. Inspect the matching loader before any separately approved use. A warm start is a different lineage from a random initialization. |
| Search | [E57](scaling/deferred.md), [E58](training/label_control.md), [E61](training/fresh.md) and [evidence tables](../handoff/engineering_to_science/2026-12-21_evidence.md). | Distinguish proposed tactics, audited transitions and independently checked original proofs. Preserve prefix fidelity, axiom checks, fresh names, independent restarts and equal-budget symbolic controls. Charge attempts, rejected labels and fresh confirmations separately. |
| Host controls | [control.py](../../track_d/control.py), [capacity.py](../../track_d/capacity.py) and [queue.sh](../../track_d/queue.sh) record D0/D1 rules. | Paths, coordination checksum, STOP flags, deadline, 50M guard, budget history and priority markers are tied to the closed cycle. Never reuse this queue or disable its guards. D2 needs new authority, names, roots, controls and accounting. |

## Recommendations for the next owner brief

1. Start with integrity and eligibility review. Keep the archive read-only and derive a separate allowlist of usable inputs. A complete archive is not itself a training set. Do not use parameter files to initialize a student advertised as trained from random initialization.
2. Keep a simple, costed baseline. E53 broad 11M seed 29 is a reference for harness comparisons. Use E46 L for the distinct name-conditioned lineage. Preserve the distinction between 149-site and 242-site comparator unions and cost-matched search.
3. Prioritize data with independently replayable short procedures and matched human controls. E58 improved coverage on supplied problems but added little outside the wider automation union. E61 produced only six distinct residual successes, below the prespecified supply threshold. Reopen that acquisition family only on a material change in supervision, representation or scale.
4. Retain [decision criteria](ROADMAP.md), [demonstrator assumptions](scaling/pilot_assessment.md) and [1B costs](scaling/campaign.md) as planning references. D2 activation, resource limits and any 114M or 1B execution require a separate owner brief. No unused allowance carries forward.

## Verification at handoff · 21 December 2026, 00:06 UTC

* The 29 encrypted parts and the small plaintext checksum index were present exactly once in the owner-only backup folder. All 30 reported SHA256 values and byte counts matched, totaling 53,465,394,183 bytes including the index. The [Git copy of the index](migration/ciphertext.sha256) has SHA256 `63f73b989f36fe7350978dbfd7fc25bfe1d11eb2a1009555de153d9a9de92a67`. Trust the copy from an authenticated engineering checkout.
* All 27 local payload archives were independently decrypted and streamed through SHA256 member checks. All 883,588 regular files matched. The metadata and accounting archives were compared with the source copies. The eight E14 exports and alphabet separately matched their export register.
* A private Drive round trip on Ribeiro restored meta, accounting and receipts-00 through the supplied helper. All 1,865 receipt files and the 3,760 nested approved training traces matched their hashes. The other remote parts were checked against Drive's SHA256 metadata without downloading them a second time. No Zahedi restoration, model deserialization or experimental execution took place.
* The first sandboxed encryption attempt could not start the isolated GnuPG agent. Its incomplete fragment stays outside the transfer set. The retry, metadata checks and round trip succeeded. Use only files listed by the authenticated index. An empty scratch staging directory, private local checks and the original research tree remain untouched after verification.
* The historical STOP digest remains `0890352778aa2ced110ab62535c1ab7591316535929bb42c75ff123756cc67b6`. Both original accounting digests still match [the final reconciliation](evidence/reconciliation.json). Back up the recovery key separately before retiring the account. No other manual step is needed to retain the Drive copy.
