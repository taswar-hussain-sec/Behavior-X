# Behavior X

Can a model trained on one group of typists verify someone it has never seen? Behavior X compares the rhythm of a new sentence with a claimed user's five-sentence enrollment profile. The repository includes the research pipeline, aggregate results and a local verification demo.

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB)
![XGBoost](https://img.shields.io/badge/ML-XGBoost-265047)
![FastAPI](https://img.shields.io/badge/API-FastAPI-00796B)
![React and TypeScript](https://img.shields.io/badge/React-TypeScript-31568A)

**Balanced achieved 90.59% balanced accuracy on 25,215 held-out participants.** It also accepted 11.72% of impostor comparisons. This is a research demonstration with no access-control effect. The [results](#participant-independent-evaluation) are available without the private model required for [local inference](#installation-and-local-use).

## Application preview

![Overview with verification trend and recent activity](docs/screenshots/overview.webp)

| [Enrollment](docs/screenshots/enrollment.webp) and live timing | [Analytics](docs/screenshots/analytics.webp) and comparison |
| --- | --- |
| ![Typing challenge with key hold durations](docs/screenshots/typing-challenge.webp) | ![Comparison of probe and enrollment rhythm](docs/screenshots/analytics.webp) |
| **Accepted** | **Rejected** |
| ![Accepted verification](docs/screenshots/verification-accepted.webp) | ![Rejected verification](docs/screenshots/verification-rejected.webp) |

Playwright used a fictional profile, automated keystrokes and temporary SQLite storage. Both decisions came from the frozen model. The [history](docs/screenshots/history.webp) and [research](docs/screenshots/research.webp) views separate demo activity from offline benchmarks. These screenshots demonstrate the workflow only.

## How verification works

A person can type the same words at different speeds. Behavior X measures how long keys stay down, how quickly successive presses occur, how often they overlap and where pauses occur. The model learns how much variation is typical between a profile and a probe.

1. **Enroll.** With consent, complete five prompted sentences. The browser checks text locally and sends paired press and release times plus challenge metadata to FastAPI. Interrupted attempts require a fresh prompt.
2. **Build a profile.** Compute 58 measurements per sentence. Store each feature's median and median absolute deviation across the five attempts.
3. **Verify.** Compare a fresh sentence with the selected profile. Divide each absolute deviation from the profile median by a robust scale with a training-derived minimum. The classifier receives 58 differences without identity fields.
4. **Decide.** Accept when the score meets or exceeds the threshold locked at challenge creation. The score ranks similarity and has no calibrated probability interpretation. History retains the policy version, threshold and decision.

## System architecture

```mermaid
flowchart TD
    A[Research archive] --> B[Stream and validate events]
    B --> C[Participant splits and Parquet shards]
    C --> D[Timing features and comparison pairs]
    D --> E[Train candidates and select on validation]
    E --> F[Frozen XGBoost pipeline]
    G[React typing challenge] --> H[FastAPI challenge service]
    H --> I[Shared timing features]
    I --> J[Enrollment profile]
    J --> K[(Local SQLite)]
    K --> L[Compare probe with claimed profile]
    I --> L
    F --> L
    L --> M[Apply challenge threshold]
    M --> K
    M --> N[Decision and analytics]
    O[Aggregate research reports] --> P[Research view]
```

The offline pipeline uses Python, NumPy, PyArrow, scikit-learn and XGBoost. FastAPI and SQLAlchemy manage the local service. React, TypeScript, Vite and Recharts power the browser workspace.

## Dataset and machine learning pipeline

Vivek Dhakal, Anna Maria Feit, Per Ola Kristensson and Antti Oulasvirta collected the [Aalto 136 Million Keystrokes dataset](https://userinterfaces.aalto.fi/136Mkeystrokes/) for their CHI 2018 typing study. The source permits attributed research and non-commercial use. Consult the authors' terms before use. Public redistribution rights for trained weights remain unconfirmed. This repository excludes both the archive and learned artifacts.

- **Events.** Stream participant files in bounded batches, check ownership and timestamps, and retain valid overlaps. Write checkpointed Zstandard Parquet shards. [Preprocessing](reports/preprocessing_summary.json) retained 123,106,708 events from 168,593 files.
- **Samples.** Preserve sentence boundaries. Apply the [timing contract](docs/FEATURE_CONTRACT.md) and keep missing measurements explicit. [Feature extraction](reports/feature_summary.json) produced 2,493,959 vectors and 168,035 eligible five-sentence profiles.
- **Comparisons.** Assign participants once with seed 42 before pairing. Reserve the earliest five valid attempts for enrollment and later disjoint attempts for probes. Each probe yields one genuine and one random same-partition impostor claim. [Pair generation](reports/comparison_summary.json) produced 3,304,824 comparisons.

| Partition | Eligible participants | Comparisons | Purpose |
| --- | ---: | ---: | --- |
| Training | 117,617 | 2,313,172 | Fit transformations and models |
| Validation | 25,203 | 496,016 | Select model and thresholds |
| Test | 25,215 | 495,636 | Evaluate frozen Balanced policy once |

### Model selection

The [prespecified ranking](docs/MODEL_SELECTION.md) prioritized validation ROC-AUC. Each row uses its own validation threshold maximizing balanced accuracy. All learned preprocessing used training data only. The winning tree model handles missing values natively.

| Candidate | Validation ROC-AUC | Balanced accuracy |
| --- | ---: | ---: |
| Logistic regression | 0.958558 | 89.52% |
| Logistic regression with missing indicators | 0.958686 | 89.54% |
| Random forest | 0.956337 | 89.34% |
| Histogram gradient boosting | 0.964730 | 90.36% |
| XGBoost depth 5 | 0.965189 | 90.43% |
| **XGBoost depth 7** | **0.965576** | **90.49%** |

The depth advantage was small and its statistical significance is unknown. Four additional [controlled comparisons](reports/validation/README.md) were ineligible for selection.

## Participant-independent evaluation

**Only Balanced has a final test result.** Participants never cross partitions. The held-out set contained 247,818 genuine and 247,818 impostor claims. Balanced accepted 230,242 genuine claims and 29,056 impostors. It rejected 17,576 genuine claims and 218,762 impostors.

| Policy and evidence | Threshold | FAR | FRR | Balanced accuracy | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balanced · [final test](reports/final_metrics.json) | 0.510730 | 11.72% | 7.09% | 90.59% | 88.79% | 92.91% | 90.80% |
| Balanced · [validation](reports/model_comparison.json) | 0.510730 | 11.81% | 7.22% | 90.49% | 88.71% | 92.78% | 90.70% |
| Security · [validation only](reports/training/xgb7.json) | 0.798429 | 5.00% | 21.26% | 86.87% | 94.03% | 78.74% | 85.71% |

Thresholds are rounded for display. Genuine claims are positive. FAR measures impostor acceptance and FRR measures genuine rejection. On the **same validation set**, Security maximized recall under a 5% empirical FAR cap. Raising the cutoff reduced false accepts but roughly tripled false rejects. The cap offers no guarantee for live users.

Final test ROC-AUC was **0.966259** and interpolated equal error rate (EER) was **9.63%**. Both summarize a sweep across thresholds. The EER crossing was descriptive and did not change the deployed cutoff. See the [evaluation and uncertainty analysis](docs/FINAL_EVALUATION.md).

### Research figures

| Final test discrimination | Balanced final test decisions |
| --- | --- |
| ![ROC curve](reports/evaluation/roc.png) | ![Confusion matrix](reports/evaluation/confusion.png) |
| **Test score overlap** | **Test threshold sweep** |
| ![Score distributions](reports/evaluation/scores.png) | ![Threshold analysis](reports/evaluation/threshold.png) |
| **Validation comparison** | **Selected model features** |
| ![Candidate comparison](reports/validation/comparison.png) | ![Feature importance](reports/validation/importance.png) |

## Installation and local use

A public checkout supports report review, frontend builds and model-independent tests. **The API requires an authorized copy of the original private bundle** at `models/phase6/selected.joblib`. The two required reports, `reports/final_metrics.json` and `reports/model_comparison.json`, are included. No research archive is needed for inference.

Use Python 3.11 and npm. The reference environment used Apple Silicon, 16 GiB RAM and Node 26.13.1. The environment verifier checks that specific hardware profile and all pinned Python dependencies. Other platforms remain unverified.

From the repository root in a fresh checkout, run

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.verify_environment
(cd frontend && npm ci)
```

### Operator configuration

Only load trusted Joblib files. [Startup](backend/services/machine.py) checks the pinned SHA-256 before deserialization, then validates the feature schema, model and report agreement. With the private bundle in place, start one local worker.

```sh
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another terminal from the repository root, run

```sh
cd frontend
npm run dev
```

Open [the workspace](http://127.0.0.1:5173). Read the generated `data/local_demo/operator.key` privately and enter it on the connection screen. New sessions default to Security. To switch to Balanced, open the session menu and confirm the key again. End the session after use. Keep both servers on loopback. See [backend setup](docs/BACKEND.md) and the [API reference](docs/API_REFERENCE.md).

## Repository and reproducibility

| Directory | Contents |
| --- | --- |
| [ml](ml/) | Streaming preparation, features, pairing, training, evaluation and inference |
| [backend](backend/) | API, policy enforcement, sessions and storage |
| [frontend](frontend/) | Browser workspace and Playwright workflow |
| [reports](reports/) | Aggregate JSON, validation studies and evaluation plots |
| [docs](docs/) | Protocols, model card and screenshots |
| [tests](tests/) and [scripts](scripts/) | Python tests and environment verification |

To reproduce training, use a separate working copy with fresh output directories. Obtain the archive from Aalto under its terms and place it at `data/raw/Keystrokes.zip`. Compare its SHA-256 with the [inspection report](reports/dataset_inspection.json). Keep the seed and memory settings in [ml/config.py](ml/config.py).

1. Follow [preprocessing and split validation](docs/PREPROCESSING.md), [feature engineering](docs/FEATURE_ENGINEERING.md) and the [comparison protocol](docs/COMPARISON_PROTOCOL.md) in order. Validate each stage before continuing.
2. Follow the [training commands](docs/MODEL_TRAINING.md) for train and validation only. Record versions, input hashes and assignments locally. Some monitoring commands require macOS.
3. Compare validation reports with the published aggregates. Keep the final partition sealed. A newly fitted bundle may differ byte-for-byte and cannot substitute for the pinned artifact at startup.

### Tests

With the virtual environment active, run these checks without private data or weights.

```sh
python -m unittest tests.test_preprocessing tests.test_features tests.test_comparisons tests.test_training
(cd frontend && npm test && npm run build)
```

With the verified bundle and Google Chrome installed, stop any development server on port 5173 and run the backend and browser checks. Playwright uses temporary storage and a separate API on port 8019.

```sh
python -m unittest tests.test_backend
(cd frontend && npm run e2e)
```

## Privacy, limitations and next steps

Timing templates can identify people. Obtain consent, use pseudonyms and protect the local database, keys, session tokens and history. Keep real user screenshots and exports private. The browser sends timing arrays during challenges, so keeping typed text local alone cannot ensure anonymity.

The study lacks verified cross-session boundaries. Repeated profiles make comparisons dependent, and balanced claim prevalence affects precision. Random impostors do not represent targeted imitation. Human browser error rates, device changes and long-term drift remain unmeasured.

Future work should collect consented multi-session samples across devices, evaluate Security on an independent cohort and measure how enrollment quality affects rejection rates.

## Author and references

**Taswar Hussain** · [@taswar-hussain-sec](https://github.com/taswar-hussain-sec) · [Behavior X](https://github.com/taswar-hussain-sec/Behavior-X)

- Dhakal, Feit, Kristensson and Oulasvirta. [Observations on Typing from 136 Million Keystrokes](https://doi.org/10.1145/3173574.3174220). CHI 2018.
- [Dataset analysis](docs/DATASET_ANALYSIS.md), [final evaluation protocol](docs/FINAL_PROTOCOL.md) and [model card](docs/MODEL_CARD.md).
