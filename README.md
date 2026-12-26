# Direct B — independent local reference and activity observer

Unofficial personal-development reference, not an OpenAI product, not endorsed by any platform. Evaluation source only, not a production setup, platform authentication, or access-control solution. No public redistribution licence has been specified; the availability of these files does not grant a redistribution licence.

## What this contains
- B-release/: neutral local queue/receipt contract, reference SQLite host, scoped ID-only events, approval metadata, synthetic tests and finite goal harness. The harness's deterministic actors are test-only; they are not an actual agent launcher.
- Pacing/: independent metadata measurement engine; optional manual official-remaining display anchors and synthetic examples.
- pacing_observer.py: optional metadata-only consumer observing authorized B results after the operation returns. Default OFF. Separate storage, never the actual B database; no automatic stop, pause, approval or sending. An unknown condition stays unknown. A real app must supply its own actual caller/worker authentication, authorized runtime and trusted observation.
- UI/: static synthetic display and generation/browser test. Open activity.html locally. This is not a production dashboard. No real inference token or usage count is included. Thresholds are provisional, calibration not performed. Red/yellow are advisory only.

## Reproduce locally
Use Python 3.12+ with standard-library SQLite, a writable disposable directory and subprocess support. Extract into a fresh folder. Run:
    python -B reproduce_combined.py
The runner verifies the package hashes before/after, runs synthetic tests for the observer (12), pacing producer (21), B local host/history/restart/offline/approval (26), goal normal 4/4 and two intentionally contained failures 2/4 each, and checks generated UI data exactly. The synthetic observer demo contains no real data or credentials. Optional local browser test requires a compatible Node runtime, Playwright and Edge installed by the evaluator; set PW_PATH to Playwright's module path and EDGE_PATH to the browser executable, then run node browser_activity.js from UI/. No browser test is required for Python reproduction.

## Evidence and limitations
Separate authorized isolated acceptance with actual native participants completed a bounded 4-step workflow in synthetic stores; another isolated one-worker integration completed a synthetic request. These historical observations are not reproduced here and do not prove a genuinely authenticated production native identity, general cold wake, public API availability, physical termination, actual usage quota, continuous operation, production connection or performance. The downloadable material includes only synthetic reproduction, source and checksums, no individual runtime identities, private project data or internal logs. The observer and pacing extension were accepted through synthetic testing only; the extension is not installed in any real deployment.
All example credentials are freshly generated synthetic fixture values at execution. Do not use real credentials or existing databases. Keep worker authorization independent from the reference, and never bypass platform permissions. Missing evidence, ambiguous execution or an expired scope must remain held; no automatic retry or replacement is provided.
