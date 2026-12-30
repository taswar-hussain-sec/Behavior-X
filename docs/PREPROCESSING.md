# Phase 3 preprocessing

## Eligibility fixed before production

Keep every accepted event. Eligibility for a verification split requires two distinct sections with at least two accepted events each, the minimum to observe within-attempt rhythm in separate roles. This is structural eligibility, not a guarantee of usable transitions. No 15-attempt requirement applies. The earliest qualifying attempt is reserved for enrollment and subsequent qualifying attempts for probes. Singletons are excluded from both roles. Never split a section. Chronology ties require review before longitudinal claims. No pairs are built.

Use a seeded 2,000-file pilot whose first 1,000 draws reproduce Phase 2. Constrain inspected eligible IDs to training. Fill remaining quotas by seeded shuffle of the other eligible IDs. Reserve test for final evaluation.

## Running and recovering

Use Python 3.11 from the repository root with the existing environment activated.

```sh
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m ml.preprocessing.preprocess_dataset pilot
# Expected InterruptedError at the first committed checkpoint
python -m ml.preprocessing.preprocess_dataset interrupt
python -m ml.preprocessing.preprocess_dataset resume
python -m ml.preprocessing.validate_processed --pilot
caffeinate -i python -m ml.preprocessing.preprocess_dataset full
caffeinate -i python -m ml.preprocessing.validate_processed
```

The pilot and recovery directories are isolated under data/processed. Their split labels are test fixtures only. Production lives in data/processed/phase3. Never combine these directories. Treat all local artifacts as sensitive, especially keycodes. Never upload them. Use one writer per output directory.

Reissue the full command after interruption. It checks the Phase 2 SHA-256 and run fingerprint (source modules, configuration, runtime and PyArrow), then checks committed shard hashes, inventory slices and checkpoint record hashes. Each numbered shard covers up to 1,000 participants. A temporary file is renamed before its checkpoint is atomically published. Interrupted uncommitted work is regenerated under the same name. Corrupt or incompatible checkpoints stop the run. Preserve incompatible runs separately before starting fresh. Failure classes are logged locally without record contents. A rerun reports its own elapsed time, so retain the original benchmark before rerunning. Validate before using any output.

A single process reads ZIP members, buffering approximately 50,000 events per row group plus a final participant boundary. Only participant summaries and the ZIP index span shards. Peak RSS and free disk are checked periodically with a 4 GiB process budget and 2 GiB free disk floor. No dataset extraction occurs.

## Storage contract

Events use Zstandard compression. All columns are required integers. The first six are int64 to preserve source values.

| Column | Meaning |
|---|---|
| participant_id | Owner checked against filename |
| test_section_id | Presentation within owner |
| keystroke_id | Unique accepted ID within owner |
| press_time, release_time | Original milliseconds |
| keycode | Sensitive JavaScript code |
| sentence_order | int32, one-based rank by earliest accepted press then original row |
| original_event_order | int32, one-based source data row including rejected positions |
| flags | uint16 bitmask below |
| role | uint8, 0 unused, 1 enrollment, 2 probe |

Within a section, sort by press then source position. Compare only within the same participant and section. Downstream transitions must also require a clear gap bit. A gap means adjacent sorted records were not consecutive forward source rows. This conservative test also flags interleaving and reordering. Timing flags at gaps are diagnostics only. A rejected leading or trailing row has no artificial neighbor pair.

| Bit value | Meaning |
|---:|---|
| 1 | Missing letter (empty, NULL or backslash-N) |
| 2 | Strict UTF-8 failure on source row |
| 4 | Zero hold |
| 8 | Hold above 1,000 ms |
| 16 | Same press time as previous |
| 32 | Negative flight relative to previous release |
| 64 | Press interval above 2,000 ms |
| 128 | Gap before event |
| 256 | Source position decreased against previous sorted event |
| 512 | Section starts at or before latest prior section release, flagged on every event in later section |
| 1024 | Only one accepted event in section |

No timing clipping or learned transforms. Reject rows in order of malformed width, missing time marker, invalid numeric conversion/range (nonnegative int64, positive timestamps), filename mismatch, negative hold, then reused keypress ID. First valid keypress wins. An identical numeric tuple is a duplicate, a different tuple with the same ID is a conflict. Text bytes never enter output. Bad UTF-8 and missing letters alone do not remove timing. Unknown headers abort safely.

The numeric manifest has one row per input file. It contains raw, valid and excluded counts, mutually exclusive rejection counters, flag counts, observed and qualifying attempt counts, source-order press inversions, adjacent decreases in chronological section IDs, empty indicator, eligibility, shard number and split. Split values are −1 ineligible, 0 train, 1 validation, 2 test. For ineligible participants qualifying below two is the reason. Attempts are sections with accepted data. Entirely lost sections cannot be counted reliably. Singleton flags identify structural incompleteness. Submission completion is not verified.

Direct identity predictors must exclude IDs, source positions, role, split, ordering fields, absolute timestamps, filenames and whole-test metadata. Review ties, ambiguous sections and gap-free timing coverage before constructing samples. No verified session boundaries exist. Do not claim longitudinal performance.

## Completed run

The [pilot](../reports/pilot_summary.json) retained 1,462,301 of 1,462,324 records across 30,000 attempts. Its two event shards and manifest matched byte for byte after deliberate interruption and restart. At 271.46 files/s and 198,481 accepted events/s it projected 621.05 seconds and 1,492,356,996 bytes. Actual sample allocation was 18,530,304 bytes. Peak memory was 319,848,448 bytes. The report includes all pilot flag counts.

[Production](../reports/preprocessing_summary.json) accounted for all 168,593 logs. All had 15 qualifying sections (2,528,895 total). Of 123,108,065 source records, 123,106,708 survived (99.998898%). Exclusions affected 1,047 participants. There were 360 malformed rows, 377 invalid numeric rows and 620 negative holds. All other rejection counts were zero. The dataset name is not a measured record count.

7,759 adjacent section ID decreases affected 6,180 participants despite zero within-section source press reversals. Section time ranges touched or overlapped for 13,559 participants, flagging 1,623,907 events in later sections. This can arise from long releases. Treat ordering by first press as deterministic, without assuming separation in time. There were 1,184 internal gap flags across 978 participants. Exclusions at boundaries need not create a gap. No statistical extremes were clipped.

Training has 118,015 participants including every exploratory and pilot ID. Validation and test each have 25,289. [Independent audit](../reports/validation_summary.json) compared all accepted numerical source tuples, checked row positions, uniqueness within owner, role boundaries, ordering, gaps, rollover, schemas, inventory, participant counts, split reproduction, reconciliation and archive fingerprint. No split or role overlap was found. Ten automated tests passed.

Production conversion took 488.15 s (345.37 files/s and 252,189 accepted events/s). Validation took 259.08 s. Peak process memory reached 585.63 MiB. The 169 event shards plus manifest total 1,517,443,380 logical bytes and 1,601,413,120 allocated bytes. Including checkpoints the production directory occupied 1,684,584 KiB on disk at inspection. Pilot and recovery files are separate.
