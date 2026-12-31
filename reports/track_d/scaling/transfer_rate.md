# E59 · Transferring the longer formal mixture to proof actions

The seed-29 E53 models have a striking first-phase difference. At 11M calibration NLL at the dense boundary is .936 compact versus .641 broad. At 38M it is 1.242 versus .632. After 741 action updates on broad data the losses have risen to .773 and .714. At the end they are .576 and .570. Calibration here uses the small training monitor panel. These observations motivated an exploratory comparison before completion of seed 41.

## E59a · What can the dense models already do?

Evaluate all eight E53 dense checkpoints on the existing 512 main sites. Use CPU greedy decoding, individual action checks and cold replay as in E53. Compare before and after supervision for each fixed parent. Report full holdout NLL, identifier recovery, strict completions, marginal coverage, applicability and changed states. The dense mixture includes packed human state-action text. A dense checkpoint has already seen examples of the supervised task format, with the E53 visible-prompt exclusion. No claim of learning without any demonstrations. The additional panel remains available for the new final policies in E59b.

## E59b · Is resetting to the original peak too aggressive?

Use only the E53 broad models. Change one factor after the dense boundary, dividing the peak of the second cosine schedule by four for both widths and both seeds (.00025 / .000075). Retain all 12,000 steps, example order, clipping, zero-initialized action optimizer state, weight decay and monitoring. Precommit to the final checkpoint. Use the original E53 broad action tails as the matched controls. No separate rate selection by evaluation outcome. Confirm branch recovery and optimizer equality with an uninterrupted toy run at the original peak before admitting these four runs.

Check training and validation trajectories, clipping and activation statistics in addition to E53's paired proof readouts on both panels. Use matched width comparisons, paired file intervals and separate training tail cost. No pretraining ticket is repeated. Allow at most 1.5 new medium GPU-hours. A lower peak reduces both the peak displacement and accumulated learning rate. It may act like early stopping. Success requires evidence in verified outcomes. Compare a shorter tail only if justified by measured trajectories.

## Execution

Use `bash track_d/dense_series.sh` for E59a after the corresponding E53 main results exist. Verify that every stage checkpoint matches the final run's configuration, the complete dense trajectory, position counts and uncontended status. Retain stage hashes. New CPU decodes and replay have private E59a keys.

Use `bash track_d/tail_series.sh fit` then run `bash track_d/tail_series.sh eval` independently. Only fit submits GPU work, after E58 sampling. It waits for each E59a parent receipt. Use 650 / 1,200 internal seconds with 120 extra seconds required at ticket start. The checkpoint must also match the SHA-256 from E59a and the full expected architecture and data specification. The ordinary two-phase trainer takes the parent only on explicit request. It restarts AdamW in exactly the same place as E53. The summary includes pretraining, with inherited counters recorded separately. Subtract those fields for incremental training cost. Save every 400 global steps and at phase boundaries as before.

The CPU toy replay resumed from a dense checkpoint, stopped after eight action updates and resumed again. With the original peak it reproduced every final tensor and optimizer state, including the same probe trajectory. The low peak changed the update trajectory while preserving targets. The guard rejected both wrong checksum and wrong parent peak. All 125 CPU tests passed. The CPU toy establishes mechanical consistency. Independent BF16 jobs may diverge numerically.

## E59a results

At 11M the dense-to-final strict counts on 512 main roots were 14→39 and 5→24 for compact, 12→40 and 8→30 for broad (seeds 29 and 41). At 38M these were 6→33 and 10→31 for compact, 15→26 and 16→32 for broad. All eight improved in absolute coverage. The 38M broad dense checkpoints already admit 59 and 64 actions, rising to 86 and 90. [Paired gains, losses, file intervals and parent hashes](../evidence/E59a.json) are recorded separately. This is the effect of the additional action phase including its training budget. The dense checkpoint had already seen action-formatted text.

## E59b results

[Exact evidence](../evidence/E59b.json) contains the two arms for both widths, seeds and panels, with paired outcomes and the optimizer probes. Here each entry runs from the E53 broad reference to one-quarter of its action peak. Each pair shares its own dense checkpoint. NLL is the action holdout on the main panel. Clipping is over the 12,000 supervised steps.

| Width, seed | Main strict | Additional | Outside basic controls | Applicable | Changed | NLL | Clipped |
|---|---|---|---|---|---|---|---|
| 11M, 29 | 40→30 | 32→37 | 11→7 | 234→192 | 194→162 | .60438→.60429 | .96%→10.99% |
| 11M, 41 | 30→26 | 29→25 | 7→4 | 181→161 | 138→132 | .60511→.59759 | 1.45%→13.13% |
| 38M, 29 | 26→31 | 31→35 | 9→8 | 177→208 | 151→181 | .60241→.64943 | 24.93%→100% |
| 38M, 41 | 32→36 | 32→37 | 11→9 | 189→186 | 159→154 | .59448→.63201 | 23.02%→100% |

The 38M change adds nine strict completions on each seed while worsening holdout NLL. Main and additional 95% paired file intervals in percentage points were [−1.03, 3.11] and [−1.11, 2.75] on 29, [−1.25, 2.69] and [−0.91, 3.09] on 41. At 11M totals fell five and eight. Only the main 11M seed-29 contrast excluded zero (−3.61 to −0.38). The larger model clipped **every** supervised update at the lower peak. Mean pre-clip gradient norms were 1.659 / 1.626 versus .954 / .947. The lower peak also reduced terminal training probe NLL from .326 / .306 to .252 / .237. This is consistent with a changed optimization and generalization tradeoff. A lower rate cannot be assumed to correct clipping or improve useful transfer.

Outside the 149-site comparator union every contrast was negative. Preserve the 11M .001 and 38M .0003 AdamW controls. Do not select a new rate from these panels or claim a replicated capacity law. Four incremental tails charged .6687 exclusive GPU hours. E59b used 6.92 measured CPU hours including evaluation. Dense training charges stay in E53. Subtracted the recorded inherited CPU and target counters for each tail.
