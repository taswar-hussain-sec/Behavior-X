# Timing v1 · browser and offline contract

Use `ml.features.timing.live(down, up, gap=False)` for one consented challenge. It returns the same ordered float64 vector used offline. Only those 58 values are candidate sentence inputs. Never concatenate indexes, participant information, keycodes, dates, quality flags or role labels. Replace undefined values with explicit null for JSON and Parquet. Preserve their position. No imputation has been fitted.

## Capture

- During an explicit challenge use a single monotonic millisecond clock. Round timestamps to nearest milliseconds consistently at capture for parity. Pair by physical code and location in memory. Preserve keydown order for ties even if releases arrive in reverse order.
- Count physical key acts including modifiers and Backspace. Ignore repeat keydowns while a key is held. Preserve overlaps and corrections. Never reconstruct text. Keep the submit action outside the timed challenge and wait for releases before accepting.
- Restart on unpaired release, duplicate nonrepeat down, missing keyup, focus loss, visibility change, composition, paste, cancel or interruption. Clear pending state. Do not bridge segments. Reject attempts with fewer than 11 matched presses, invalid chronology or incomplete pairs. Uninterrupted pauses are retained.
- Pass only aligned press and release times to Python. Shift both arrays by a common origin if needed. Never expose key identifiers in model inputs. Source modifier, auto-repeat, device and clock policies are incompletely documented. Validate parity experimentally before deploying.

## Definitions

For N ordered pairs with press d and release u, H = u − d, I = d[next] − d, F = d[next] − u. All are in milliseconds. S = 60,000 / I for strictly positive I. Speed changes use only originally adjacent positive intervals. A burst consists of keys between pauses, including singleton bursts. I ≥ 500 ends a burst. A negative F is rollover, and its magnitude is overlap duration. No separate negative-flight ratio is needed.

Mean is arithmetic, std is population standard deviation, pXX is a linearly interpolated quantile at (N−1) × XX/100 within the respective set. Median is p50. IQR = p75 − p25. MAD = median absolute deviation about the median without scaling. RMAD divides MAD by the median. A singleton has zero dispersion. Empty conditional subsets are null. The core H, I and F sets are nonempty for all eligible attempts. Ranges are mathematical bounds, not clipping thresholds. Every row uses the capture rules above.

| Feature | Formula | Unit | Range | Null when |
|---|---|---|---|---|
| `hold_mean` | mean of H | ms | >= 0 | empty subset |
| `hold_median` | median of H | ms | >= 0 | empty subset |
| `hold_std` | std of H | ms | >= 0 | empty subset |
| `hold_min` | min of H | ms | >= 0 | empty subset |
| `hold_max` | max of H | ms | >= 0 | empty subset |
| `hold_p10` | p10 of H | ms | >= 0 | empty subset |
| `hold_p25` | p25 of H | ms | >= 0 | empty subset |
| `hold_p75` | p75 of H | ms | >= 0 | empty subset |
| `hold_p90` | p90 of H | ms | >= 0 | empty subset |
| `hold_iqr` | iqr of H | ms | >= 0 | empty subset |
| `hold_mad` | mad of H | ms | >= 0 | empty subset |
| `hold_cv` | std / mean of H | ratio | >= 0 | zero mean |
| `hold_rmad` | MAD / median of H | ratio | >= 0 | zero median |
| `iki_mean` | mean of I | ms | >= 0 | empty subset |
| `iki_median` | median of I | ms | >= 0 | empty subset |
| `iki_std` | std of I | ms | >= 0 | empty subset |
| `iki_min` | min of I | ms | >= 0 | empty subset |
| `iki_max` | max of I | ms | >= 0 | empty subset |
| `iki_p10` | p10 of I | ms | >= 0 | empty subset |
| `iki_p25` | p25 of I | ms | >= 0 | empty subset |
| `iki_p75` | p75 of I | ms | >= 0 | empty subset |
| `iki_p90` | p90 of I | ms | >= 0 | empty subset |
| `iki_iqr` | iqr of I | ms | >= 0 | empty subset |
| `iki_mad` | mad of I | ms | >= 0 | empty subset |
| `iki_cv` | std / mean of I | ratio | >= 0 | zero mean |
| `iki_rmad` | MAD / median of I | ratio | >= 0 | zero median |
| `flight_mean` | mean of F | ms | real | empty subset |
| `flight_median` | median of F | ms | real | empty subset |
| `flight_std` | std of F | ms | >= 0 | empty subset |
| `flight_min` | min of F | ms | real | empty subset |
| `flight_max` | max of F | ms | real | empty subset |
| `flight_p10` | p10 of F | ms | real | empty subset |
| `flight_p25` | p25 of F | ms | real | empty subset |
| `flight_p75` | p75 of F | ms | real | empty subset |
| `flight_p90` | p90 of F | ms | real | empty subset |
| `flight_iqr` | iqr of F | ms | >= 0 | empty subset |
| `flight_mad` | mad of F | ms | >= 0 | empty subset |
| `positive_mean` | mean of F where F > 0 | ms | > 0 | empty subset |
| `positive_median` | median of F where F > 0 | ms | > 0 | empty subset |
| `positive_max` | max of F where F > 0 | ms | > 0 | empty subset |
| `overlap_mean` | mean of −F where F < 0 | ms | > 0 | empty subset |
| `overlap_median` | median of −F where F < 0 | ms | > 0 | empty subset |
| `overlap_max` | max of −F where F < 0 | ms | > 0 | empty subset |
| `rollover_ratio` | count(F < 0) / (N − 1) | ratio | [0,1] | never |
| `rollover_run_max` | longest consecutive F < 0 run, zero when absent | transitions | >= 0 | never |
| `keys_per_min` | 60000 N / (latest release − first press) | keys/min | >= 0 | zero duration |
| `local_speed_median` | median S | keys/min | >= 0 | no positive intervals |
| `local_speed_std` | std S | keys/min | >= 0 | no positive intervals |
| `speed_change` | median absolute successive S change / preceding S (ratio per step) | ratio | >= 0 | no adjacent positive intervals |
| `iki_rmssd` | root mean square successive difference of I | ms | >= 0 | empty subset |
| `pause_ratio` | count(I ≥ 500) / (N − 1) | ratio | [0,1] | never |
| `pause_mean` | mean of I ≥ 500 | ms | ≥ 500 | empty subset |
| `pause_median` | median of I ≥ 500 | ms | ≥ 500 | empty subset |
| `pause_max` | max of I ≥ 500 | ms | ≥ 500 | empty subset |
| `within_burst_median` | median of I < 500 | ms | [0,500) | empty subset |
| `within_burst_std` | std of I < 500 | ms | [0,500) | empty subset |
| `burst_median` | median burst length | keys | >= 1 | never |
| `burst_std` | std burst length | keys | >= 0 | never |

## Profile dimensions

Baseline v1 uses one sentence unchanged. Five-sentence v1 concatenates 58 componentwise medians (center_ prefix) and 58 componentwise MADs (mad_ prefix), in the order above. Ignore nulls when computing a center. With no measurements the center is null. With fewer than two the MAD is null. MAD is nonnegative in the original unit. Keep profiles and probes logically separate.

