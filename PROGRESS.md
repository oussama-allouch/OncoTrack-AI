# OncoTrack AI progress

## Current day

Day 03 — Synthetic dataset generation. Completed on 2026-12-11. The reproducible French corpus contains 100 fictional patients, 405 annotated examinations, and 210 longitudinal lesions.

## Completed

- Initialized the monorepo and established the 20-day roadmap, development instructions, changelog, and daily logs.
- Configured React, TypeScript, Vite, Tailwind CSS, FastAPI, and PostgreSQL with locked application dependencies.
- Added API liveness and authenticated database readiness checks, Swagger UI, and a browser status page with retry.
- Configured Dockerfiles, Compose health checks, local environment settings, and Git exclusions.
- Published Day 01 commit `9a8073f` on the authorized GitHub `master` branch. The browser, FastAPI, and PostgreSQL ran together natively on Windows on Day 01.
- Reviewed the original RECIST 1.1 guideline, the RECIST Committee clarifications, and the EORTC FAQ. Specified the French medical vocabulary, evidence spans, extraction schema, and expected outcomes for extraction and target-lesion scenarios. See the [Day 02 research protocol](docs/research/protocole-scientifique.md).
- Generated 242 TXT reports, 122 text PDFs and 41 image-only PDFs. Produced the 60/20/20 patient splits, NER and extraction annotations, and stable lesion links. Published three training examples alongside the generator and [dataset card](data/DATASET_CARD.md).

## Test status

- On Day 03, six dataset tests passed, including schema and evidence validation across the corpus, held-out template checks, PDF format checks, and byte-for-byte repeatability with the same seed. Nine exams were manually reviewed.
- All three backend health tests, Ruff lint and format checks, ESLint, Prettier, and the TypeScript and Vite build passed.
- `docker compose config --quiet` passed again. The Day 01 [native integration and browser checks](docs/daily_logs/day_01.md) cover the live PostgreSQL connection and the browser's recovery after a database outage.

## Known issues and pending work

- The Windows Virtual Machine Platform is disabled. Verify the Compose stack on a host with a working Linux container engine. Clean-environment deployment validation remains scheduled for Day 19.
- The five report templates and simulated scans have limited diversity. OCR performance, clinical validity, and model performance remain unmeasured.
- Database models and migrations, analysis services, the dashboard, and scientific evaluation remain scheduled for later days.

## Technical decisions

- The containers target Node.js 24, Python 3.12, and PostgreSQL 18. The native startup check used Node.js 24.14.1, Python 3.13.11, and PostgreSQL 18.1.
- Vite proxies `/api` to FastAPI, and the readiness route opens a PostgreSQL connection and executes `SELECT 1`. Schema and migration work begins on Day 04.
- Compose uses a named database volume, keeps PostgreSQL inside its network, and publishes the app and API on loopback for development.
- The RECIST scope covers validated target lesions in comparable synthetic CT examinations. New lesions raise separate alerts, and overall response is outside the prototype specification.
- Use one evidence-backed extraction schema and a patient-disjoint evaluation with held-out templates. Evaluate extraction, longitudinal matching, and deterministic RECIST calculations independently.
- Keep the generated corpus local and reproducible from hashed dependencies and a seed. Use the repository examples as training samples and reserve gold lesion links for evaluation.

## Next task

Day 04 — Database implementation. Implement SQLAlchemy models, Alembic migrations, fictional seed data and database tests once requested.
