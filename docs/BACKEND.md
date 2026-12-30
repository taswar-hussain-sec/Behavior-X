# Local FastAPI research backend

## Quick start

From the repository root with the existing Python 3.11 environment, start one worker.

```sh
source .venv/bin/activate
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [Swagger](http://127.0.0.1:8000/docs). Health and aggregate model results are public on loopback. For protected calls read the first-run key privately from `data/local_demo/operator.key`. Use POST /api/session in Swagger, then **Authorize** with only the returned token. Do not share screenshots of either secret. The key persists and the bearer expires after one hour or server restart. Log out with DELETE /api/session. Tokens live in memory. Stop with Ctrl+C. Reload is optional during development but resets all sessions. Use only on a private, trusted computer.

The local folder is created with mode 0700 and the operator key with 0600. The database, key and SQLite journals are under Git-ignored data/. Profiles persist across restarts. Never expose the server through a public tunnel, LAN binding or shared reverse proxy. Swagger's standard UI may need its CDN assets. The JSON API and model run locally.

## Components

- backend/main.py owns the lifespan, cleanup and redacted errors. config.py defines local paths, trusted model hash and limits. security.py implements origin, size, session and rate controls.
- database.py enables SQLite foreign keys and secure_delete. SQLAlchemy sessions use short serialized transactions with BEGIN IMMEDIATE. This avoids counting two concurrent redemptions. A successful operation commits before sending its response. Stale or invalid requests roll back. A reported interruption or incorrect sentence consumes the matching challenge.
- models.py defines six tables. schemas.py and routes.py expose the [HTTP contract](API_REFERENCE.md). prompts.py contains 42 neutral, stable prompt choices. validation.py checks temporal structure.
- services/challenges.py manages single-use prompts, enrollment.py owns five-attempt progress, verification.py stores each decision and analytics.py reads local aggregates. machine.py loads the model and existing evaluation summaries once at startup.
- ml/features/enrollment.py contains the Phase 4 aggregation extracted from ml/features/build.py. Both live and batch paths use the same code. This source refactor changes the offline feature-build fingerprint. Existing Phase 4 files are unchanged. A deliberate future rebuild needs a fresh output version. Never clear or relabel original checkpoints to make their hashes match.

Startup checks the trusted SHA-256 before deserializing models/phase6/selected.joblib. It checks classifier configuration, schema, positive scale floors, native missing handling, enrollment version, threshold and report agreement. Missing, corrupted or incompatible dependencies stop startup. Required reports are reports/final_metrics.json and reports/model_comparison.json. No training or evaluation matrices are needed.

## SQLite storage

| Table | Stored data | Lifetime |
|---|---|---|
| profiles | UUID, pseudonym, creation and last verification times | Until deletion |
| consents | Profile FK, consent version and grant time | Until deletion |
| progress | Profile FK, enrollment UUID, up to five derived vectors, prompt indexes, expiry, replacement approval | Until completion, cancel, restart or expiry |
| templates | Profile FK, 116 nullable center and MAD values, five prompt indexes, versions and enrollment date | Until confirmed replacement or deletion |
| challenges | Profile FK, UUID, purpose, prompt index, session digest, locked verification policy and threshold, expiration | Until use, invalidation, replacement or expiry |
| history | UUID, profile FK, decision, score, threshold, policy and model versions, duration and timestamp | Until profile deletion |

No typed responses, key identifiers, raw traces or passwords are stored. Enrollment status is derived from template presence. The profile UUID is the unique key for its current template. Expired progress and challenges cannot be used and are cleaned at startup and every minute while running. Deleting a profile cascades to every dependent table. SQLite is local plaintext. Secure deletion does not guarantee removal from backups or SSD history.

## Boundaries and testing

This is a single-operator demo. The bearer authorizes management of all local profiles. It does not establish ownership of a person's identity. Consent and challenge accuracy are operator/client declarations. A modified client could submit fabricated or replayed timings under a fresh challenge. No liveness, cross-session reliability, browser parity or production session security is established. Do not authorize real account access with the result. Never interpret scores as calibrated probabilities.

Run `python -m unittest tests.test_backend -v` and `python -m tests.http_backend`. The latter starts Uvicorn on an ephemeral loopback port and exercises real HTTP. Both use disposable SQLite databases and local synthetic timing fixtures. Neither uses held-out test data. The fixture output is an integration check, not live authentication accuracy.

## Live operating policies

The model bundle retains its frozen Balanced decision rule. The live service uses the unchanged model score and compares it directly with the challenge threshold using greater than or equal at full precision. The operator can change the session setting with a fresh key confirmation. This never changes an issued challenge. Opening a new session restores Security v1.

The source is `reports/model_comparison.json` under `candidates.xgb7.validation.points`, cross-checked in tests against `reports/training/xgb7.json`. The service rejects missing or changed v1 cutoffs at startup.

| Live policy | Phase 6 point | Threshold | Validation FAR | Validation FRR |
|---|---|---:|---:|---:|
| Security v1 | far5 | 0.7984293699264526 | 0.04999838714880165 | 0.21256169155833682 |
| Balanced v1 | balanced | 0.5107298493385315 | 0.1180929647430728 | 0.07215896261410923 |

The error rates above are fractions. Only Balanced has a final test benchmark. Security has no independent test result. These validation rates do not establish live human error rates.

Startup adds missing nullable policy and policy_version fields to history and challenges, plus threshold to challenges. No historical decisions are recalculated. Read responses label unversioned records with the exact original cutoff as Balanced legacy. Other unknown policies stay unspecified. Restarting the API ends active operator sessions.
