# Native Lean 4.36 project replay

[Reproduction commitments](projects436.json) · [Official dependency recovery](CACHE436.md)

All phases run inside the D2 CPU reservation guard with local STOP and revocation checks. Use fresh, private scratch destinations. Never execute producer scripts, upstream Lake files or supplied binaries. No benchmark data, model use, admission or automatic packing in this procedure.

1. Verify the official library, compiler and detached grants. Run project_sources.recover separately for DifferentialGeometry, MathFinLib and Nyll. Read source and notices directly from pinned revisions. Restrict the file names to the inventory and the native geometry directories. Check the reviewed subset against independent source hashes. Restart via immutable markers and recheck the content-addressed objects and index. The entire index is required by project_build.plan.
2. Rehash the compiler and all cache files. Run project_build.build in lane a, eight cores per project, six compiler processes each, 600 seconds outer timeout. Compile with the pinned relative source name and locally fixed package and options. The compiler gets only the isolated runtime, verified dependencies, local output directory and current upstream module. Retain diagnostics privately. The default stack failed on two pilot imports. Synchronous elaboration changed the resulting hashes. Reducing just the stack to 8192 KiB matched all three pilot modules under the original per-process ceilings.
3. A partial build exits unsuccessfully. Inspect its receipt. project_audit.audit checks the exact successful subset, source digests and five compiled files per module. It removes any module with differing files and all known dependents before materializing a new verified library. It also checks imports split across lines. Never pass a partially built directory to project_replay. Subsequent joins only use the separate matched library. Replay and compiled-owner checks remain necessary because a lexical import scan is incomplete.
4. project_link.linked verifies both role grants, the selected crosswalk, exact source bytes, proof boundaries, F2 filter and detached projections. Native geometry without an individual header requires the exact repository NOTICE, license, contributor attribution, reviewed file, origin, revision, index and directory allowlist. The exception cannot be used for External or other projects. Nyll requires individual headers plus the separately pinned third-party notice. Check transitive rights independently. Screen22 additionally fixes the source and proof recovery chain, original owner and parser module identity. Private names require the original module and local owner checks.
5. Run project_replay.run per project with distinct replay lanes and the same verified dependency digest. The original module is passed as a fixed argument derived from the pinned path. The harness checks the theorem syntax, spans, name, type and allowed axioms. Retain immutable per-file receipts. A failed or missing result is never evidence of verification. Compare successful identifiers and evidence, review failure classes and original owner checks before any separate export. A first pass alone grants zero training rows.

## First build

| Project | Retrieved | Reviewed hashes | Main olean matches | All five files and dependency checks | Preliminary proofs | Ready for replay |
|---|---:|---:|---:|---:|---:|---:|
| Differential geometry | 322 | 259 | 319 | 319 | 358 | 354 |
| Mathematical finance | 399 | 274 | 316 | 198 | 144 | 49 |
| Class field theory | 520 | 365 | 436 | 436 | 918 | 846 |
| Total | 1,241 | 898 | 1,071 | 953 | 1,420 | 1,249 |

The two geometry exit-137 results and one dependency stay out. Finance excludes 82 modules before compilation. One more needed an unavailable dependency on a continuation line. Forty private and server file pairs differed despite matching primary oleans. Another 78 modules depended on these or unavailable imports. Nyll excluded 84 modules before compilation, including the closure affected by a declared axiom. No quota or resource increase. Of the 171 proof holds, five are lexical and 166 lack a matched build. No proof count is multiplied by the mirrored source role.
