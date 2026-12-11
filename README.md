# OncoTrack AI

**Intelligent and Explainable Longitudinal Oncology Report Analysis Using NLP, Large Language Models and Deterministic RECIST Rules.**

OncoTrack AI is an academic research prototype for transforming synthetic radiology reports into traceable information that a human reviewer can compare across examinations. The planned study compares regex, medical NER, LLM extraction, and LLM extraction with retrieval and deterministic validation on the same held-out reports.

The Day 01 foundation includes a React and Tailwind service status page, a FastAPI health API with Swagger, and PostgreSQL. See [the roadmap](PROJECT_PLAN.md) and [verified progress](PROGRESS.md).

## Research specification

Day 02 defines how the four extraction methods will be compared and how source evidence, longitudinal associations, and an experimental RECIST 1.1 target-lesion assessment will be evaluated. The specification and test scenarios are written in French. [Research protocol](docs/research/protocole-scientifique.md) · [RECIST scope and test cases](docs/research/recist-1.1.md) · [Extraction contract](docs/research/contrat-extraction.md) · [Planned analysis architecture](docs/architecture/analyse-longitudinale.md)

## Synthetic dataset

Day 03 provides a reproducible French corpus of 405 annotated reports for 100 fictional patients, including 41 image-only PDFs for future OCR evaluation. The patient-level train, validation, and test splits contain 60, 20, and 20 patients respectively. Two report templates are exclusive to the test split.

Run from the repository root with a Python 3.12 or 3.13 virtual environment.

```sh
python -m pip install --require-hashes -r data/synthetic/requirements.txt
python -m data.synthetic.generate --seed 20261211
python -m unittest discover -s data/synthetic/tests -v
```

The full corpus is generated locally in `data/generated/`. Use `--output` and a new directory for a second run. [Dataset card](data/DATASET_CARD.md) · [Annotated TXT and PDF examples](data/synthetic/examples/README.md)

## Architecture

```mermaid
flowchart LR
    Browser --> Frontend[React and Vite]
    Frontend -->|/api proxy| Backend[FastAPI]
    Backend -->|Authenticated readiness query| Database[(PostgreSQL)]
```

`frontend/` contains the web client and its npm lock file. `backend/` contains the API, tests, and hash-pinned Python requirements. `docs/` contains the development logs. The roadmap introduces dataset, experiment, and service directories as their features land.

## Start with Docker Compose

With Docker and the Compose plugin running, copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` to a local development password. Then run from the repository root.

```sh
docker compose config --quiet
docker compose up --build --wait
docker compose ps
```

Open [the web app](http://127.0.0.1:5173) and confirm that it displays **FastAPI and PostgreSQL are ready.** Open [Swagger UI](http://127.0.0.1:8000/docs) to explore the API. `FRONTEND_PORT` and `BACKEND_PORT` in `.env` select the host ports. PostgreSQL is available within the Compose network and its data persists in a named volume. Run `docker compose down` to stop the stack.

## Start locally on Windows

Use Node.js 24, Python 3.12 or 3.13, and a local PostgreSQL 18 instance. Provision an empty development database and a login for the application. The following PowerShell commands assume a database and login named `oncotrack`; set the variables to match your instance.

From the repository root, start the API in one terminal.

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
$env:POSTGRES_HOST = '127.0.0.1'
$env:POSTGRES_PORT = '5432'
$env:POSTGRES_USER = 'oncotrack'
$env:POSTGRES_DB = 'oncotrack'
$password = Read-Host 'PostgreSQL development password' -AsSecureString
$env:POSTGRES_PASSWORD = [pscredential]::new($env:POSTGRES_USER, $password).GetNetworkCredential().Password
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

From the repository root, start the frontend in another terminal.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

The URLs match the Compose setup. If you use a different local API port, set `API_PROXY_TARGET` in the frontend terminal before starting Vite.

## Health API

| Route | Behavior |
| --- | --- |
| `GET /api/v1/health` | Returns HTTP 200 when FastAPI is running. |
| `GET /api/v1/health/ready` | Runs `SELECT 1` using the configured PostgreSQL credentials. Returns HTTP 200 on success or HTTP 503 when the database check fails. |

## Development checks

Run the backend commands from `backend/` with its virtual environment available.

```sh
python -m pip install --require-hashes -r requirements.txt -r requirements-dev.txt
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

Run the frontend commands from `frontend/`.

```sh
npm ci
npm run lint
npm run format:check
npm run build
```

## Medical scope

Research and educational prototype. Not clinically validated. Not intended for diagnosis or treatment decisions.

## Résumé en français

OncoTrack AI est un prototype académique consacré à l’analyse intelligente et au suivi longitudinal des comptes rendus oncologiques par NLP, LLM et règles RECIST. Le corpus synthétique reproductible fournit les comptes rendus de test pour la future comparaison des quatre méthodes d’extraction. [Fiche du corpus](data/DATASET_CARD.md)

## Author

Oussama Allouch, Master's student in Artificial Intelligence and Data Science, Faculty of Sciences and Techniques of Tangier, Morocco.
