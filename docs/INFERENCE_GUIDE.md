# Interface for a future FastAPI research demo

The interface was tested offline. No server, endpoint or browser capture code was built.

## Trusted startup

Use the pinned Python 3.11 environment and the project modules. Verify the trusted local joblib digest before deserializing and load once per worker. Reject incompatible model, protocol or schema versions at startup. The original dataset is unnecessary.

```python
import hashlib
from ml.config import MODELS
from ml.inference.verify import load, verify
from ml.features.timing import live, NAMES

path = MODELS / "phase6" / "selected.joblib"
expected = "b72ae13cf81e1aefe06ce5d80bd1bc56a891e4f15f6bde02785565bdbb6923df"
if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
    raise RuntimeError("Model fingerprint mismatch")
bundle = load(path)
```

## Challenge and enrollment

1. Establish consent and an authenticated enrollment context. Issue a short-lived, single-use challenge bound to the session. Capture only the active challenge using one monotonic millisecond clock. Match physical keydown and keyup events. Keep simultaneous keydown order stable, preserve rollover and ignore auto-repeat. Follow the [complete timing contract](FEATURE_CONTRACT.md).
2. Require a contiguous complete attempt with at least 11 matched events, finite times, nondecreasing presses and release ≥ press per pair. Reject missing releases, lost focus, interruptions, pasted input, unmatched events and ambiguous overlapping attempt boundaries. Do not bridge excluded gaps. Request another challenge for invalid data.
3. For each of five distinct valid enrollment sentences, calculate `live(down, up)`. Use the exact NAMES order. Compute column medians over observed values, followed by medians of absolute deviations about those centers. A missing center remains NaN. Mark MAD missing when fewer than two observations exist. Concatenate all 58 centers then all 58 MADs. Store the versioned 116-element profile under an opaque ID. Keep raw text, key identity and demographics out of the profile.
4. For a separate fresh probe, compute a 58-element timing vector using the same Python calculation. Resolve the enrolled profile server-side. Do not accept client-supplied IDs as proof of ownership or trust client-generated scores.

## Inference and error handling

```python
probe = live(down, up)
scores, accepted = verify(bundle, probe, profile)
score, decision = float(scores[0]), bool(accepted[0])
```

Use timing_v1_five and robust_v1. The bundled floors are in source feature units. For each observed probe/center pair divide the absolute difference by the larger of the floor and 1.4826 times the MAD. Undefined dispersion falls back to the floor. Undefined differences remain NaN. XGBoost accepts missing data. The model returns a match score and the rule accepts at score ≥ 0.5107298493385315. Aligned batches have shapes (B,58) and (B,116) and return two length-B arrays.

Generate features server-side. Unnamed numeric arrays cannot reveal accidental reordering. Validate stored feature names and versions before use, as shown by ordered_verify in the interface checks. Preserve missing values as null in serialized transport and convert back to NaN. Reject invalid dimensions, infinity, negative MAD and completely incomparable inputs. Return a retryable data error for invalid capture, a generic unavailable response on artifact failure and no match decision on failure. Never silently accept. Do not log payloads. Keep raw scores internal and present research match outcomes without probability claims.

## Proposed architecture

A consent-aware browser sends challenge-scoped timing data to a FastAPI validation layer. A challenge service verifies freshness and session ownership. A timing service constructs features in memory. A protected profile repository supplies only the requested profile. The loaded verifier returns the experimental decision. Separate retention and deletion controls from aggregate diagnostics. Provide an independent authentication method. Measure real browser parity and end-to-end latency before considering any broader use.

The [synthetic fixture benchmark](../reports/evaluation/interface.json) timed 50 warm calls per batch size including comparison generation. Startup used a fresh Python process with imports already initiated and project data-file opens blocked. Timings exclude browser capture, network, profile lookup and feature extraction.
