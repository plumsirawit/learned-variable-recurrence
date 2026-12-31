# D1-E21 · Width-dependent optimization

The [initialization audit](../training/recipes.md) showed that a hidden fan-in correction alone aligned residual RMS but increased gradients. Check an optimizer and readout adjustment before spending a training ticket. Retain ordinary AdamW as the reference.

Use [Tensor Programs V](https://arxiv.org/abs/2203.03466) and the authors' [reference parametrization](https://github.com/microsoft/mup), [Adam implementation](https://github.com/microsoft/mup/blob/main/mup/optim.py) and [shared readout](https://github.com/microsoft/mup/blob/main/mup/layer.py) as motivation. Anchor at 320 wide, 864 hidden, eight heads. Compare three treatments.

* Standard uses the current decoder and AdamW unchanged.
* Fan rescales hidden matrix initialization standard deviation by the inverse square root of the input-width ratio. Preserve depth scaling, RMSNorm, the tied .02 embedding and standard AdamW.
* Transfer uses Fan plus a per-matrix AdamW learning rate divided by its input-width ratio. Multiply the corresponding decay coefficient by the ratio to keep multiplicative shrinkage per step constant. The tied embedding and norms retain the base rate. Scale tied output logits by 320 divided by width. Set the attention multiplier to √40 divided by head dimension to exactly anchor the base scale.

This is a μP-style intervention at finite widths. Hidden width and FFN ratios differ slightly, head dimension varies and the actual reference changes depth. It does not establish asymptotic transfer. Constant clipping also couples parameter groups. Test a 512-wide nine-layer bridge to separate width and depth. Check exact identity at the anchor, shared embedding count, optimizer partition and full versus incremental decoding including padding.

CPU coordinate screen on eight FP32 steps at .0006 without warmup, eight sequences of 128 positions from the same ordered C batches, seeds 17 and 29. Use identical data across parameterizations and initializations to isolate weight variation. Record first and last residual RMS, logits, effective hidden parameter updates, loss, global gradient norm and clipping. Handle this only as a stress test. Shortened contexts, small batch and constant learning rate make this unsuitable for selecting a winning prover. Require stable finite values before advancing a candidate. Tune and compare against standard AdamW on the actual learning task separately.

## Coordinate results

Means over the two seeds. The residual column is the final block's output RMS. Update is the first QKV weight RMS change divided by its starting RMS for step eight. Norm precedes clipping.

| Width × layers | Mode | Residual 1 → 8 | Logit 1 → 8 | Update 8 | Norm 8 | NLL 8 |
|---|---|---|---|---:|---:|---:|
| 320 × 9 | Standard | .073 → 2.32 | .362 → .955 | 1.056% | 1.82 | 4.253 |
| 512 × 9 | Standard | .129 → 6.11 | .456 → 1.403 | .963% | 3.21 | 3.935 |
| 512 × 9 | Fan | .076 → 5.09 | .466 → 1.406 | 1.302% | 2.09 | 3.902 |
| 512 × 9 | Transfer | .076 → 2.14 | .291 → .919 | .928% | 1.46 | 4.257 |
| 512 × 12 | Standard | .130 → 7.81 | .454 → 1.380 | .976% | 1.62 | 3.905 |
| 512 × 12 | Fan | .076 → 6.48 | .461 → 1.408 | 1.303% | 1.64 | 3.892 |
| 512 × 12 | Transfer | .076 → 2.99 | .288 → .930 | .909% | 1.47 | 4.280 |

All 112 updates clipped. This probe deliberately used no warmup. Fan improved initial alignment but left large scale differences after eight updates. Transfer brought the nine-layer residual and logit magnitudes closer to the anchor. With twelve layers a remaining residual gap was visible. Both wider Transfer fits learned more slowly by step-eight loss than standard. Matching internal scales is diagnostically useful and gives no direct indication of provability. The tests passed for anchor equality, parameter groups and cached decoding. The next gate is the full C recipe with the same tuning allowance as E20, including the base-selected rate as the direct transfer control.

## E21b · Real training comparison

Freeze before launch. Run Transfer C at 38.24M using the same seed-17 grid as E20 (.0003, .0006, .001). Select using only final action calibration, lower peak on ties. Record the result at the independently selected 11.33M C rate even if another rate wins. Reuse standard C at both widths from E20. Repeat the selected Transfer fit at 29 and 41 for a paired comparison with the selected standard 38.24M C. Use E20's batches, holding even the order of dense labels and supervised tail fixed. The 11.33M anchor is identical in both parameterizations. Compare internal statistics and generalization alongside the frozen Lean readout. This checks the entire intervention jointly. Isolating the components would require separate trials.

Stop if nonfinite, contaminated or outside the cumulative guard. Also skip the two confirmation fits if even the best Transfer calibration NLL is more than 10% above the best standard 38M C value. This is a cost-saving futility rule. A skipped confirmation cannot exclude delayed benefits or improved proofs. Reserve about 1,700 seconds for all five fits before overhead. Keep all remaining time for corpus, exposure and evaluation work unless results justify further optimizer study.

The three E21b seed 17 calibration NLLs were .66534 / .66258 / .65604 in ascending peak-rate order. The best Transfer run used .001, the small C peak. It trailed the standard 38M C calibration value .64278 by 2.06%, inside the prespecified 10% futility threshold. Continue on 29 and 41. Charge .2795 exclusive hours for tuning.

## E21b confirmation · retain conventional AdamW

| Seed | 38M C | Dev NLL | Applicable | Changed | Strict | Extra | Clipped tail | Final block RMS |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 17 | Standard | .6771 | 62 | 49 | 20 | 1 | 77% | 1.34 |
| 17 | Transfer | .6991 | 56 | 43 | 19 | 3 | 12% | 4.04 |
| 29 | Standard | .6852 | 82 | 67 | 24 | 6 | 71% | 1.36 |
| 29 | Transfer | .6950 | 61 | 48 | 21 | 3 | 10% | 4.08 |
| 41 | Standard | .6815 | 55 | 44 | 18 | 2 | 78% | 1.35 |
| 41 | Transfer | .6941 | 55 | 48 | 14 | 2 | 13% | 3.97 |

Transfer aligned the final block RMS more closely with 11M C (3.99 / 3.80 on 29 / 41) and substantially reduced clipping. Yet its calibration-selected recipe underperformed conventional AdamW on dev NLL for every seed. Strict proof deltas were −3 and −4 on the confirmations with file intervals [−2.38, 1.15] and [−2.30, .62] percentage points. Coverage outside automation also failed to improve. Retain standard .0003 at 38M and .001 at 11M for E23 C. This rejects promotion of the specific joint adjustment in this range. It gives no general result on μP. Confirmation adds .1875 GPU hours and evaluation cost 11,532.94 CPU seconds over all three new policies. Total E21b GPU consumption .4670 hours.
