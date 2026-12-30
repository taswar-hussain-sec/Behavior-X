# Phase 6 selection rule · declared before benchmarks

Rank the four full five-sentence 58-feature candidates and their prespecified tuning variants by validation ROC-AUC, highest first. Break ties at six decimal places by lower FRR at FAR ≤ 1%, then higher balanced accuracy, lower EER, lower single-row latency and smaller artifact. Review all operating points. No ablation is eligible to win. No final evaluation data enter development.

Freeze the threshold maximizing validation balanced accuracy for the selected pipeline, breaking ties by lower FAR then higher finite threshold. This follows the project protocol for an academic demo. The 5% and 1% FAR alternatives maximize recall under each empirical cap, preferring lower FAR at equal recall. EER uses linear interpolation of the crossing. Report the closest achievable ROC point separately. Accept scores greater than or equal to the threshold. Higher scores indicate stronger matches. Scores are not calibrated identity probabilities.

Search after the baselines is limited to logistic missing indicators versus none and a second XGBoost depth/learning-rate setting. Use the full separate validation partition for XGBoost AUC stopping. Disable internal histogram boosting stopping. Pilots are resource checks only.

## Locked result

Depth-7 XGBoost won with validation ROC-AUC 0.965576 versus 0.965189 at depth 5. Both used all 160 rounds with best zero-based iteration 159. The cap was reached before patience was exhausted. The narrow advantage has no established statistical significance. Depth 5 had a slightly lower false rejection rate at the strict operating point. The primary ranking rule still selects depth 7.

The [frozen artifact](../models/phase6/selected.joblib) accepts scores ≥ 0.5107298493385315 for the academic website demonstration and final evaluation. Its SHA-256 is `b72ae13cf81e1aefe06ce5d80bd1bc56a891e4f15f6bde02785565bdbb6923df`. Only load trusted local joblib artifacts with the recorded versions. Use the exact stored threshold, including its full precision.

At this validation point balanced accuracy was 90.49%, FAR 11.81% and FRR 7.22%. Tightening the empirical FAR limit to 5% cost 21.26% FRR and tightening it to 1% cost 53.49% FRR. This is a research demonstration. These error rates do not support stand-alone access control. No test result is available.

The five-attempt absolute logistic baseline exceeded matched robust logistic ROC-AUC by 0.00450. This finding is specific to the linear ablation. No nonlinear comparison on the absolute representation was performed. No redundant feature was permanently removed. See [all operating points](../reports/validation/README.md), [importance estimates](../reports/validation/importance.json), and the [validation audit](../reports/validation/audit.json).

## Phase 7 procedure after separate authorization

Verify the recorded bundle hash and feature schema before loading. Lock the scoring code, acceptance convention and comparison assignments. Use a dedicated one-shot evaluation reader for the reserved 495,636 comparisons. Do not change the development allowlist. Apply the frozen model once without refitting, recalibration or threshold selection. Report confusion counts, accuracy, balanced accuracy, FAR, FRR, specificity, precision, recall, F1, ROC-AUC, average precision and descriptive EER. Report secondary validation-frozen thresholds separately if prespecified. Do not replace the primary point with a test crossing. Quantify uncertainty accounting for repeated owners and claimed profiles, for example by resampling participant IDs with both identities represented in impostor weights. Report the balanced prevalence, random impostors and single-test prompted-text limits. No claim of cross-session stability or real browser performance follows.
