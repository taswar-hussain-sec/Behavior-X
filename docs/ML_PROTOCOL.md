# Proposed ML protocol

## Units and feasibility

A keystroke event is one recorded keyboard action as defined by the source. A typing sample is a bounded sequence of events from one participant. A verification comparison pairs an enrolled profile with one probe sample and a genuine or impostor label. Report counts for each unit separately, including unique participants.

After approval and download completion, inspect a limited subset for record layout, encoding, identifiers, timestamp units, event ordering, duplicates, missing values and natural sample boundaries. Document eligibility rules and minimum sample lengths before modeling. If independent samples or reliable participant identifiers cannot be established, pause and revise the design. Only evaluate cross-session verification if distinct sessions are verifiable and enrollment and probes come from different sessions.

## Reproducible preparation

Stream batches using ml/config.py. Monitor aggregate worker memory and shrink batches or reduce concurrency before exceeding the budget. Carry incomplete samples across batch boundaries. Write temporary Parquet shards, validate counts and checksums, then atomically publish each shard. Checkpoint input identity, schema and configuration versions, completed shard IDs and safe restart boundaries. On restart verify completed shards, reject incompatible checkpoints and replay unfinished work idempotently.

## Unseen-user design

1. Remove duplicates and resolve ambiguous ownership. Seed a participant shuffle over stable sorted IDs. Propose 70% training, 15% validation and 15% test. Save the assignment and assert zero participant overlap before creating pairs.
2. Within each partition, reserve distinct whole samples for enrollment and probes. Prefer earlier enrollment when chronology is reliable. Never split overlapping windows across roles. Assert disjoint source event and sample IDs. Build each profile from its enrollment samples alone.
3. Pair each probe with its own profile for a genuine comparison and a seeded selection of other participants' profiles in the same partition for impostor comparisons. Fix the impostor count per probe before experiments, avoid duplicate pairs and record class prevalence. Keep comparisons identical across candidates.
4. Exclude participant IDs, filenames and direct identifiers from predictors. Audit prompt, device and sample length effects where available. Match prompt conditions across genuine and impostor pairs where feasible and disclose confounding.

## Candidates and selection

If supported, derive robust summaries of key hold durations and inter-key intervals. Compare probe and profile summaries using absolute differences. Fit imputation, clipping parameters, scaling and feature selection only on training data. Start with logistic regression and compare a tree-based candidate. Higher scores indicate stronger genuine matches.

Use validation ROC-AUC for model selection and maximize validation balanced accuracy for the operating threshold, breaking threshold ties toward lower FAR. Record seeds, package versions, comparison policy and configuration. Freeze preprocessing, model and threshold before one final test evaluation.

## Reporting

Accept scores at or above the frozen threshold. Genuine is positive. Report confusion counts and the following measures.

- FAR is accepted impostors divided by all impostor attempts. FRR is rejected genuine attempts divided by all genuine attempts.
- Precision is genuine accepts divided by all accepts. Recall is the genuine acceptance rate. F1-score is their harmonic mean. Balanced accuracy averages recall and the impostor rejection rate.
- ROC-AUC summarizes discrimination across thresholds. Estimate EER by interpolating the crossing of FAR and FRR on a threshold sweep. The test crossing is descriptive only. Keep the deployed threshold fixed.

Flag undefined metrics and report exclusions, sample support and class mix. Comparisons sharing participants are dependent. For uncertainty, resample participants and account for both identities in impostor pairs. Limit conclusions to observed collection conditions.

## Phase 4 frozen representation

[Timing v1](FEATURE_ENGINEERING.md) preserves all Phase 3 splits. The baseline requires the original first section to pass quality checks and at least one later valid probe. The five-sentence experiment requires six valid attempts. Use the earliest five accepted whole sections for the profile and all later accepted sections exclusively as probes. Reject overlapping later sections before assigning roles. Profiles and probes never share an attempt within an experiment. Compare protocols later on common participants and common probe positions to avoid cohort and sample-count confounding. Never combine role assignments across experiments. No pairs or learned transformations exist yet.

## Phase 5 frozen assignments

Use the [v1 comparison protocol](COMPARISON_PROTOCOL.md) and stored assignments for all models. Every probe has one genuine and one same-partition random impostor claim. The common flag identifies matched baseline comparisons. Fit future transformations on training only. Keep identifiers and audit metadata outside predictors. Reserve test rows for the final locked evaluation. Balanced prevalence and repeated profile use must be reported.
