# OncoTrack AI progress

## Current day

Day 01 — Project initialization. Completed on 2026-12-09. The browser, FastAPI, and PostgreSQL ran together on Windows. Docker Compose passed configuration validation. Container startup remains unverified on this host.

## Completed

- Initialized the monorepo and established the 20-day roadmap, development instructions, changelog, and daily logs.
- Configured React, TypeScript, Vite, Tailwind CSS, FastAPI, and PostgreSQL with locked application dependencies.
- Added API liveness and authenticated database readiness checks, Swagger UI, and a browser status page with retry.
- Configured Dockerfiles, Compose health checks, local environment settings, and Git exclusions.

## Test status

- Three backend health tests passed. Ruff lint and format checks and the Python dependency check passed.
- The frontend installed from its lock file and passed ESLint, Prettier, and the TypeScript and Vite build.
- Native PostgreSQL 18.1, FastAPI, and the Vite proxy returned the expected health responses. Swagger and OpenAPI responded successfully.
- A Playwright smoke check in Microsoft Edge passed at a mobile viewport. It covered readiness, a real PostgreSQL outage, continued API liveness, and recovery after retry.
- `docker compose config --quiet` passed. Docker Desktop could not start its Linux engine on this host.

## Known issues and pending work

- The Windows Virtual Machine Platform is disabled. Verify the Compose stack on a host with a working Linux container engine. Clean-environment deployment validation remains scheduled for Day 19.
- The local repository has no authorized GitHub remote configured.
- Domain specifications, synthetic data, database models and migrations, analysis services, and the dashboard are scheduled for later days.

## Technical decisions

- The containers target Node.js 24, Python 3.12, and PostgreSQL 18. The native startup check used Node.js 24.14.1, Python 3.13.11, and PostgreSQL 18.1.
- Vite proxies `/api` to FastAPI, and the readiness route opens a PostgreSQL connection and executes `SELECT 1`. Schema and migration work begins on Day 04.
- Compose uses a named database volume, keeps PostgreSQL inside its network, and publishes the app and API on loopback for development.

## Next task

Day 02 — Medical research and specification. Review the official RECIST 1.1 references and define the supported scope, vocabulary, extraction schema, and test scenarios once requested.
