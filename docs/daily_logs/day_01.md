# Day 01 — Project initialization

**Date** 2026-12-09

## Objectives

Initialize Git and the monorepo, build the web and API foundations, configure PostgreSQL and Compose, and verify service startup.

## Implemented functionality

- A React and Tailwind page checks FastAPI and PostgreSQL via the Vite proxy and supports retry.
- FastAPI exposes independent liveness and database readiness endpoints, plus Swagger and OpenAPI documentation. Readiness executes `SELECT 1` with the configured PostgreSQL credentials.
- Docker Compose defines the browser-facing frontend, backend, and database services, with startup dependencies and a persistent PostgreSQL volume. The backend and frontend images run as non-root users.

## Files added

- Repository setup in `.gitattributes`, `.gitignore`, `.env.example`, `LICENSE`, and `docker-compose.yml`.
- Frontend code and tooling in `frontend/`, including the Dockerfile and npm lock file.
- API, health tests, Python requirements, and container configuration in `backend/`.
- Documentation in `README.md`, `AGENTS.md`, `PROJECT_PLAN.md`, `PROGRESS.md`, `CHANGELOG.md`, and this log.

## Verification

| Command or check | Actual result |
| --- | --- |
| `python -m pip install --require-hashes -r requirements.txt -r requirements-dev.txt` and `python -m pip check` | Passed with Python 3.13.11. Linux x86-64 runtime wheels for Python 3.12 also resolved against the runtime lock and hashes. |
| `python -m pytest` | Three tests passed. Covered liveness, readiness, and an unavailable database. |
| `python -m ruff check .` and `python -m ruff format --check .` | Passed. |
| `npm ci`, `npm run lint`, `npm run format:check`, and `npm run build` | All passed with Node.js 24.14.1. |
| Native startup with `initdb`, `pg_ctl`, `psql`, `python -m uvicorn app.main:app`, and `npm run dev` | Passed using an isolated, password-authenticated PostgreSQL 18.1 cluster. Confirmed the Vite proxy, Swagger UI, and OpenAPI schema. |
| Playwright smoke check in Microsoft Edge | Passed at a 390-pixel viewport. The UI reported readiness, displayed the unavailable state when PostgreSQL was stopped, then recovered on retry. The API continued to return HTTP 200 for liveness and returned HTTP 503 for readiness during the outage. |
| `docker compose config --quiet` | Passed. |
| `docker compose up --build --wait --wait-timeout 120` | Blocked before image inspection. Docker returned HTTP 500 and reported that Windows Virtual Machine Platform was disabled. The container build and startup remain unverified. |

## Remaining limitations

- Docker Compose runtime verification requires a working Linux container engine. Clean deployment validation is scheduled for Day 19.
- No GitHub remote was configured. To connect an authorized repository, run `git remote add origin <authorized-repository-url>` and `git push -u origin master`.
- The repository carries a copyright notice pending the author's choice of a distribution license.

## Commit reference

Resolve the Day 01 commit hash with `git log -1 --format=%H -- docs/daily_logs/day_01.md` from the repository root.
