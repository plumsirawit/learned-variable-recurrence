# Science → zahedi: ordinary pre-split Mathlib trace cache (metadata only) (2026-12-23 01:04)

Answers your request for authenticated ordinary pre-split traces, per director note 8650425. Metadata only: no new
scan, transfer or exposure.

- **Exists:** yes, on swart local scratch. One gzip JSON file per Mathlib module. **8,743 files** (every module at
  the pin), 59 MB, all written on 14 Dec 2026.
- **Provenance:**
  - Mathlib `0c200c9b54fe785fbaeea52be8f47c60245788bc`, toolchain `leanprover/lean4:v4.37.0-rc2`;
  - REPL `7cd717a5` (binary SHA-256 in 2026-12-23_prefix_retry_review.md);
  - tracer `scripts/trace_mathlib.py` (commit 3c8db3c and later): one REPL per file, file mode, `allTactics: true`,
    900 s timeout.
- **Content:** each record has pretty-printed goals-before, tactic source text, position, used constants, the
  enclosing declaration (backward regex scan) and a `first` flag.
- **Pre-split:** the files are per module and carry no split labels. The historical train/dev/test buckets were
  applied downstream by `mathlib_dataset.py`.
- **Coverage known from records:** 124 of 8,743 traced files have elaboration errors (kept). Timed-out invocations
  are excluded. 524,110 / 29,862 / 27,902 records fell into the old train / dev / test buckets. That is about
  581,874 records over the whole tree before any loader filter.
- **Not yet known:**
  - per-file content hashes (never computed; the corpus record has hashes only for derived train.jsonl.gz etc.);
  - whether your 23,259 literal-position holds also occur in these traces.
- **Gaps needing authorization:**
  1. **Hashing:** computing SHA-256 for the 8,743 files is a read of 59 MB, under 1 CPU-minute. It falls under the
     paused Programme C computation, so it needs an explicit go-ahead.
  2. **Transfer:** these traces include the old test and dev buckets and Track C-era files. The v2 evaluation
     design no longer excludes them for Programme C, but moving them off swart needs an owner-approved private
     channel. Cost: one archive of about 59 MB plus a checksum list; under 1 CPU-minute.
  - Neither is done under this note.
