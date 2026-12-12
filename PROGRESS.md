# OncoTrack AI progress

## Current day

Day 04 — Database implementation. Completed on 2026-12-12. The PostgreSQL schema, Alembic migration and synthetic training seed were verified on a native PostgreSQL 18.1 instance.

## Completed

- Initialized the monorepo and established the 20-day roadmap, development instructions, changelog, and daily logs.
- Configured React, TypeScript, Vite, Tailwind CSS, FastAPI, and PostgreSQL with locked application dependencies.
- Added API liveness and authenticated database readiness checks, Swagger UI, and a browser status page with retry.
- Configured Dockerfiles, Compose health checks, local environment settings, and Git exclusions.
- Published Day 01 commit `9a8073f` on the authorized GitHub `master` branch. The browser, FastAPI, and PostgreSQL ran together natively on Windows on Day 01.
- Reviewed the original RECIST 1.1 guideline, the RECIST Committee clarifications, and the EORTC FAQ. Specified the French medical vocabulary, evidence spans, extraction schema, and expected outcomes for extraction and target-lesion scenarios. See the [Day 02 research protocol](docs/research/protocole-scientifique.md).
- Generated 242 TXT reports, 122 text PDFs and 41 image-only PDFs. Produced the 60/20/20 patient splits, NER and extraction annotations, and stable lesion links. Published three training examples alongside the generator and [dataset card](data/DATASET_CARD.md).
- Added 13 SQLAlchemy models and Alembic revision `0001`. Loaded 60 training patients, 246 examinations, 246 documents, 126 lesions and 509 observations. [Database design and commands](docs/architecture/base-de-donnees.md)

## Test status

- All 15 tests passed, including six database tests, three health tests and six corpus tests.
- Alembic applied `0001`, reported no schema drift and passed the upgrade and downgrade round trip in an isolated schema. The demo seed was verified twice, and both health endpoints worked with the live database.
- Ruff, ESLint, Prettier, the TypeScript and Vite build, and Docker Compose configuration validation passed. The Day 01 [native browser check](docs/daily_logs/day_01.md) covers recovery after a database outage.

## Known issues and pending work

- The Windows Virtual Machine Platform is disabled. Verify the Compose stack on a host with a working Linux container engine. Clean-environment deployment validation remains scheduled for Day 19.
- The five report templates and simulated scans have limited diversity. OCR performance, clinical validity, and model performance remain unmeasured.
- Document ingestion and OCR, analysis services, the dashboard, and scientific evaluation remain scheduled for later days.

## Technical decisions

- The containers target Node.js 24, Python 3.12, and PostgreSQL 18. The native startup check used Node.js 24.14.1, Python 3.13.11, and PostgreSQL 18.1.
- Vite proxies `/api` to FastAPI. The readiness route checks the PostgreSQL connection with `SELECT 1`. Alembic runs explicitly against the same PostgreSQL configuration.
- Compose uses a named database volume, keeps PostgreSQL inside its network, and publishes the app and API on loopback for development.
- The RECIST scope covers validated target lesions in comparable synthetic CT examinations. New lesions raise separate alerts, and overall response is outside the prototype specification.
- Use one evidence-backed extraction schema and a patient-disjoint evaluation with held-out templates. Evaluate extraction, longitudinal matching, and deterministic RECIST calculations independently.
- Keep the generated corpus local and reproducible from hashed dependencies and a seed. Use the repository examples as training samples and reserve gold lesion links for evaluation.
- Use composite foreign keys to enforce patient and examination consistency. Store synthetic measurements and reference text with distinct provenance and keep them pending review.

## Next task

Day 05 — Document processing. Implement PDF/TXT loading, OCR, text normalization and source positions once requested.
