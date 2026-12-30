# Final independent evaluation · Phase 7

The frozen model accepted 230,242 genuine and 29,056 impostor claims. The observed 11.72% false acceptance rate rules out relying on this academic prototype as the sole access control.

## Integrity and population

The [prespecified protocol](FINAL_PROTOCOL.md) was recorded before scoring. The selected depth-7 XGBoost artifact matched Phase 6 before and after evaluation. SHA-256 `b72ae13cf81e1aefe06ce5d80bd1bc56a891e4f15f6bde02785565bdbb6923df`. The primary threshold remained 0.5107298493385315 inclusive. No fitting, model selection or threshold optimization used the final test.

The preflight verified the comparison, preprocessing and ordered schema contract, source hashes, disjoint participant sets, profile membership, enrollment/probe separation and balanced claims. Exactly 25,215 held-out participants contributed 247,818 genuine and 247,818 impostor comparisons. One inference pass processed 169 shards. Private score caches and local identity indexes remain under the ignored data/final_v1 directory. Exclusive reservation prevents accidental rescoring. All analysis used the saved scores.

| Actual | Reject | Accept |
|---|---:|---:|
| Impostor | 218,762 | 29,056 |
| Genuine | 17,576 | 230,242 |

## Results and differences

All values below use a 0–1 scale. Deltas are final minus the respective development estimate. Sensitivity and genuine acceptance rate equal recall.

| Metric | Training | Validation | Test | Δ train | Δ validation | Test 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| accuracy | 0.907083 | 0.904874 | 0.905915 | -0.001168 | +0.001041 | 0.904331–0.907361 |
| balanced_accuracy | 0.907083 | 0.904874 | 0.905915 | -0.001168 | +0.001041 | 0.904331–0.907361 |
| roc_auc | 0.967296 | 0.965576 | 0.966259 | -0.001037 | +0.000683 | 0.965335–0.967179 |
| average_precision | 0.962579 | 0.960363 | 0.961096 | -0.001483 | +0.000733 | 0.959926–0.962260 |
| precision | 0.889153 | 0.887093 | 0.887944 | -0.001209 | +0.000850 | 0.885607–0.890216 |
| recall | 0.930119 | 0.927841 | 0.929077 | -0.001042 | +0.001236 | 0.927789–0.930426 |
| specificity | 0.884046 | 0.881907 | 0.882753 | -0.001293 | +0.000846 | 0.880015–0.885470 |
| f1 | 0.909175 | 0.907010 | 0.908045 | -0.001130 | +0.001035 | 0.906646–0.909411 |
| far | 0.115954 | 0.118093 | 0.117247 | +0.001293 | -0.000846 | 0.114530–0.119985 |
| frr | 0.069881 | 0.072159 | 0.070923 | +0.001042 | -0.001236 | 0.069574–0.072211 |
| eer | 0.095276 | 0.097642 | 0.096325 | +0.001049 | -0.001317 | 0.094816–0.097822 |

## Interpretation

Test balanced accuracy was 0.10 percentage points above validation and 0.12 below training. ROC-AUC was within 0.0011 of training. These small gaps suggest little additional overfitting under this sampling design, without establishing optimal fit. The remaining errors could reflect model limitations, sampling or behavioral overlap. There is no clear evidence of severe underfitting. Test performance is consistent with discrimination among unseen participants typing different prompted sentences within one test. It does not establish cross-session reliability or browser equivalence.

The decision trades genuine rejections against false accepts. EER is descriptive, calculated at the interpolated crossing of error curves. Only the original validation-selected decision rule was applied. The experimental 50% genuine prevalence affects precision and average precision. No probability calibration or field reliability is implied.

## Uncertainty and verification

The 95% percentile intervals use 1,000 participant bootstrap draws, seed 42. One shared multiplicity per identity weights that person's genuine attempts. Impostors receive the product of owner and claimant multiplicities. Normalize each class to equal mass. Exact tied scores share a rank block. This handles repeated attempts and reuse of identities across both roles without treating rows as independent. Intervals are approximate, conditional on the frozen model and observed sparse claim graph, and may be conservative. Resampling assumes exchangeable participants and excludes assignment, selection, retraining and session uncertainty.

Seven final-specific tests and 27 earlier non-fitting tests passed. Two older tests requiring fitting were excluded. Independent checks reproduced counts, ROC-AUC, AP and EER. The postflight checked 1,014 comparison Parquet files, the training caches and reports, model binaries and original training/inference modules. [Final metrics](../reports/final_metrics.json) · [Integrity](../reports/evaluation/integrity.json) · [Model card](MODEL_CARD.md) · [Inference guide](INFERENCE_GUIDE.md)

## Figures

- [confusion](../reports/evaluation/confusion.png)
- [normalized](../reports/evaluation/normalized.png)
- [roc](../reports/evaluation/roc.png)
- [pr](../reports/evaluation/pr.png)
- [scores](../reports/evaluation/scores.png)
- [errors](../reports/evaluation/errors.png)
- [generalization](../reports/evaluation/generalization.png)
- [summary](../reports/evaluation/summary.png)
- [threshold](../reports/evaluation/threshold.png)
