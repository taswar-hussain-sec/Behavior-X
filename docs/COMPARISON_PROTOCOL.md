# Phase 5 · five-sentence verification v1

## Assignment design

One probe is one eligible sentence held out from its owner's first five eligible attempts. Each probe generates one positive claim against its owner (label 1) and one negative claim against a different eligible profile (label 0). Claimed identity means the owner of the enrollment profile. Partition membership is inherited from Phase 4. No identity is sampled outside its partition.

Within each partition, order profiles by the source manifest. Repeat a seeded permutation of eligible profiles to the number of probes, truncate and shuffle. For each self-match swap claims with a randomly chosen position where both resulting claims differ from their respective owners. This preserves counts within one of each other. NumPy default_rng uses [42, partition index] with train, validation and test indexed 0–2. This is constrained random sampling without behavioral, demographic or label-driven difficulty selection. Assignments are dependent, and reuse of an owner/claim combination across distinct probe attempts is allowed.

Shuffle both classes together per source shard with [42, partition index, shard index, 17]. Both classes pass through the identical feature computation. Keep these assignments frozen for every subsequent model. The balanced prevalence is experimental. It cannot establish real-world predictive values. Account for shared probes and reused profiles in uncertainty estimates.

## Predictive contract

Use only the 58 ordered float64 delta columns in the feature files. See [all columns, fitted floors, ranges and missing rates](../reports/comparison_analysis/README.md) and [source timing definitions](FEATURE_CONTRACT.md). The separate 116-element profile consists of 58 centers followed by 58 MADs in source feature order.

For feature j, x is the probe statistic, m is the enrollment median and d is the median absolute deviation across enrollment sentences. Each training profile contributes at most once to each floor. Ignore nulls in the training distribution. Use linear quartiles.

- A = 0.5 × 1.4826 × median of strictly positive training d values, or zero if none are positive.
- B = 0.1 × IQR of training m values / 1.349.
- f = max(A,B). Fail if nonpositive or nonfinite. Reuse this ordered vector unchanged for held-out data and future inference.
- delta = |x − m| / max(1.4826 d, f). Use f if d is absent or zero. A missing x or m, including both missing, gives null. Negative MADs and infinities fail.

Factors 1.4826 and 1.349 express MAD and IQR on approximate normal standard deviation scales. The fixed half-typical variability and tenth-population spread are regularization choices, not tuned optima. They prevent small five-sample scales from exploding while preserving personalization. Units cancel. Signed measurements need no division by a signed center. No clipping or model-specific imputation was applied.

For later ablations the same kernel supports absolute differences in source units and symmetric relative differences 2|x − m| / (|x| + |m| + f), including zero centers. Separate optional missing masks distinguish absent probe and absent center. Neither masks nor alternate distances are stored as additional predictors. Use the median of observed deltas only for descriptive analysis. Missing comparisons remain Parquet nulls, loaded as NaN for supported estimators. Fit any required imputer and missingness encoding on training only inside the future model pipeline.

For live use call ml.comparisons.distance.compare with one 58-vector, a matching 116-vector and the frozen schema floors. No identifiers or labels enter this function.

## Controlled baseline

The audit common field is true for both rows of a probe only if the probe is a one-sentence verification attempt and both claimed profiles are also eligible in that protocol. Freeze this subset and use the same two claims and probe for both experiments. Look up Phase 4 profiles1 via the participant manifest, retaining the same vector references. For an enrollment-size-only experiment apply the same population floors to both protocols with MAD omitted in both, or compare absolute differences. Evaluate five-sentence personalization separately. No baseline comparisons were duplicated.

| Partition | Common probe owners | Common probes | Common comparisons |
|---|---:|---:|---:|
| Training | 117,561 | 1,155,558 | 2,311,116 |
| Validation | 25,187 | 247,708 | 495,416 |
| Test | 25,190 | 247,357 | 494,714 |

## Local storage and recovery

Under data/comparisons/v1 each partition has 169 features and 169 audit files. Join only identical partition, filename and row offsets. The audit stores comparison_id, actual and claimed IDs, attempt and vector offsets in that Phase 4 shard, common and label. Look up claimed profiles across the partition by participant ID. Never use audit fields, shard paths, row numbers or index columns as model inputs. Keep all participant-derived artifacts local. schema.json records the source and build fingerprints, feature order and floors.

Run from the root in the existing environment. Pilot and recovery are separate. The interruption command deliberately raises after committing the first shard.

```sh
python -m unittest discover -s tests
python -m ml.comparisons.build pilot
python -m ml.comparisons.build interrupt
python -m ml.comparisons.build resume
python -m ml.comparisons.validate --pilot
caffeinate -i python -m ml.comparisons.build full
caffeinate -i python -m ml.comparisons.validate
python -m ml.comparisons.analyze
```

One writer at a time. Reissue full to resume. An existing checkpoint requires matching schema, configuration, source and output hashes. A partial pair of files without a committed checkpoint is regenerated through atomic renames. A completed rerun replaces the timing report. Processing holds a partition profile matrix and assignment indexes plus one source shard, computing at most 10,000 comparisons per kernel batch. Peak RSS and disk reserve are checked after each shard. No Cartesian product is materialized.

## Audit and interpretation

[Validation](../reports/comparison_validation.json) checked source hashes against Phase 4 checkpoints before and after generation, replayed assignments, checked complete class and probe coverage, role separation, uniqueness and same-partition ownership, and independently recalculated all feature values and null locations. The [pilot](../reports/comparison_pilot.json) used training participants from the first three source shards. Its recovered output matched byte for byte.

[Production](../reports/comparison_summary.json) yielded 3,304,824 comparisons without additional probe exclusions. [Training analysis](../reports/comparison_analysis/statistics.json) uses all 2,313,172 training rows. Random impostors may be easier than targeted attackers. Different prompted texts, shared hardware and within-test conditions limit generalization. No cross-session, browser, security or classifier performance claims follow from these distributions.
