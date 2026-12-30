# Training comparison analysis

Each delta is the absolute difference in its [timing statistic](../../docs/FEATURE_CONTRACT.md) divided by the greater of the frozen floor and 1.4826 times the enrollment MAD. Floors are in source units. Comparisons are dimensionless. See the [protocol](../../docs/COMPARISON_PROTOCOL.md) for missing measurements.

[Distance distributions](distributions.png) · [Pearson heatmap](correlations.png) · [Numerical results](statistics.json)

All 2,313,172 training rows contributed to observed-value summaries. No constant columns. Correlations use pairwise observed cells. Two pairs exceed absolute r of 0.95. Positive flight maximum tracks maximum signed flight (0.99998). Overlap maximum tracks minimum signed flight (0.98586). Keep the definitions visible for later redundancy checks.

| Feature | Floor | Minimum | Maximum | Missing % | Genuine mean | Impostor mean |
|---|---:|---:|---:|---:|---:|---:|
| delta_hold_mean | 3.100803659 | 0 | 677.222 | 0 | 2.03239 | 5.42987 |
| delta_hold_median | 2.372127502 | 0 | 85.3664 | 0 | 1.63839 | 7.06092 |
| delta_hold_std | 4.548416455 | 8.93713e-07 | 2037.61 | 0 | 4.23796 | 5.945 |
| delta_hold_min | 5.1891 | 0 | 27.9432 | 0 | 1.3856 | 2.27411 |
| delta_hold_max | 31.1346 | 0 | 1694.32 | 0 | 4.36164 | 6.18787 |
| delta_hold_p10 | 2.29803 | 0 | 71.8877 | 0 | 1.5779 | 5.01274 |
| delta_hold_p25 | 2.2239 | 0 | 79.9272 | 0 | 1.61855 | 6.37006 |
| delta_hold_p75 | 2.9652 | 0 | 145.128 | 0 | 1.57298 | 6.29248 |
| delta_hold_p90 | 4.52193 | 0 | 498.681 | 0 | 1.61162 | 4.73385 |
| delta_hold_iqr | 2.59455 | 0 | 166.599 | 0 | 1.53387 | 3.08957 |
| delta_hold_mad | 1.4826 | 0 | 69.8098 | 0 | 1.54731 | 3.23463 |
| delta_hold_cv | 0.03735233904 | 1.85925e-07 | 250.07 | 0 | 2.52617 | 3.86412 |
| delta_hold_rmad | 0.01165805128 | 0 | 75.4843 | 0.000432307 | 1.56613 | 2.69556 |
| delta_iki_mean | 10.84246288 | 0 | 221.158 | 0 | 1.51228 | 5.72089 |
| delta_iki_median | 5.9304 | 0 | 313.807 | 0 | 1.49145 | 6.27431 |
| delta_iki_std | 17.79722502 | 1.34781e-06 | 503.145 | 0 | 1.85935 | 3.90816 |
| delta_iki_min | 5.9304 | 0 | 80.0958 | 0 | 1.46583 | 3.16031 |
| delta_iki_max | 107.4885 | 0 | 461.501 | 0 | 2.05528 | 3.52679 |
| delta_iki_p10 | 4.00302 | 0 | 187.458 | 0 | 1.46621 | 5.75516 |
| delta_iki_p25 | 4.4478 | 0 | 222.132 | 0 | 1.45435 | 6.32948 |
| delta_iki_p75 | 12.046125 | 0 | 211.724 | 0 | 1.49442 | 5.95375 |
| delta_iki_p90 | 28.68831 | 0 | 171.287 | 0 | 1.44758 | 4.88191 |
| delta_iki_iqr | 10.74885 | 0 | 248.143 | 0 | 1.47634 | 4.58188 |
| delta_iki_mad | 4.4478 | 0 | 232.025 | 0 | 1.43856 | 3.9705 |
| delta_iki_cv | 0.05921052326 | 3.44953e-07 | 109.573 | 0 | 1.64508 | 2.19638 |
| delta_iki_rmad | 0.02094229876 | 0 | 38.626 | 8.64614e-05 | 1.41377 | 2.2383 |
| delta_flight_mean | 10.78505616 | 0 | 307.964 | 0 | 1.49163 | 5.47817 |
| delta_flight_median | 7.04235 | 0 | 231.741 | 0 | 1.4514 | 5.55072 |
| delta_flight_std | 16.96440536 | 1.0712e-06 | 437.31 | 0 | 1.8725 | 4.04116 |
| delta_flight_min | 12.6021 | 0 | 3841.9 | 0 | 5.18302 | 6.38951 |
| delta_flight_max | 100.8168 | 0 | 491.436 | 0 | 1.79854 | 3.36438 |
| delta_flight_p10 | 5.26323 | 0 | 215.647 | 0 | 1.52989 | 5.10353 |
| delta_flight_p25 | 5.374425 | 0 | 193.695 | 0 | 1.48749 | 5.93258 |
| delta_flight_p75 | 11.8608 | 0 | 269.269 | 0 | 1.49127 | 5.52478 |
| delta_flight_p90 | 27.57636 | 0 | 174.178 | 0 | 1.44736 | 4.86568 |
| delta_flight_iqr | 11.1195 | 0 | 222.076 | 0 | 1.47632 | 4.18522 |
| delta_flight_mad | 5.1891 | 0 | 200.131 | 0 | 1.42994 | 3.50998 |
| delta_positive_mean | 12.44030833 | 0 | 218.836 | 0.00259384 | 1.46445 | 4.42142 |
| delta_positive_median | 7.04235 | 0 | 211.222 | 0.00259384 | 1.46615 | 4.26604 |
| delta_positive_max | 100.8168 | 0 | 491.436 | 0.00259384 | 1.79855 | 3.36445 |
| delta_overlap_mean | 4.4125 | 0 | 9387.05 | 2.64222 | 2.72449 | 4.9453 |
| delta_overlap_median | 4.81845 | 0 | 8596.54 | 2.64222 | 1.80535 | 3.81617 |
| delta_overlap_max | 12.6021 | 0 | 3841.9 | 2.64222 | 5.31397 | 6.4905 |
| delta_rollover_ratio | 0.02128382353 | 0 | 46.0252 | 0 | 1.39365 | 5.19179 |
| delta_rollover_run_max | 0.7413 | 0 | 55.3082 | 0 | 0.715502 | 1.92582 |
| delta_keys_per_min | 14.82826201 | 0 | 140.679 | 0 | 1.39034 | 5.12373 |
| delta_local_speed_median | 14.10857605 | 0 | 290.939 | 0 | 1.43709 | 5.72351 |
| delta_local_speed_std | 14.20264577 | 1.1201e-07 | 1707.52 | 0 | 2.40466 | 4.53902 |
| delta_speed_change | 0.03130077028 | 0 | 32.1281 | 8.64614e-05 | 1.40257 | 2.2952 |
| delta_iki_rmssd | 24.29440357 | 1.15924e-06 | 515.564 | 0 | 1.77685 | 4.01662 |
| delta_pause_ratio | 0.01512857143 | 0 | 66.1001 | 0 | 1.28985 | 4.12243 |
| delta_pause_mean | 45.9606 | 0 | 1031.14 | 24.9963 | 2.30284 | 3.34083 |
| delta_pause_median | 38.91825 | 0 | 1217.73 | 24.9963 | 2.29634 | 3.18399 |
| delta_pause_max | 104.5233 | 0 | 468.747 | 24.9963 | 2.47652 | 4.09895 |
| delta_within_burst_median | 5.9304 | 0 | 60.1983 | 0.000778152 | 1.40265 | 5.24465 |
| delta_within_burst_std | 5.274532127 | 0 | 38.8692 | 0.000778152 | 1.39592 | 2.17433 |
| delta_burst_median | 2.9652 | 0 | 74.8685 | 0 | 1.32618 | 3.06944 |
| delta_burst_std | 1.396970021 | 0 | 107.363 | 0 | 1.83314 | 2.74376 |

## Training quantiles

| Measurement | Class | P05 | P25 | Median | P75 | P95 |
|---|---|---:|---:|---:|---:|---:|
| flight_median | genuine | 0.0000 | 0.4047 | 0.9636 | 1.9880 | 4.5439 |
| flight_median | impostor | 0.2951 | 1.5738 | 3.5411 | 7.1417 | 17.1724 |
| hold_median | genuine | 0.0000 | 0.3372 | 0.8993 | 2.3186 | 5.9580 |
| hold_median | impostor | 0.3679 | 2.0235 | 4.6372 | 9.9067 | 21.9209 |
| iki_median | genuine | 0.0422 | 0.4292 | 0.9858 | 1.9813 | 4.6371 |
| iki_median | impostor | 0.3372 | 1.7169 | 3.8061 | 7.7566 | 20.2347 |
| keys_per_min | genuine | 0.0817 | 0.4191 | 0.9393 | 1.8282 | 4.2330 |
| keys_per_min | impostor | 0.2969 | 1.5216 | 3.3944 | 6.8781 | 16.1273 |
| median_distance | genuine | 0.4879 | 0.6883 | 0.9134 | 1.2303 | 1.8830 |
| median_distance | impostor | 0.9232 | 1.5183 | 2.2773 | 3.4503 | 6.6054 |
| rollover_ratio | genuine | 0.0610 | 0.4103 | 0.9247 | 1.8218 | 4.3585 |
| rollover_ratio | impostor | 0.2835 | 1.4453 | 3.2627 | 6.8570 | 17.1296 |
