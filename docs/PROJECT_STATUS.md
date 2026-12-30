# Project status

## Foundation · complete

- [x] Inspect existing directories and dependency pins without accessing the download.
- [x] Add Git exclusions, project guidance, documentation and Python package markers.
- [x] Centralize paths, resource budgets and seed. Add and run the environment verifier.
- [x] Draft the unseen-user verification protocol.

The initial check passed on Python 3.11.18, Darwin ARM64, 16 GiB RAM and 129 matching dependency pins. Free disk space was 90.4 GiB at that check.

## Pending work in order

- [x] Complete approved archive checks, schema inspection, sampled EDA and resource benchmark.
- [x] Complete pilot, interruption recovery, full conversion and participant split audit.
- [x] Review timing flags and construct sentence features and enrollment profiles.
- [x] Design and validate verification comparisons.
- [x] Train baselines, validate candidates and freeze the selected pipeline and threshold.
- [x] Perform final held-out evaluation and document limitations.
- [x] Implement and verify the local FastAPI backend.
- [x] Implement and test the local browser interface.

## Phase 2 · complete

All 168,597 archive entries passed CRC. The seed-42 sample of 1,000 participant files yielded 730,895 usable events in 15,000 attempts. See [dataset analysis](DATASET_ANALYSIS.md) and [aggregate results](../reports/dataset_inspection.json). No cross-session evidence was found.

## Phase 3 · complete

[Preprocessing and validation](PREPROCESSING.md) passed for 168,593 files and 123,106,708 accepted events. All 169 event shards were checked against source. Ten automated tests passed. No comparisons, model training or application work has begun. Keep test participants reserved for final evaluation.

## Phase 4 · complete

[Timing v1](FEATURE_ENGINEERING.md) completed across 169 shards with 2,493,959 vectors and 168,035 five-attempt profiles. Independent audit passed, as did 17 automated tests. See the [contract](FEATURE_CONTRACT.md) and [training analysis](../reports/feature_analysis/README.md). At Phase 4 completion no comparison pairs had been built.

## Phase 5 · complete

[Comparison generation](COMPARISON_PROTOCOL.md) produced 3,304,824 balanced records across three fixed partitions. Source and assignment replay checks passed, as did 23 automated tests. [Training-only descriptive analysis](../reports/comparison_analysis/README.md) is complete. Training was pending at the end of Phase 5.

## Phase 6 · complete

Four primary families, two tuning variants and four controlled studies completed. [Selected depth-7 XGBoost](MODEL_SELECTION.md) is frozen for the academic demo and future evaluation. Validation ROC-AUC was 0.965576. See the [training protocol](MODEL_TRAINING.md) and [validation tables](../reports/validation/README.md). The test partition was reserved through Phase 6. No API or website development has begun.

## Phase 7 · complete

[Final evaluation](FINAL_EVALUATION.md) completed once on 495,636 comparisons. The model and threshold are locked. Use sealed scores for further reporting. This held-out partition has now been evaluated and must not be reused for model selection. See the [model card](MODEL_CARD.md) and [future interface](INFERENCE_GUIDE.md). No application development has begun.

## Phase 8 · approved

The [local backend](BACKEND.md) integrates the unchanged Phase 6 verifier. Twelve backend tests and a 30-request real loopback workflow passed with disposable databases. Real browser parity is unverified. [Frontend contract](FRONTEND_INTEGRATION.md) is implemented in Phase 9. No final test rows were read or scored.

## Phase 9 · complete

The [React workspace](FRONTEND.md) integrates operator access, enrollment, verification, comparison analytics, research results, history and profile management. The existing API, inference pipeline, threshold and evaluation artifacts are unchanged.

The environment check, 12 backend tests, 11 Vitest tests, TypeScript, Prettier and the Vite production build passed. One Chrome workflow used temporary SQLite storage and the real model. It exercised interrupted attempts, five confirmed sentences, score and decision display, analytics, history filtering, responsive layouts, deletion and logout. No browser errors were observed in the passing run. Human typing performance remains unmeasured. Await review before further development.

## Phase 10 · awaiting review

The presentation redesign introduces horizontal navigation, Live Lab with separate enrollment and verification routes, a timing preview, and updated research, analytics, history, profiles, access and overview screens. See the [workspace guide](FRONTEND.md). The frozen model, API contracts, capture semantics and storage remain unchanged.

The environment check, 12 frontend tests, 12 backend tests, TypeScript and production build passed. One isolated Chrome integration scenario exercised the full workflow and checked page widths at 1440, 1280, 1024, 768 and 390 pixels. Synthetic browser input verifies integration only. Live human performance remains unmeasured.

## Phase 11 · awaiting review

[Security v1](BACKEND.md#live-operating-policies) defaults to the Phase 6 far5 cutoff for new sessions. Operators can select Balanced v1 with fresh key confirmation. Each verification challenge locks its policy, version and threshold. History preserves prior decisions. The original final benchmark applies only to Balanced.

All 15 backend and 14 frontend tests passed, along with 30 isolated HTTP requests, the TypeScript production build and a Chrome workflow showing both outcomes with disposable data. The model SHA-256 matched the pinned fingerprint. No independent evaluation or live human error rate was measured.

## Phase 13 · publication review

The [portfolio README](../README.md) links the aggregate reports and eight [Playwright screenshots](screenshots/) captured with temporary storage and synthetic typing. The private selected bundle remains excluded pending explicit redistribution permission. No model or policy changes were made.

The offline feature builder now distinguishes the enrollment mask from the aggregation module. Build and audit commands check the shard inventory at execution so unit tests can import the code without research data. These source changes affect fingerprints. Preserve existing checkpoints and use fresh outputs for future independent reproduction.

Environment verification, 51 local Python tests, 14 frontend tests, production build and the isolated Chrome workflow passed. Full discovery included a check against cached final predictions and participant identifiers. No new inference on the held-out partition was performed. Use the scoped README commands for publication checks.
