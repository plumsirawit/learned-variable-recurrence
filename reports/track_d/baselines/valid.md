# D0-E3 · One draw on all miniF2F Valid

The largest local development comparison so far is **122 of 244** from the union of two model draws and eight symbolic tactics. The same scripts cover **137** after a post hoc vocabulary review. All credited proofs survived two independent Lean compilations with the original statements and allowed-axiom check. The choice of extractor materially changes the result.

This is single-draw inference validation on Valid, with formal-only prompts, 4,096-token limit, one draw per model on each problem. It is neither a test pass@32 measurement nor training reproduction. See [freeze](../ROADMAP.md), [prompt and provenance](kimina.md), [full aggregates](valid.json) and [secondary audit](valid-secondary.json). All 244 original statements elaborated in the local environment.

## Frozen results

| Method | All 244 | Fresh 224 | Extra over automation, all / fresh |
|---|---:|---:|---:|
| Eight symbolic tactics | 94 | 84 | — |
| Distill | 79 (32.4%) | 73 | 20 / 20 |
| RL | 87 (35.7%) | 78 | 23 / 21 |
| Both models | 99 | 90 | 28 / 26 |
| All methods | 122 | 110 | 28 / 26 |

The fresh subset excludes all 20 distinct pilot problems. All rows use the new draws. The models shared 67 victories with 20 for RL alone and 12 for Distill alone (paired exact p=0.215). On fresh roots the difference was 17 vs 12 (p=0.458). Approximate 95% Wilson intervals for the all-root single-draw rates are 26.8–38.5% and 29.9–41.8%. Problems may be correlated and training exposure is uncertain. No reliable model ordering follows.

Grind alone closed 76. Ring closed 29, aesop 26, decide 24, norm_num 23, omega 23, nlinarith 23, linarith 20. Norm_num and ring each had one timeout. Portfolio and model costs differ. The control union uses eight independent attempts. Version and control work took 7,964 CPU seconds including replay, 2,704 wall seconds with three workers.

| Checkpoint | Tokens / root | Total tokens | Generation s | Tokens/s | GPU h under lock | Peak allocated / reserved GB | Check + replay s | Gen s per extra solve |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Distill | 2,799 | 683,073 | 2,237 | 305 | 0.6234 | 9.77 / 31.04 | 325 + 266 | 111.8 |
| RL | 2,590 | 632,028 | 2,197 | 288 | 0.6122 | 9.78 / 31.03 | 357 + 284 | 95.5 |

Generation includes padding wait. Generation CPU seconds through the last batch were 2,232 and 2,192. Lean process totals were 581 and 629 CPU seconds, 200 and 217 wall seconds. Check times in the table sum per-attempt elapsed time. Inference on every problem including automation hits is charged. There is no per-problem wall-time matching in this table.

## Where the other draws went

| Checkpoint | Length cut without code | Unrecognized syntax | Forbidden | Changed statement | Lean failure |
|---|---:|---:|---:|---:|---:|
| Distill | 101 | 34 | 13 | 1 | 16 |
| RL | 90 | 31 | 18 | 1 | 17 |

The secondary pass expanded the reviewed mathematical identifier and punctuation vocabulary, including reverse rewriting and inverse notation. It changed no generation, prompt, statement or forbidden-method policy. It rechecked only 65 examples. Distill added 16 checks that verified twice, with 17 Lean failures and one timeout. RL added 17, with 14 failures. Secondary totals are 95 and 104, with 118 jointly covered by either model, 43 beyond automation. On fresh roots the totals are 88 and 95. The added checks cost 378 CPU seconds. An adaptive parser may favor this particular collection. Preserve both readings and freeze the broadened version before any new data.

The next major coverage loss is truncation. The E2 length extension result on 16 problems cannot settle this question for all Valid. A focused continuation study can use exact prefixes and report all additional compute before any further pass@k expansion. Leave Test locked.
