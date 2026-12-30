# Behavior X browser workspace

The React application is a local research demonstration for one trusted operator. A match has no access-control effect. The [model card](MODEL_CARD.md) describes the evaluation population and limitations.

## Start locally

From the project root, use the existing Python 3.11 environment, selected model and aggregate reports.

```sh
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal from the project root, run the following. Skip npm ci when the locked dependencies are already installed. Tested with Node 26.13.1.

```sh
cd frontend
npm ci
npm run dev
```

Visit [the workspace](http://127.0.0.1:5173). Keep both servers on loopback. The optional public setting VITE_API_BASE_URL defaults to http://127.0.0.1:8000/api and accepts HTTP loopback addresses only. Never put credentials in Vite settings.

## Live policy

Open the circular operator menu, enter the local operator key privately and choose the switch button. Security v1 is the default in every new session. Balanced v1 stays selected for subsequent attempts in that session until changed. Choose before starting a challenge. Leaving the typing field interrupts capture. A replacement challenge takes the current session policy.

The server compares the original score with the exact locked threshold. The gauge and decision come from the result, even when rounding both values to four places hides a difference. Green bars represent accepted attempts and coral represents rejected attempts. The [operating point comparison](BACKEND.md#live-operating-policies) explains validation results.

## First consented trial

Live Lab groups Enroll and Verify under one navigation item. Direct links to /enroll and /verify still work. The decorative fingerprint is an illustration. The application measures keyboard timing only.

1. Privately open data/local_demo/operator.key on the host after backend startup. Enter it in Operator access. Keep it off recordings and shared screens. The key opens an operator session independently of the typing experiment.
2. Choose **Enroll first profile** and enter a pseudonym. Explain local retention and deletion, then obtain the participant's voluntary consent before starting.
3. With a physical keyboard, type each displayed sentence exactly, including punctuation. Correct errors using Backspace. Release all keys to submit. Wait for each server confirmation, then select **Next sentence**. After five confirmations, select **Save profile**.
4. Choose **Verify profile**, confirm consent and type the new prompt naturally. Inspect the server decision, score and locked operational threshold. Either outcome is possible. The score is uncalibrated. Compare timings in Analytics and confirm the record in History.
5. Delete the profile under Profiles when appropriate. Confirming deletion also removes its history. Use the circular operator menu to end the session before leaving.

Use Restart attempt after an interruption. Each replacement invalidates the previous challenge. If the connection fails during a submission, check History for verification or reselect the profile in Enrollment to recover server progress before trying again. A canceled request may have reached the server. Pending enrollment lasts 30 minutes. Cancel enrollment explicitly to discard saved attempts.

## Architecture and data boundaries

- main.tsx provides React Router navigation, local access and session expiry. api.ts manages memory-only bearer authorization, cancellation, mutation locks and TanStack Query caching. Reloading requires a new login. End session requests server revocation and clears local state even if offline.
- Records.tsx covers Overview, Profiles and History. Trends.tsx loads Recharts only for populated activity. The latest 100 attempts appear as individual score bars for a single day or daily counts for multiple dates. Distribution covers all local decisions. Acceptance is not accuracy.
- Workflow.tsx handles enrollment, verification, the score gauge and comparison bars. The backend supplies decisions and six summary measurements. History omits feature summaries, so Analytics retains only the latest comparison in this session. Flight time and historical feature distributions are unavailable.
- Challenge.tsx owns focus-local listeners and animation-frame previews. timing.ts pairs physical events in press order as specified in the [capture contract](FRONTEND_INTEGRATION.md). Only timing arrays, required identifiers and completion declarations enter attempt requests. The challenge expires in three minutes. A release still missing five seconds after an exact match requires restarting. Avoid IMEs, virtual keyboards and page switching.
- Model.tsx uses /api/model/metrics. Running node research.mjs from frontend refreshes selected aggregate counts, AUCs and matched enrollment comparisons from reports/model_comparison.json, reads the validated event count from reports/preprocessing_summary.json and copies four published PNGs from evaluation and validation. No row-level data enters this bundle.
- Vite builds TypeScript and Tailwind CSS. Motion, Lucide, original SVG and local Fontsource fonts supply the visual system. common.tsx and style.css hold shared components and responsive styles.

## Checks

Stop the frontend before browser testing. From frontend run the following.

```sh
npm run check
npm test
npm run build
npm run e2e
```

Playwright uses installed Chrome, port 5173 and a separate real backend on port 8019. The fixture uses an ephemeral operator key and temporary SQLite directory with the existing frozen model. Tests block API requests to other origins. No human performance can be inferred from automated keystrokes. Physical-device timing, accessibility with assistive technology, cross-browser parity and cross-session reliability require separate evaluation.
