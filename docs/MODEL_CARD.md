# Model card · BEHAVIOR X phase6/xgb7

**Use only for consent-based university research and demonstration.** This binary verifier measures consistency between one prompted typing sample and a claimed five-sentence profile. It does not establish identity or provide a secure standalone login.

## Provenance and intended scope

Dhakal, Feit, Kristensson and Oulasvirta, [Observations on Typing from 136 Million Keystrokes](https://doi.org/10.1145/3173574.3174220), CHI 2018. The bundled Aalto readme permits non-commercial research and projects with attribution. The archive contains 168,593 participant logs from an online typing test. See [dataset analysis](DATASET_ANALYSIS.md) and [comparison protocol](COMPARISON_PROTOCOL.md).

| Split | Eligible participants | Comparisons |
|---|---:|---:|
| Training | 117,617 | 2,313,172 |
| Validation | 25,203 | 496,016 |
| Held-out test | 25,215 | 495,636 |

Participant IDs are disjoint. Each eligible probe contributes one genuine claim and one same-partition random impostor claim. The 50% impostor prevalence is experimental. Real-world precision and error costs will differ.

## Representation and model

The first five eligible, temporally separated attempts supply feature medians and median absolute deviations. Subsequent eligible sentences supply probes. Timing v1 measures hold, inter-key intervals, signed flight, overlap, rhythm, speed, pauses and bursts. Robust v1 computes 58 absolute deviations normalized by enrollment dispersion with frozen training floors. Missing values use native tree handling. There are no identity or content predictors.

XGBoost 3.2.0 binary logistic CPU histogram classifier. Depth 7, 160 rounds, learning rate 0.07, 128 bins, row and per-tree column sampling 0.85, minimum child weight 10, L2 3, three threads, seed 42. Validation AUC stopping patience was 15. Best iteration was 159 (zero-based). The validation-selected balanced cutoff is 0.5107298493385315 inclusive. See [parameters](../reports/training/xgb7.json) and [artifact integrity](../reports/evaluation/integrity.json).

## Held-out performance

Accuracy and balanced accuracy 90.59%, precision 88.79%, recall 92.91%, specificity 88.28%, F1 90.80%, ROC-AUC 0.966259, average precision 0.961096 and descriptive EER 9.63%. At the frozen threshold, FAR was 11.72% and FRR 7.09%. See [final evaluation](FINAL_EVALUATION.md) for counts, uncertainty and limitations.

## Restrictions and ethics

No verified session separation, longitudinal stability, device transfer, browser parity, targeted imitation resistance, replay resistance or demographic fairness was established. Different prompted texts do not establish spontaneous free-text performance. The score is uncalibrated. Do not display it as an identity probability, use it for covert monitoring, or deny access based solely on this result. Offer accessible alternatives and a retry or withdrawal path. Motor ability, fatigue, keyboard changes and assistive technology can affect results.

Treat timing traces, profiles and linked scores as sensitive behavioral data. Obtain explicit, revocable consent, limit collection to the challenge, minimize retention, prevent raw event and score logging, protect profiles with access controls and encryption, and support deletion. Keep model and participant data private. Never send research records to clients.
