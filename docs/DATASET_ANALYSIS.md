# BEHAVIOR X · Phase 2 dataset analysis

**Recommendation** — Study unseen participants using different prompted sentences from the same typing test. There is no evidence here for cross-session authentication or repeated fixed-phrase verification.

## Reproduction and scope

From the root run `.venv/bin/python -m ml.preprocessing.inspect_dataset`. This replaces the [aggregate report](../reports/dataset_inspection.json) and [six charts](../reports/eda/). It streams ZIP members without extraction. SHA-256 and CRC cover the full archive. Metadata alignment covers all metadata IDs. All event statistics below describe only a seed-42 sample drawn without replacement from numerically sorted filename IDs using Python 3.11 random.Random. No raw text, participant-level features or comparison scores are exported.

## Full archive

| Measure | Result |
|---|---:|
| ZIP including overhead | 1,572,785,433 bytes (1.465 GiB) |
| Compressed member payload | 1,541,163,471 bytes |
| Expanded | 18,854,241,824 bytes (17.559 GiB) |
| Members read to EOF | 168,597 |
| CRC or read failures | 0 |
| Distinct participant filenames | 168,593 |
| Unique metadata IDs | 168,594 |

SHA-256 `5fb217e0e1273017a6789c5c7ebcc00eed624f2f6426c284da2077a88e270420`. This is a local reproducibility fingerprint. No external reference hash was supplied.

The directory entries are `Keystrokes/` and `Keystrokes/files/`. The latter holds `<number>_keystrokes.txt`, `metadata_participants.txt` and `readme.txt`. Every participant filename has metadata. One metadata ID lacks a log. No duplicate IDs or row-width errors were found in metadata. Use the log inventory as the sampling frame.

### Collection and terms

The bundled readme describes an online typing speed test with 15 presented sentences per participant. It permits non-commercial research or project use with attribution. Cite Vivek Dhakal, Anna Maria Feit, Per Ola Kristensson and Antti Oulasvirta, [Observations on Typing from 136 Million Keystrokes](https://doi.org/10.1145/3173574.3174220), CHI 2018. The license appears in the readme itself. Keep raw material local.

## Schema

Both tables are tab-delimited text. Types below are analytical interpretations validated against the sample. One event row pairs keydown and keyup. A section is a sentence presentation. A comparison would require a profile and probe and has yet to be constructed.

| Actual event column | Type | Meaning |
|---|---|---|
| PARTICIPANT_ID | int64 | Participant, checked against filename |
| TEST_SECTION_ID | int64 | Presented sentence attempt, group within participant |
| SENTENCE | text | Presented prompt |
| USER_INPUT | text | Submitted text at Enter or Next |
| KEYSTROKE_ID | int64 | Keypress identifier |
| PRESS_TIME | int64 | Keydown timestamp in milliseconds |
| RELEASE_TIME | int64 | Keyup timestamp in milliseconds |
| LETTER | text, nullable | Logged letter, sometimes unavailable |
| KEYCODE | int64 | JavaScript keycode |

Timestamp origin is unnecessary for durations. No session field exists in either header. Do not interpret a section ID as a session or shared prompt identity.

Metadata contains PARTICIPANT_ID, AGE, GENDER, HAS_TAKEN_TYPING_COURSE, COUNTRY, LAYOUT, NATIVE_LANGUAGE, FINGERS, TIME_SPENT_TYPING, KEYBOARD_TYPE, ERROR_RATE, AVG_WPM_15, AVG_IKI, ECPC, KSPC and ROR. The readme calls LAYOUT and ERROR_RATE by longer names and lists AVG_KEYPRESS, absent from the actual header. Only IDs and row widths were validated in metadata. Demographic and whole-test aggregates are excluded from predictors.

## Sample measurements

1,000 nonempty participant logs contained 730,911 candidate records. After structural and timing checks, 730,895 events remained across 15,000 attempts. Summary statistics use population standard deviation and linear percentiles. P01, P25 and P75 are also in the JSON.

| Unit | Min | P05 | Median | Mean | SD | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Attempts/person | 15 | 15 | 15 | 15 | 0 | 15 | 15 | 15 |
| Events/person | 507 | 605.90 | 723 | 730.90 | 87.25 | 879.05 | 997.25 | 1,153 |
| Events/attempt | 14 | 22 | 47 | 48.73 | 18.50 | 80 | 96 | 157 |
| Prompt characters | 15 | 19 | 40 | 41.44 | 14.79 | 66 | 69 | 70 |
| Keys/minute | 27.50 | 127.98 | 287.59 | 304.46 | 126.32 | 535.46 | 644.46 | 891.61 |
| Hold ms | 0 | 58 | 105 | 121.09 | 300.76 | 192 | 360 | 48,946 |
| Press interval ms | 0 | 69 | 168 | 246.93 | 344.33 | 700 | 1,302.06 | 44,266 |
| Flight ms | −37,679 | −68 | 64 | 125.37 | 325.07 | 576 | 1,150 | 40,424 |

Keys/minute uses event count divided by elapsed minutes from first press through latest release per attempt. It includes nonprinting events and differs from submitted-text WPM. Prompt length counts decoded characters with replacement for invalid UTF-8.

## Quality checks and limitations

- Four ten-field rows were excluded. Seven additional rows failed numeric timestamp parsing and five had release before press. No filename ownership discrepancies, exact duplicate rows or repeated key IDs were found within sampled files.
- Of 730,907 nine-field rows, 66,530 (9.10%) lacked LETTER. Other fields had zero recognized missing markers (empty, NULL or backslash-N). Spaces are preserved. The readme describes keycode fallback for some logging problems. Do not drop all missing letters.
- Strict UTF-8 failed on 179 rows from four files. Byte-level splitting preserves usable numeric fields. Confirm encoding before any text analysis.
- There were 31 zero holds, 58 tied adjacent presses and zero source-order press reversals. Sort stably within attempts. Keep ties flagged. No intervals cross section boundaries. Removing invalid rows can bridge gaps, so mark broken adjacency in preprocessing.
- Hold equals release minus own press. Inter-key interval equals next press minus current press. Signed flight equals next press minus current release. Of 715,895 transitions, 169,114 (23.62%) had negative flight. This can reflect normal rollover. Very long overlaps merit separate review.
- 1,158 holds exceeded one second and 2,024 press intervals exceeded two seconds. These descriptive flags do not impose cutoffs. Inspect long pauses and stuck keys separately. Fit any learned clipping on training only. Charts limit visible tails and label omitted counts. Tables retain extremes.

## Verification design for review

1. Audit ownership and duplicates before splitting. To protect the final evaluation from exploratory choices, reserve the 1,000 inspected IDs for training or exclude them, then assign remaining IDs deterministically to reach approximately 70/15/15 train, validation and test. Assert participant disjointness before forming pairs.
2. Verify chronological order and eligibility during the pilot. For complete logs try the earliest five whole attempts for enrollment and the next ten as individual probes. Freeze minimum usable counts using training data. Keep probe events out of profiles. No sampled person repeated an exact prompt across attempts. Fixed-text enrollment and retest would require new supporting data.
3. Compare each probe to its true profile and a fixed seeded set of other profiles from the same split. Reuse the same probe across both classes. Audit prompt overlap, lengths, device and layout confounding. Evaluate a prompt-disjoint subset if feasible. Claims should cover different prompted texts within one test. Spontaneous free typing, future visits and device changes remain untested.
4. For browser parity, pair keydown and keyup per physical key, use one millisecond clock, track repeats, ties, focus loss and unmatched events, and verify equivalent filtering on a controlled pilot. Derive median and IQR of hold, press interval and signed flight, rollover fraction, pause fraction and keys/minute. Compare profile and probe summaries via absolute differences. Browser parity remains unverified for repeats, modifiers and missing releases. Avoid raw keycode identity, content, IDs, absolute timestamps and metadata as predictors.
5. Follow [ML protocol](ML_PROTOCOL.md) for training-only transforms, validation model and threshold selection, final locked testing and participant-aware uncertainty. Report FAR, FRR, EER, ROC-AUC, precision, recall, F1 and balanced accuracy. No comparisons or model performance have been measured.

## Benchmark and projections

The full hash and CRC pass took 11.77 s. The timed 1,000-file loop took 4.106 s (243.54 files/s, 178,002 usable events/s). It includes ZIP reads, validation, timing collection and in-memory Zstandard Parquet encoding. It excludes metadata scanning, final percentiles, plotting and disk writes. Process peak RSS including charts was 563.67 MiB against 4 GiB. This was a single run after CRC with potentially warm caches.

The six integer columns used 8,380,577 bytes in sample Parquet buffers of up to 50,000 rows each. Scaling by 168.593 gives **692 seconds (11.54 minutes)** and **1,412,906,618 bytes (1.32 GiB)** for a comparable full pass. These estimates exclude text, additional features, checkpoints, temporary copies and disk overhead. The sample-only arrays must be replaced with streaming summaries for full processing. Do not scale the EDA script to all files.

Next, pilot bounded Parquet shards with restart validation, source row order, quality flags and measured on-disk throughput. Verify resumed and uninterrupted outputs agree before authorizing full conversion.
