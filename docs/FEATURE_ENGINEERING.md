# Phase 4 · timing v1

The target is verification of a claimed identity on different prompted text. No classification, pairing, learned transforms or scoring occurs here. See the [feature contract](FEATURE_CONTRACT.md) for all 58 definitions and [training analysis](../reports/feature_analysis/README.md) for feature-level diagnostics.

## Frozen quality rules

The [training audit](../reports/feature_analysis/training_quality.json) covered 1,770,225 attempts. Of these, 776 had internal gaps and 20,401 touched or overlapped the immediately previous section. Only 71 had fewer than 15 events. The audit counted 7,092 zero holds, 5,929 tied presses, 139,094 holds over 1 second, 249,039 press intervals over 2 seconds and 8,282,418 missing letters. No training source press reversals were observed.

Freeze the following ordered rules before production. No validation or test statistics determine thresholds.

1. Reject the whole attempt for broken source adjacency or order. This avoids false transitions, ambiguous bursts and distorted elapsed speeds.
2. Reject a later attempt starting at or before the maximum release of any earlier section, even an excluded one. Earlier sections keep their original times. A long release can conservatively remove multiple later attempts.
3. Require 11 matched presses to provide at least 10 uninterrupted intervals for deciles. This minimum does not guarantee reliable tail estimates.
4. Keep zeros, ties, long holds, negative flights, pauses and missing letters. No clipping. Define pauses at 500 ms as a fixed half-second interruption for rhythm analysis, independent of the Phase 3 two-second diagnostic. Sensitivity remains untested.

## Reproduction

Run from the activated environment in the root. Use one writer. The interruption command intentionally raises after committing one shard. Use fresh isolated output roots to repeat the interruption experiment from scratch.

```sh
python -m ml.features.quality
python -m unittest discover -s tests
python -m ml.features.build pilot
python -m ml.features.build interrupt
python -m ml.features.build resume
python -m ml.features.validate --pilot
caffeinate -i python -m ml.features.build full
caffeinate -i python -m ml.features.validate
python -m ml.features.analyze
```

The pilot uses the first 2,000 training rows in manifest order for engineering checks. Recovery and pilot outputs remain separate. Run full again to resume. The run verifies Phase 3 shard checksums, manifest, run metadata, configuration, extraction code and runtime versions. Per-shard checkpoints are published after all seven files have been atomically replaced. Uncommitted shards regenerate and incompatible checkpoints stop execution. Reruns update timing reports. Local identifiers are sensitive and Git-ignored.

## Storage and joins

Under data/features/timing_v1 each directory contains 169 corresponding Zstandard Parquet files. References are zero-based within the same shard only. Negative references mean absent. The schema.json order is authoritative.

- vectors contains only 58 float64 columns. attempts records every section, its vector reference, reason (0 accepted, 1 gap, 2 overlap, 3 short), original role and two new role columns (0 unused, 1 enrollment, 2 probe).
- manifest contains participant, original split (0 training, 1 validation, 2 test), usable count, profile indexes and statuses. Status 0 is eligible, 1 insufficient attempts, 2 original first attempt unavailable for baseline.
- profiles1 and profiles5 are numeric-only profile matrices with 58 and 116 columns respectively. probes1 and probes5 reference attempt and vector rows without duplicating features. Never stack experiments as independent observations.

## Results

The [pilot](../reports/feature_pilot.json) recovered byte-identical outputs. [Production](../reports/feature_summary.json) processed 2,528,895 attempts. It rejected 1,136 for gaps and 33,800 for overlapping chronology. None were subsequently too short. The 2,493,959 vectors contain 1,933,382 null cells (1.337%). The [audit](../reports/feature_validation.json) checked all files and all role assignments, recomputed all profile components and five core transition/hold measures against source arrays, and compared the complete live vector every 500th eligible row per shard. Synthetic tests also check exact reference calculations. Phase 3 remains unchanged.

Baseline retained 168,272 profiles with 2,324,141 probes. 98 original first attempts were unavailable and 223 additional participants had insufficient usable attempts. Five-attempt enrollment retained 168,035 profiles with 1,652,412 probes. 558 participants lacked six usable attempts.

The 1,745,666 training vectors had no constant columns. Eighteen pairs had absolute Pearson correlation of at least 0.95. Pairwise statistics use observed values only. Plots subsample every 40th training vector per shard and show the central 99% for readability. All training vectors contribute to the numerical analysis. Mean absolute deviation from the five-attempt center was smaller for three than one attempt across all 58 dimensions. This nested comparison shares observations and does not estimate independent repeatability, authentication accuracy or cross-session stability. Timing can still encode prompt difficulty, hardware and typing conditions.
