# OncoTrack AI progress

## Current day

Day 02 — Medical research and specification. Completed on 2026-12-10. The research protocol, experimental RECIST scope, planned architecture, extraction schema, and test scenarios are documented.

## Completed

- Initialized the monorepo and established the 20-day roadmap, development instructions, changelog, and daily logs.
- Configured React, TypeScript, Vite, Tailwind CSS, FastAPI, and PostgreSQL with locked application dependencies.
- Added API liveness and authenticated database readiness checks, Swagger UI, and a browser status page with retry.
- Configured Dockerfiles, Compose health checks, local environment settings, and Git exclusions.
- Published Day 01 commit `9a8073f` on the authorized GitHub `master` branch. The browser, FastAPI, and PostgreSQL ran together natively on Windows on Day 01.
- Reviewed the original RECIST 1.1 guideline, the RECIST Committee clarifications, and the EORTC FAQ. Specified the French medical vocabulary, evidence spans, extraction schema, and expected outcomes for extraction and target-lesion scenarios. See the [Day 02 research protocol](docs/research/protocole-scientifique.md).

## Test status

- On Day 02, all three backend health tests, Ruff lint and format checks, ESLint, Prettier, and the TypeScript and Vite build passed again.
- The JSON Schema and its worked example passed validation. Nine evidence spans matched their source text, five malformed variants were rejected, and six numerical scenarios were checked independently against the documented thresholds.
- `docker compose config --quiet` passed again. The Day 01 [native integration and browser checks](docs/daily_logs/day_01.md) cover the live PostgreSQL connection and the browser's recovery after a database outage.

## Known issues and pending work

- The Windows Virtual Machine Platform is disabled. Verify the Compose stack on a host with a working Linux container engine. Clean-environment deployment validation remains scheduled for Day 19.
- The synthetic corpus, database models and migrations, analysis services, dashboard, and scientific evaluation remain scheduled for later days.

## Technical decisions

- The containers target Node.js 24, Python 3.12, and PostgreSQL 18. The native startup check used Node.js 24.14.1, Python 3.13.11, and PostgreSQL 18.1.
- Vite proxies `/api` to FastAPI, and the readiness route opens a PostgreSQL connection and executes `SELECT 1`. Schema and migration work begins on Day 04.
- Compose uses a named database volume, keeps PostgreSQL inside its network, and publishes the app and API on loopback for development.
- The RECIST scope covers validated target lesions in comparable synthetic CT examinations. New lesions raise separate alerts, and overall response is outside the prototype specification.
- Use one evidence-backed extraction schema and a patient-disjoint evaluation with held-out templates. Evaluate extraction, longitudinal matching, and deterministic RECIST calculations independently.

## Next task

Day 03 — Synthetic dataset generation. Build the reproducible French report corpus, patient-level splits, annotations, and dataset card once requested.
