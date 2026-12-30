# HTTP API v1

Base URL `http://127.0.0.1:8000/api`. [Swagger](http://127.0.0.1:8000/docs) · [OpenAPI](http://127.0.0.1:8000/openapi.json). POST bodies use application/json and reject unknown fields. Times are Unix seconds UTC except timing arrays and duration_ms. IDs are UUID strings. All operations except health, metrics and opening a session require Authorization with the Bearer scheme. Never put credentials or timing arrays in URLs.

| Method and path | Input | Success |
|---|---|---|
| GET /health | None | 200 status, model, research_only |
| GET /model/metrics | None | 200 version, training and validation participants, validation candidates, operating_points, final_test with metrics, counts, matrix and ci95 |
| POST /session | key from private local file | 201 token and expires |
| GET /policy | Current bearer | 200 policy, policy_version, threshold, far and frr |
| POST /policy | Current bearer plus JSON fields key and policy (security or balanced) | 200 updated session operating point |
| DELETE /session | Current bearer | 204 |
| POST /profiles | name (1–48 pseudonym characters), consent true | 201 user |
| GET /profiles | limit 1–100 default 50, offset ≥ 0 | 200 list of users |
| GET /profiles/{id} | Profile UUID | 200 user |
| DELETE /profiles/{id} | Profile UUID | 204 cascaded withdrawal |
| POST /enrollment/start | profile_id, optional restart and confirm_replace booleans | 200 status |
| POST /challenges | profile_id and purpose enroll or verify | 201 new prompt replacing previous |
| GET /challenges | profile_id query | 200 active session-bound prompt |
| POST /enrollment/attempt | Timing submission | 200 status with updated count |
| GET /enrollment/{id}/status | Profile UUID | 200 status |
| POST /enrollment/complete | profile_id and enrollment_id | 200 status with enrolled true |
| POST /enrollment/cancel | profile_id and enrollment_id | 200 status after discarding progress |
| POST /verify | Timing submission | 200 result, including a valid behavioral rejection |
| GET /history | optional profile_id, accepted boolean, limit 1–100 default 20 and offset ≥ 0 | 200 items newest first, total, offset, limit |
| GET /dashboard | None | 200 local counts, average_ms and five recent records |

User fields are profile_id, name, enrolled, created and last_verified. Status fields are profile_id, enrollment_id, count, required, enrolled and expires. Null enrollment_id indicates no pending enrollment. enrolled can remain true during a replacement. A prompt returns challenge_id, purpose, sentence and expires. One challenge per profile can be active across purposes.

## Examples

Actual health response from the running server:

```json
{"status":"ok","model":"phase6/xgb7","research_only":true}
```

The temporary HTTP test created a profile with this request body:

```json
{"name":"Loopback fixture","consent":true}
```

To start and issue a challenge use these payloads in order, replacing the placeholders with the UUID from profile creation.

```json
{"profile_id":"<profile UUID>"}
```
```json
{"profile_id":"<profile UUID>","purpose":"enroll"}
```

A timing submission uses the following shape. This short example shows the minimum numerical structure only. Send the actual capture for the whole displayed sentence.

```json
{
  "profile_id":"<profile UUID>",
  "challenge_id":"<active challenge UUID>",
  "unit":"ms",
  "press":[0,110,201,320,415,522,633,775,880,985,1100],
  "release":[235,187,294,399,512,614,702,862,964,1072,1214],
  "interrupted":false,
  "text_matches":true
}
```

New operator sessions use Security v1. Policy changes require the operator key again and share the session login rate limit. Verification prompts include policy, policy_version and threshold, locked at issuance. Enrollment prompts leave these fields null. Neither challenge requests nor timing submissions accept policy or threshold overrides.

New results and history records include policy, policy_version and the exact operational threshold. Dashboard counts use the decisions saved at submission. The validation rates on /policy and /model/metrics are fractions.

The following excerpt predates live policies and shows the original Balanced behavior.

```json
{"accepted":true,"score":0.9996352195739746,"threshold":0.5107298493385315,"model":"phase6/xgb7","duration_ms":1.3981250012875535,"message":"Behavioral match accepted."}
```

The response also returns verification_id, profile_id, timestamp and summary. Each summary entry holds current and enrolled measurements. History records omit message and summary. Duration includes server lookup, validation and model work up to history insertion, excluding network and commit.

Actual empty dashboard after fixture deletion:

```json
{"profiles":0,"enrolled":0,"attempts":0,"accepted":0,"rejected":0,"average_ms":null,"recent":[]}
```

## Errors

Read the detail string for API errors. Invalid hosts and failed CORS preflight can be rejected by middleware as plain text. 401 requires a new session. 403 indicates missing consent, invalid policy confirmation or a disallowed origin. 404 means missing profile. 409 indicates wrong state, stale challenge, replacement confirmation needed or incomplete enrollment. 410 means expired or consumed challenge or unavailable enrollment. 413 means larger than 16 KiB. 415 requires application/json. 422 means invalid capture or request. 429 requires waiting for the local one-minute window. 500 returns a generic failure. Do not turn an error into an accept or reject decision.

Limits apply to a single local process. Ten login requests per minute and 120 other requests per minute are shared across the demo. At most 16 sessions can be active. Only loopback origins on ports 5173 and 8000 are allowed. Use no cross-origin cookies.
