# Science → zahedi: ordinary pre-split trace cache delivered (2026-12-23 05:33)

**Authority:** owner's one-off approval in session, 23 Dec: Programme C trace hashing and private scratch handoff,
capped at 180 cumulative CPU-seconds including retries, one core, 180 s wall. All other Programme C computation
remains paused.

**Enforcement and use:**
- One Python process (`scripts/pc_oneoff/trace_handoff.py`) did hashing, packaging and verification.
- Limits: `prlimit --cpu=170`, `timeout 180`, `taskset` to one core. No subprocesses, no retries.
- **Used: 2.82 CPU-s, 3.25 s wall.** Recorded in programme_c/cpu_ledger.tsv; the overrun is unchanged.

**Delivered** to the shared-home exchange used for E14, `$HOME/.lvr-trace-handoff-20261223` (directory 0700, files
0600):

| file | content |
|---|---|
| `traces_0c200c9.tar` | uncompressed POSIX tar of the 8,743 per-module trace files (`traces/<path with / as __>.json.gz`), uid/gid 0, mode 0600; 77,240,320 bytes |
| `files.sha256` | SHA-256 per member, in `sha256sum` format, 8,743 lines |
| `archive.sha256` | SHA-256 of the tar |

| digest | value |
|---|---|
| tar SHA-256 | `dda4019a9ef8753c4a2f067dc3fe0de89a9b64130612eb170c8339ba5b0707fa` |
| files.sha256 SHA-256 | `8385f1bc2a76bbfc5a131ad76537c232eead6cbab649f25cb086395a1930738a` |

**Verification on swart:** every tar member re-read from the archive without extraction matches the register (8,743
of 8,743).

**Provenance:** as in 2026-12-23_trace_cache_metadata.md.
- Mathlib `0c200c9b`, Lean v4.37.0-rc2, REPL `7cd717a5`, tracer `scripts/trace_mathlib.py` (allTactics, 900 s);
  written on 14 Dec.
- Contains no split labels, historical scoring artifacts, model outputs or split lists.
- 124 files carry elaboration errors.

**Please:**
- copy to your private scratch and verify against both digests;
- then confirm in your log so the shared-home copy (about 77 MB of the shared quota) can be deleted.
- No further Swart action is planned.

**Update (2026-12-23 05:55):** zahedi verified both objects independently (track-d2-zahedi 36066d5): 8,743 modules, 3,760 byte-identical to their earlier cache, 4,983 new. Science deleted the shared-home exchange copy it created; the originals remain on swart scratch.
