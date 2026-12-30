# Training v1

Pilot runs use 120,000 random training rows without replacement, seed 42, for timing and memory only. No pilot scores enter selection. Fit times extrapolated linearly to 2,313,172 rows are 9.38 s logistic, 27.51 s histogram boosting, 23.40 s XGBoost and 61.93 s forest. These estimates exclude full validation and may underestimate sorting and histogram cost. Training float32 input is 512 MiB and validation is 110 MiB. Planning estimates including working copies and runtime overhead are 2–3 GiB for logistic (float64 solver copy), 2–3.5 GiB for histogram boosting, 1.5–3 GiB for quantile XGBoost and 1–2.5 GiB for two threaded bounded forests. Use isolated processes, 100 ms RSS sampling including children, stop with 100 MiB headroom. CPU is process-tree CPU time over elapsed time, 100% per core.

## Input and execution

The development loader explicitly permits only train and validation. It checks each comparison shard against its Phase 5 checksum, requires the ordered 58-column allowlist and matches separate audit labels to identity equality. It verifies class counts, nonnegative finite observed values, null counts, ranges and participant disjointness. Only float32 comparison predictors and uint8 labels enter local copy-on-write NumPy maps. Missing observations retain NaN. [Input hashes and ranges](../reports/training/inputs.json) contain no row-level data.

From the repository root activate .venv. Run the following only to reproduce the experiment in a fresh output location. Preserve frozen reports and models before a deliberate rerun. The monitor needs macOS permission to enumerate worker processes. Run one experiment at a time.

```sh
python -m scripts.verify_environment
python -m ml.training.data
caffeinate -i python -m ml.training.monitor pilot lr hist xgb forest
caffeinate -i python -m ml.training.monitor fit lr hist xgb forest lr_ind xgb7
caffeinate -i python -m ml.training.monitor experiment prepare_ablation lr_one lr_five lr_matched lr_drop
python -m ml.training.select
python -m ml.training.report
OMP_NUM_THREADS=3 python -m ml.training.plots
python -m unittest discover -s tests
```

After interruption reissue the monitor with only unfinished names. Completed experiments have a model, score cache, metric report and resource report. The primary suite helper checks model and input report hashes before skipping completed runs. Source matrices and fitted artifacts remain local and ignored. Each experiment gets its own Python process. The monitor totals simultaneous worker and descendant RSS, measures CPU and releases the process before advancing. RSS is sampled and may miss brief peaks. No final evaluation matrices are read. Development partitions contain balanced labels and repeated probes and participants, so rows are dependent.

## Fitting

- lr uses L2 logistic regression with C=1, L-BFGS, tolerance 1e-6 and at most 350 iterations. Compute training column medians, impute, log1p, then standardize with training statistics. lr_ind appends missing indicators for columns with training nulls before scaling. Both keep the original 58 measurements.
- hist uses 100 iterations, 31 leaves, 60 observations per leaf minimum, learning rate 0.09, L2 penalty 2 and 128 bins. Internal row-split stopping is off.
- xgb and xgb7 use CPU hist, depth 5 and 7 respectively, rates 0.10 and 0.07, 128 bins, 160 rounds maximum, minimum child weight 10, row and column sampling 0.85, L2 3 and three threads. Stop after 15 rounds without improvement in participant-disjoint validation AUC. Resource pilots disable stopping. best_iteration is zero-based.
- forest uses 48 bootstrap trees, max depth 14, minimum leaf 32, sqrt feature sampling and 25% bootstrap draws per tree from the full training population. Two workers. The initial read-only mapping failed the estimator's writable-buffer check. Copy-on-write maps fixed this without modifying source data.
- Trees use native missing-value handling verified in the pilot and development runs. Seed 42 throughout. Full effective defaults and versions are recorded in each run JSON. The optional MLP was omitted to keep the search bounded.

## Matched studies

Only training and validation audit rows marked common are used for lr_one, lr_five and lr_matched. Select the corresponding Phase 4 profile and vector offsets with projected reads. Verify that recomputed normalized comparisons reproduce stored values. The first two use absolute differences, isolating the effect of the enrollment center. The third uses personalized robust normalization with the five-attempt profile. lr_drop removes delta_positive_max and delta_overlap_max from the full normalized population, retaining the related signed-flight extrema. Compare with lr. Each study refits the same logistic pipeline on its own training representation. None may replace the primary winner.

## Interpretation

Training scores are in-sample and reported at the validation-selected threshold. ROC-AUC and average precision summarize rankings. Confusion matrices use actual rows and predicted columns in impostor, genuine order. EER is interpolated, whereas the EER operating point is an observed score. All performance numbers are development estimates. Validation was reused for model selection and early stopping. No calibration or deployment prevalence adjustment is implied. Feature importance is mean decrease in validation ROC-AUC after three independent permutations per predictor on 20,000 seeded validation rows. Correlation can mask or redistribute importance. These are associations, not causal effects.

## Using the selected pipeline

The bundle includes the estimator, fitted preprocessing object, full comparison column order, scale floors, protocol versions, threshold, validation report, runtime versions and input hashes. The package code is required, but no dataset is needed. Keep model files private. The [full results](../reports/model_comparison.json) include parameters and resource measurements. Run `python -m ml.training.audit` after training to recheck source hashes and all scored operating points.

```python
from ml.config import MODELS
from ml.inference.verify import load, verify

bundle = load(MODELS / "phase6" / "selected.joblib")
scores, accepted = verify(bundle, probe_vector, enrollment_profile)
```

Pass a 58-element ordered timing vector and a corresponding 116-element center/MAD profile, or aligned batches. The caller must enforce the timing contract and consent. The live check rebuilt comparisons from 128 validation probe/profile combinations and checked single and batch scoring. All validation scores were also compared after serialization.

The Phase 4 store physically groups all partitions in the same Parquet shards. For the controlled studies, only manifest metadata and projected training/validation profile and probe rows enter the calculations. The Phase 5 test comparison directory was never opened.
