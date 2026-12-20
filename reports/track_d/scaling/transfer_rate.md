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
