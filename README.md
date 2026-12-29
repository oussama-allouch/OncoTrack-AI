# OncoTrack AI

**Intelligent and Explainable Longitudinal Oncology Report Analysis Using NLP, Large Language Models and Deterministic RECIST Rules.**

OncoTrack AI is an academic research prototype for longitudinal analysis of French oncology reports. It studies how to extract lesion measurements, trace them back to the source text, and compare them across examinations for human review. The project uses synthetic data.

The `v1.0.0` tag provides a fixed version for reproducing the demonstration and consulting the scientific report. [Browse v1.0.0](https://github.com/oussama-allouch/OncoTrack-AI/tree/v1.0.0)

[Final scientific report (French)](docs/FINAL_REPORT.md) · [Print edition (PDF)](output/pdf/OncoTrack-AI-rapport.pdf) · [Portfolio](docs/PORTFOLIO.md) · [Installation](docs/installation_guide.md) · [Reproduce the demo](docs/demo_guide.md) · [Final validation](docs/final_validation.md)

[Run the app](#run-the-app) · [Dashboard](#frontend-dashboard) · [Patient and document workspace](#patient-and-document-workspace) · [Explore the dataset](#synthetic-dataset) · [Set up the database](#database-migration-and-demo-data) · [Use the secure API](#secure-local-api) · [Read a document](#document-processing) · [Try regex extraction](#regex-extraction) · [Try spaCy NER](#spacy-ner) · [Try local LLM extraction](#local-llm-extraction) · [Search RECIST references](#recist-knowledge-retrieval) · [Validate an extraction](#extraction-validation-and-provenance) · [Assess target lesions](#recist-target-lesion-engine) · [Track lesions](#longitudinal-lesion-tracking) · [Résumé en français](#résumé-en-français)

## Application preview

![Dashboard of the running application with synthetic patient counts](docs/screenshots/dashboard.png)

![Longitudinal chart and target lesion RECIST assessment](docs/screenshots/recist.png)

[Patient workspace](docs/screenshots/patients.png) · [Document preview](docs/screenshots/document.png) · [Extraction and source review](docs/screenshots/analyse.png) · [Approved report](docs/screenshots/synthese.png) · [Mobile dashboard](docs/screenshots/dashboard-mobile.png)

## Architecture and research question

The application tests how well extraction methods link a lesion measurement to the right source, lesion and examination date, then asks the reviewer to confirm the observations used by the deterministic target assessment.

```mermaid
flowchart LR
    R[React / TypeScript / Tailwind] --> N[Nginx or Vite]
    N --> A[FastAPI]
    A --> S[SQLAlchemy]
    S --> P[(PostgreSQL)]
    A --> E[Document and extraction services]
```

```mermaid
flowchart LR
    D[PDF or TXT] --> T[Page text or French OCR]
    T --> X[Regex, spaCy or local LLM]
    K[Optional RECIST retrieval] -.-> X
    X --> H[Source checks and human review]
    H --> L[Longitudinal tracking and target assessment]
    L --> F[Approval and sourced PDF]
```

The held-out benchmark evaluates reference text from 76 synthetic reports, split by patient and written with two test-only templates.

| Method | JSON outputs / 76 | Mention F1 | Exact current measurements / 147 | Median attempt |
| --- | ---: | ---: | ---: | ---: |
| Regex | 76 | 99.37% | 26 | 0.79 ms |
| French spaCy NER | 76 | 92.57% | 20 | 18.49 ms |
| Qwen2.5-3B-Instruct Q4_K_M | 16 | 26.09% | 0 | 15.03 s |
| Qwen + Potion/FAISS retrieval | 13 | 13.19% | 0 | 18.84 s |

Only the spaCy statistical NER was trained in this project. The benchmark exposes weaknesses in temporal association and evidence alignment. Its latency figures are hardware-dependent and its scores do not measure OCR or clinical validity. Priority research areas include temporal links across sentences, robustness to OCR errors, and error propagation from extraction to target assessment. [Benchmark protocol and errors](docs/research/benchmark-extraction.md) · [Dataset origin and generation](data/DATASET_CARD.md) · [RECIST references](docs/FINAL_REPORT.md#références)

## Project status

| Milestone                | Available in the repository                                                                                      |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| Application foundation   | React and Tailwind service status page, FastAPI health endpoints, Swagger UI, and PostgreSQL connectivity.       |
| Research specification   | RECIST 1.1 target-lesion scope, evidence requirements, a shared JSON extraction schema, and expected test cases. |
| Synthetic dataset        | Reproducible corpus for 100 fictional patients, with 405 annotated reports and 210 tracked lesion identities.    |
| Database persistence     | 15 SQLAlchemy models, four Alembic migrations, and a repeatable demo import from the training split.             |
| Document processing      | Local TXT and PDF reading, French OCR, and page-local evidence offsets.                                          |
| Regex extraction         | French lesion, anatomy, date, and measurement extraction with page-local evidence and validation metrics.        |
| spaCy NER                | Locally trained French entity recognition with structured extraction and held-out patient validation.            |
| Local LLM extraction     | Optional structured output from a local model, with Pydantic validation and checked source citations.            |
| Medical retrieval        | French RECIST summaries, local embeddings, FAISS search, and traceable references in the RAG mode.               |
| Extraction validation    | Deterministic consistency and evidence checks, review flags, fingerprints, and optional PostgreSQL audit.        |
| RECIST target assessment | Decimal calculations for baseline, nadir, category, missing-data reasons, and separate new-lesion alerts.        |
| Longitudinal tracking    | Patient timelines, proposed lesion links, historical measurements, and ambiguity flags for review.               |
| Secure local API         | Local accounts, revocable sessions, role checks, bounded document uploads, and authenticated analysis routes.    |
| Frontend dashboard       | Responsive navigation, light and dark themes, local sign-in, live database counts, and service status.           |
| Patients and documents   | Searchable patient records, examination history, PDF/TXT import, processing status, and page previews.           |

The web interface provides a responsive research dashboard, searchable patient records, examination histories, and PDF/TXT import and preview. The backend exposes authenticated clinical and analysis endpoints. Document reading, extraction, knowledge retrieval, validation, RECIST target assessment, and longitudinal lesion tracking are also available from the command line. [Research protocol](#research-specification) · [Roadmap](PROJECT_PLAN.md) · [Project progress](PROGRESS.md) · [Day 15 verification log](docs/daily_logs/day_15.md)

## Research specification

The study compares regular expressions, medical named entity recognition (NER), local LLM extraction, and local LLM with retrieval. The four extraction modes use the same held-out reports. The protocol treats extraction, lesion matching, and experimental RECIST 1.1 target-lesion calculations as separate evaluations. [Research protocol](docs/research/protocole-scientifique.md) · [RECIST scope and test cases](docs/research/recist-1.1.md) · [Extraction contract](docs/research/contrat-extraction.md)

## Scientific benchmark

The **Benchmark** page compares the four extraction approaches on the same 76 reference texts from 20 fictional test patients. It shows output validity, lesion mention F1, exact measurements, omitted and flagged facts, latency, and failure causes. Both held-out report templates are represented. The benchmark measures extraction from normalized text and preserves failed attempts in the denominators. [Method and error analysis](docs/research/benchmark-extraction.md) · [Recorded metrics](experiments/results/extraction-test.json)

## Synthetic dataset

The reference corpus includes 242 TXT reports, 122 text PDFs, and 41 image-only PDFs for future OCR evaluation. Each annotation includes the reference text, structured observations with evidence spans, NER labels, and longitudinal lesion links.

| Split      | Fictional patients | Reports |
| ---------- | -----------------: | ------: |
| Train      |                 60 |     246 |
| Validation |                 20 |      83 |
| Test       |                 20 |      76 |

Each patient belongs to exactly one split. Two report templates are reserved for the test set. To inspect a sample before generating the corpus, open the annotated training examples. [TXT and PDF examples](data/synthetic/examples/README.md) · [Dataset card](data/DATASET_CARD.md)

Run from the repository root with a Python 3.12 or 3.13 virtual environment.

```sh
python -m pip install --require-hashes -r data/synthetic/requirements.txt
python -m data.synthetic.generate --seed 20261211
python -m unittest discover -s data/synthetic/tests -v
```

The full corpus is generated locally in `data/generated/`. Look in `manifest.json` for counts, `annotations/reports.jsonl` for labels, and `splits/` for patient assignments. Use `--output` with a new directory to repeat the generation.

## Architecture

```mermaid
flowchart LR
    Browser --> Frontend[React and Vite]
    Frontend -->|/api proxy| Backend[FastAPI]
    Backend -->|Authenticated readiness query| Database[(PostgreSQL)]
```

| Directory         | Contents                                                                                   |
| ----------------- | ------------------------------------------------------------------------------------------ |
| `frontend/`       | React and TypeScript web client with Vite and Tailwind CSS.                                |
| `backend/`        | FastAPI service, SQLAlchemy models, Alembic migration, and backend tests.                  |
| `data/synthetic/` | Dataset generator, locked dependencies, validation tests, and published training examples. |
| `docs/`           | Research specifications, planned architecture, and daily logs.                             |

The diagram shows the running service foundation. [Planned analysis architecture](docs/architecture/analyse-longitudinale.md)

## Run the app

Use [Docker Compose](#start-with-docker-compose) with a working Linux container engine, or follow the [native Windows setup](#start-locally-on-windows). Both paths expose the web app on port `5173` and the API on port `8000` by default. To populate PostgreSQL with the synthetic training data, follow the [database setup](#database-migration-and-demo-data) after startup.

### Start with Docker Compose

With a working Docker Linux engine and the Compose plugin, copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` to a local development password. Run the following commands from the repository root.

```sh
docker compose config --quiet
docker compose up --build --wait
docker compose ps --all
```

The `migrate` service applies Alembic migrations once before FastAPI starts. Expect `migrate` to exit with code 0 and the other services to become healthy. Nginx serves the built frontend and forwards API requests to FastAPI on the same origin. The service panel should display **Services opérationnels**.

Create an account using the interactive password prompt.

```sh
docker compose exec backend python -m app.users research-admin --role admin
```

Use `FRONTEND_PORT` and `BACKEND_PORT` in `.env` to select different loopback ports. PostgreSQL stays inside the Compose network. Run `docker compose down` to stop the stack and retain the database volume. [Web app](http://127.0.0.1:5173) · [Swagger UI](http://127.0.0.1:5173/docs) · [Deployment checks](docs/architecture/integration-deploiement.md)

A clean Compose startup was verified on a fresh PostgreSQL 18 volume. Alembic applied all four migrations before FastAPI started. [Day 19 verification](docs/daily_logs/day_19.md)

### Start locally on Windows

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

## Frontend dashboard

After starting the services and provisioning a local account, sign in on the dashboard at `http://127.0.0.1:5173`. Apply the [database migrations](#database-migration-and-demo-data) first when running natively. The frontend provides a French research workspace with a responsive sidebar, light and dark themes, service status, and four live counters from PostgreSQL.

| Indicator   | Source                       | Verified demo count |
| ----------- | ---------------------------- | ------------------: |
| Patients    | Stored patient records       |                  60 |
| Examens     | Stored examinations          |                 246 |
| Documents   | Medical document records     |                 246 |
| Extractions | All recorded extraction runs |                   1 |

These counts were observed during the Day 14 browser verification after loading the synthetic training dataset and running one Regex extraction through the API. Your dashboard reflects the current contents of your own database.

The dashboard handles locked, loading, empty, error, and populated states. Its bar chart represents the current totals provided by `GET /api/v1/stats`. Sign-in uses the locally provisioned account and the token stays in memory until logout, expiration, or a full page reload. The theme preference is saved in the browser. [Frontend architecture and verification](docs/architecture/frontend-dashboard.md)

Use **Actualiser** to refresh the statistics and service checks, **État des services** to inspect API and database availability, and **Mon compte** to check your role or sign out. The theme control is available in the header, including on mobile. Navigation was verified in Microsoft Edge at widths from 320 to 1440 pixels. [Day 14 browser checks](docs/daily_logs/day_14.md)

## Patient and document workspace

Sign in with a local account and open **Patients**, **Examens**, or **Documents** in the sidebar.

1. Search for a patient by code or oncology context. Administrators can create a synthetic patient and edit the context.
2. Open the examination history. Administrators can register an examination with its date, modality, optional slice thickness, and baseline designation.
3. Open **Voir les documents** for an examination, select or drop a PDF/TXT (up to 20 MiB), and import it. The interface shows actual transfer progress followed by the server's processing stage.
4. Open **Aperçu** to view a rendered PDF page or the normalized text. Page identity, reading method, status, and source fingerprint are preserved. **Télécharger l’original** retrieves the verified source file.

Both administrators and reviewers can consult the records and import documents. The backend validates every upload and produces bounded PNG previews for PDF pages. [Patient/document architecture and routes](docs/architecture/patients-documents.md)

### Try a synthetic report

The repository includes three annotated training documents that can be opened through the workspace after associating them with their corresponding synthetic examination.

| Sample                                                  | What to inspect                              |
| ------------------------------------------------------- | -------------------------------------------- |
| [TXT report](data/synthetic/examples/DOC-P051-E02.txt)  | Normalized text and mixed measurement units. |
| [Digital PDF](data/synthetic/examples/DOC-P014-E02.pdf) | Rendered pages and the extracted text layer. |
| [Scanned PDF](data/synthetic/examples/DOC-P006-E02.pdf) | Page image and French OCR output.            |

During import, the transfer percentage measures the bytes sent by the browser. The subsequent processing indicator remains active until the API responds. If the wait is interrupted, refresh the document list to check the stored status before trying the import again.

**Verified on Day 15** — 200 backend, corpus and experiment tests and 15 frontend tests passed. A native Microsoft Edge session verified the patient forms, real PDF/TXT imports, French OCR, original downloads, role permissions, and responsive layouts. [Verification details](docs/daily_logs/day_15.md)

## Analysis workspace

Open **Analyses IA** to run an extraction and verify its values against highlighted passages. Save a versioned review before selecting the validated observations and confirming correspondences in **Suivi RECIST**. [Day 16 verification](docs/daily_logs/day_16.md)

## Sourced summaries and PDF export

Select **Créer un pré-compte rendu** on a validated extraction or a calculated RECIST result. In **Synthèses**, compare the draft with the numbered source excerpts and record a reason for approval or rejection. **Télécharger le PDF** exports an approved summary with its citations and review decision. The summaries use synthetic data and deterministic templates. [Report workflow and API](docs/architecture/syntheses.md)

## Health API

| Route                      | Success response                                | Purpose                                                                                       |
| -------------------------- | ----------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `GET /api/v1/health`       | `200` with `{"status":"ok"}`                    | Check whether FastAPI responds independently of PostgreSQL.                                   |
| `GET /api/v1/health/ready` | `200` with `{"status":"ready","database":"ok"}` | Run `SELECT 1` using the configured PostgreSQL credentials. A database failure returns `503`. |

With the default API port, inspect the readiness response using `curl -i http://127.0.0.1:8000/api/v1/health/ready`. In Windows PowerShell, use `curl.exe`.

## Database migration and demo data

With PostgreSQL running, set `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` for the target database. From `backend/` with its virtual environment active, apply the migrations, confirm revision `0004` is current, and compare the database schema with the models.

```sh
python -m alembic upgrade head
python -m alembic current
python -m alembic check
```

Generate the [reference corpus](#synthetic-dataset) first, then run the seed command from `backend/`.

```sh
python -m app.seed --dataset ../data/generated
```

For seed `20261211`, the training import contains **60 patients, 246 examinations, 246 documents, 126 lesions, and 509 observations**. The first run returns `"inserted": true`. Running it again with the same corpus returns `"inserted": false` and the same counts. The observations retain their synthetic provenance and `pending` review status. [Schema, Compose commands, and PostgreSQL tests](docs/architecture/base-de-donnees.md)

The Day 04 verification on PostgreSQL 18.1 covered migration, rollback, schema consistency, and repeated imports. The backend and corpus test run passed all 15 tests. [Verification results](docs/daily_logs/day_04.md)

## Secure local API

After migrating the database, create local accounts from `backend/` with interactive password prompts.

```sh
python -m app.users local-admin --role admin
python -m app.users local-reviewer --role reviewer
```

Open [Swagger UI](http://127.0.0.1:8000/docs), use `POST /api/v1/auth/login`, then authorize with the returned bearer token. Sessions expire after one hour and can be revoked with `POST /api/v1/auth/logout`.

| Workflow         | Protected endpoint                                |
| ---------------- | ------------------------------------------------- |
| Manage patients  | `/api/v1/patients`                                |
| List exams       | `/api/v1/patients/{patient_id}/examinations`      |
| Import PDF/TXT   | `/api/v1/examinations/{examination_id}/documents` |
| Extract/validate | `/api/v1/documents/{document_id}/extractions`     |
| Build timeline   | `/api/v1/patients/{patient_id}/timeline`          |
| Search knowledge | `/api/v1/knowledge/search`                        |
| Calculate RECIST | `/api/v1/analysis/recist`                         |

The API enforces administrator permissions for patient and examination management, validates raw PDF/TXT uploads, and preserves source bytes, page offsets and extraction audit information. The optional analysis models are configured on the server. [API contract, role matrix, upload example, and configuration](docs/architecture/api-securisee.md)

### Try the API with a synthetic report

1. Sign in with an administrator account and create the patient `P051` with an examination dated `2024-05-23`.
2. Upload [DOC-P051-E02.txt](data/synthetic/examples/DOC-P051-E02.txt) to that examination using its raw bytes, `X-Filename: DOC-P051-E02.txt` and `Content-Type: text/plain`.
3. Read the document's normalized pages with `GET /api/v1/documents/{document_id}/text`.
4. Submit `{"method":"regex"}` to `POST /api/v1/documents/{document_id}/extractions` to obtain the structured observations, validation flags, and audit reference.

The Day 13 native HTTP verification recovered a current lesion measurement of 47 mm with both Regex and spaCy. On a separate short synthetic report, the local LLM and LLM+RAG each recovered 12 mm, with three knowledge citations in the RAG result. These observations remained flagged for human review. The complete test suite passed 198 tests. [Verification log](docs/daily_logs/day_13.md)

## Document processing

Run the three committed examples from `backend/` with its virtual environment active and the backend requirements installed. The TXT and text PDF examples use the Python dependencies. For the scanned PDF, verify that `tesseract --list-langs` includes `fra`. [Tesseract setup](docs/architecture/traitement-documents.md#exécuter-sur-les-exemples-synthétiques)

```sh
python -m app.document_processing ../data/synthetic/examples/DOC-P051-E02.txt
python -m app.document_processing ../data/synthetic/examples/DOC-P014-E02.pdf
python -m app.document_processing ../data/synthetic/examples/DOC-P006-E02.pdf
```

The CLI emits JSON with raw and normalized text, the reading method (`txt`, `pdf_text`, or `ocr` for these examples), and line offsets. For the text PDF example, calling `ProcessedPage.evidence(456, 461)` on its first page yields this excerpt. Offsets start at zero, and `end` is exclusive.

```json
{ "page": 1, "start": 456, "end": 461, "text": "45 mm" }
```

If a PDF contains an incomplete selectable text layer, add `--force-ocr` to reread its pages with Tesseract. [Output fields and processing limits](docs/architecture/traitement-documents.md)

### Training corpus check

All 246 synthetic training reports produced text. Exact agreement here means the entire normalized text matched its reference, including line breaks.

| Format                      | Reports read | Exact matches |
| --------------------------- | -----------: | ------------: |
| TXT                         |          147 |           147 |
| Text PDF                    |           74 |            74 |
| Scanned PDF with French OCR |           25 |             3 |

The scanned results show why OCR excerpts need review. This comparison covered the training split with Tesseract 5.5.0 and the French `tessdata_fast` 4.1.0 model. Evaluation on the held-out split is planned. [Day 05 test results](docs/daily_logs/day_05.md)

## Regex extraction

From `backend/` with its virtual environment active, run the baseline on a synthetic report.

```sh
python -m app.extraction ../data/synthetic/examples/DOC-P051-E02.txt
```

The JSON includes dates, organs, locations, current and historical measurements in millimeters, and text evidence. In the first lesion of the example above, the extractor converts `4,7 cm` to `47 mm` and associates `48 mm` with the previous examination. This excerpt shows how the current value is linked to the input TXT. A TXT evidence span uses `page: null`.

```json
{
  "organ": "liver",
  "location": "segment VI",
  "current_size_mm": 47,
  "previous_size_mm": 48,
  "source_evidence": {
    "current_size_mm": {
      "page": null,
      "start": 189,
      "end": 222,
      "text": "Actuellement : 4,7 cm (grand axe)"
    }
  }
}
```

### Reproduce the validation results

From the repository root, use a virtual environment with the backend and dataset dependencies installed and the [generated corpus](#synthetic-dataset) available.

```sh
python -m experiments.scripts.evaluate_regex --dataset data/generated
```

| Validation result                |     Count |
| -------------------------------- | --------: |
| Reports with schema-valid output |   83 / 83 |
| Matched lesion mentions          | 170 / 170 |
| Exact current measurements       | 159 / 159 |
| Exact historical measurements    | 115 / 115 |

The initial evaluation used normalized reference text and template families shared with training. A separate benchmark covers the reserved test templates. The impact of OCR on extraction accuracy remains open. [Validation method](docs/research/baseline-regex.md) · [Validation metrics](experiments/results/regex-validation.json) · [Held-out benchmark](docs/research/benchmark-extraction.md)

## spaCy NER

Generate the [synthetic corpus](#synthetic-dataset), activate the backend virtual environment, and run these commands from the repository root. The CPU training command writes the model and spaCy corpora locally under `experiments/artifacts/ner/`.

```sh
python -m pip install --require-hashes -r backend/requirements.txt -r backend/requirements-ner.txt
python -m experiments.scripts.train_ner --dataset data/generated
```

From `backend/`, run the saved model on a [synthetic PDF from the training split](data/synthetic/examples/DOC-P014-E02.pdf). The result uses the same extraction schema and evidence coordinates as the regex baseline.

```sh
python -m app.extraction ../data/synthetic/examples/DOC-P014-E02.pdf --ner-model ../experiments/artifacts/ner/model
```

| Reported lesion | Presence  | Current size | Previous size |
| --------------- | --------- | -----------: | ------------: |
| `R2`            | `present` |        17 mm |         17 mm |
| `R1`            | `absent`  |       `null` |         45 mm |

The report describes `R1` as having disappeared and still provides its previous measurement. The evidence for that measurement uses offsets 436–473 (end exclusive) in the normalized text of page 1. The output has `validation_status: pending` for human review.

On 83 synthetic validation reports from 20 patients, the model matched all 1,446 annotated entities by exact label and span (micro F1 of 1.000). All 83 structured outputs passed schema validation. The validation reports share template families with training. [spaCy NER method](docs/research/ner-spacy.md) · [Recorded metrics](experiments/results/ner-validation.json)

## Local LLM extraction

Start a local model server with JSON Schema support at `/v1/chat/completions`. For example, run `llama-server` with a local GGUF checkpoint and an alias.

```sh
llama-server --model path/to/model.gguf --alias oncotrack-local --host 127.0.0.1 --port 8080 --ctx-size 8192
```

In PowerShell, activate the backend virtual environment and run from `backend/`.

```powershell
$env:ONCOTRACK_LLM_MODEL = 'oncotrack-local'
$sample = Join-Path ([IO.Path]::GetTempPath()) "oncotrack-llm-$([guid]::NewGuid()).txt"
Set-Content -LiteralPath $sample -Encoding Ascii -Value 'Nodule pulmonaire mesurant 12 mm.'
python -m app.extraction $sample --llm
```

With Qwen2.5-3B-Instruct Q4_K_M, the short example produced this excerpt from `lesions[0]`.

```json
{
  "organ": "lung",
  "current_size_mm": 12.0,
  "current_axis": "unknown",
  "requires_review": true
}
```

`source_evidence.current_size_mm` locates the measurement in the normalized report. The sample gives a size but leaves the measurement axis unspecified, so the result flags the lesion for review. To try a complete synthetic report, use `../data/synthetic/examples/DOC-P051-E02.txt` in place of `$sample`.

This mode sends normalized page text to the loopback server. Pydantic checks the draft, then the extractor resolves exact quotes and checks each cited size against its value and unit. Fields without citations remain unknown. A valid output uses the shared schema and remains pending human review. The command reports invalid responses on standard error. Regex remains the default CLI mode. [Configuration, checks, and limits](docs/research/extraction-llm.md)

## RECIST knowledge retrieval

Install the optional retrieval dependencies and download the pinned embedding model from the repository root. [Setup commands](docs/research/rag.md#installation)

From `backend/`, query the curated RECIST corpus with local embeddings and FAISS.

```sh
python -m app.knowledge "Quel diamètre utiliser quand des adénopathies confluent ?" --model ../experiments/artifacts/rag/potion-multilingual-128M
```

With the local LLM running and `$sample` set as in the example above, run extraction with retrieval.

```powershell
python -m app.extraction $sample --rag-model ../experiments/artifacts/rag/potion-multilingual-128M
```

The `extraction` object follows the shared schema, and `source_evidence` points to passages in the patient report. The same response lists the references supplied to the model in `knowledge_citations`. The 12 mm example returned this citation excerpt.

```json
{
  "chunk_id": "recist-2009/axes/0",
  "heading": "Axes et mesures des lésions non ganglionnaires",
  "locator": "Sections 3.1.1 et 4.2",
  "url": "https://recist.eortc.org/recist/wp-content/uploads/sites/14/2025/12/RECISTGuidelines.pdf"
}
```

Use `locator` to find the relevant sections in the publication. [Corpus and verification](docs/research/rag.md)

## Extraction validation and provenance

From `backend/`, run the extraction with its deterministic checks. The same `--validate` flag works with the spaCy, LLM, and RAG modes.

```sh
python -m app.extraction ../data/synthetic/examples/DOC-P051-E02.txt --validate
```

To check a previously exported extraction JSON against the original document, use `--validate-json path/to/extraction.json`. The `validation` object provides field-specific issues, lesion review flags, and fingerprints of the original file, normalized text, and extraction.

| Validation status | Meaning                                                              |
| ----------------- | -------------------------------------------------------------------- |
| `pending`         | The deterministic checks found no issues.                            |
| `review_required` | The checks identified uncertainty or missing information.            |
| `invalid`         | At least one error requires correction. The CLI returns exit code 2. |

In a synthetic example, the source evidence reads `3,5 cm grand axe`, which corresponds to 35 mm. If the extraction reports 3.5 mm, the validator returns this issue.

```json
{
  "code": "measurement_mismatch",
  "path": "lesions[0].current_size_mm",
  "severity": "error",
  "message": "The numeric value in millimeters differs from the cited measurement."
}
```

Human review remains pending for every outcome. Add `--audit-db` with the migrated PostgreSQL database configured to persist the validation event. [Validation and audit guide](docs/research/validation-extraction.md)

## RECIST target-lesion engine

From `backend/`, assess the synthetic case with simulated selection and review attestations.

```sh
python -m app.recist ../data/synthetic/examples/recist-assessment.json
```

| Result               |         Value |
| -------------------- | ------------: |
| Baseline target sum  |        100 mm |
| Prior nadir          |         50 mm |
| Current target sum   |         60 mm |
| Change from baseline |          −40% |
| Change from nadir    | +20% (+10 mm) |
| Target category      |          `PD` |

The engine applies the RECIST 1.1 target progression criteria against the prior nadir. Its output includes the arithmetic, rule, cited measurements, and review status. Overall response also depends on new lesions and non-target disease. [Engine input, result format, and scope](docs/research/moteur-recist.md)

## Longitudinal lesion tracking

From `backend/`, build a patient timeline from three structured synthetic extraction results.

```sh
python -m app.longitudinal ../data/synthetic/examples/longitudinal-tracking.json
```

| Patient P051 | 2024-03-21 | 2024-05-23 | 2024-07-24 |
| ------------ | ---------: | ---------: | ---------: |
| Segment II   |      24 mm |      24 mm |      24 mm |
| Segment VI   |      48 mm |      47 mm |      48 mm |

The service proposes associations using explicit lesion markers, anatomical location and, when needed, a comparable historical measurement. It flags ambiguous matches, retains the original evidence and calculates measurement changes for comparable adjacent observations. Every proposed link requires human review.

For example, the segment VI lesion decreases by 1 mm (−2.08%) between March and May, then increases by 1 mm (+2.13%) between May and July. The output includes the following information for review.

- `timeline` contains examinations in chronological order, with each observation and its source evidence.
- `tracks` contains the proposed lesion histories linked to their original documents.
- `change` records the reference observation, measurement differences and reasons why a comparison may be unavailable.

On the annotated structured validation inputs (20 synthetic patients, 83 reports), the exact predecessor-link precision was 96.77%, recall 93.75% and F1 95.24%. The held-out test split remains reserved. [Tracking guide and evaluation](docs/research/suivi-longitudinal.md)

After generating the reference dataset, reproduce these metrics from the repository root.

```sh
python -m experiments.scripts.evaluate_tracking
```

[Published validation metrics](experiments/results/tracking-validation.json)

## Development checks

Run the backend commands from `backend/` with its virtual environment available.

```sh
python -m pip install --require-hashes -r requirements.txt -r requirements-dev.txt
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

Set `ONCOTRACK_TEST_POSTGRES_DB` to enable the PostgreSQL integration tests. The tests create isolated schemas in that database using the configured PostgreSQL connection.

Run the frontend commands from `frontend/`.

```sh
npm ci
npm test
npm run lint
npm run format:check
npm run build
```

The GitHub Actions workflow runs both suites and tests a fresh Compose deployment in Chromium. From the repository root, the browser check can also be run locally with a Linux Docker engine and Python 3.12.

```sh
python -m pip install --require-hashes -r backend/requirements.txt -r tests/e2e/requirements.txt
python -m playwright install chromium
python tests/e2e/workflow.py
```

The test creates a temporary stack and database with synthetic records, then removes their containers, network and volume. [Integration workflow](.github/workflows/integration.yml) · [Test coverage and deployment scope](docs/architecture/integration-deploiement.md)

The v1.0.0 GitHub Actions run passed 206 Python tests, 22 frontend tests, and the Chromium workflow from document import and French OCR through human review, target-lesion RECIST assessment, and export of an approved PDF with source references. [GitHub Actions results](https://github.com/oussama-allouch/OncoTrack-AI/actions/runs/52573688998)

## Medical scope

Research and educational prototype. Not clinically validated. Not intended for diagnosis or treatment decisions.

The report templates and simulated scans cover a limited range of clinical phrasing and image quality. The documented OCR check covers synthetic training reports, while the held-out extraction benchmark uses reference text. Performance on real clinical documents remains unmeasured. [Dataset limitations](data/DATASET_CARD.md#vérifications-et-limites)

The viewer displays report pages. DICOM volumes, image segmentation and overall RECIST response are outside this research scope. Use fictional cases in the local workspace and treat original PDF files and metadata as sensitive. [Privacy and security](docs/final_validation.md#revue-défensive)

## Résumé en français

OncoTrack AI est un prototype académique consacré à l’analyse et au suivi longitudinal des comptes rendus oncologiques. Les modes Regex, NER spaCy et LLM local extraient des observations associées à leur texte source. Le mode RAG fournit au LLM des passages RECIST avec leurs références. Le corpus synthétique reproductible permet d’évaluer l’extraction sur des patients distincts. [Fiche du corpus](data/DATASET_CARD.md) · [Pipeline RAG](docs/research/rag.md)

Le suivi longitudinal rapproche les lésions entre examens, calcule les écarts de mesure comparables et conserve les correspondances incertaines pour la relecture humaine. [Guide du suivi longitudinal](docs/research/suivi-longitudinal.md)

L’API locale protège l’accès aux patients synthétiques avec des comptes et sessions révocables, contrôle les imports PDF/TXT et relie les services d’analyse et leurs preuves. [Documentation de l’API](docs/architecture/api-securisee.md)

Le tableau de bord responsive affiche les vrais décomptes de PostgreSQL après connexion, avec une navigation en français, des thèmes clair et sombre et des états de chargement et d’erreur. [Architecture du frontend](docs/architecture/frontend-dashboard.md)

Les rubriques Patients, Examens et Documents permettent de gérer les dossiers synthétiques, consulter la chronologie, importer un compte rendu et vérifier son aperçu PDF ou son texte normalisé. [Guide des dossiers](docs/architecture/patients-documents.md)

Pour essayer l'importation et comparer les modes de lecture, trois comptes rendus synthétiques annotés sont disponibles dans le dépôt. [Exemples de documents](data/synthetic/examples/README.md)

La rubrique **Synthèses** permet de relire un pré-compte rendu avec ses extraits justificatifs, de motiver la décision et de télécharger le PDF après approbation. [Guide des synthèses](docs/architecture/syntheses.md)

## Author

Oussama Allouch, Master's student in Artificial Intelligence and Data Science, Faculty of Sciences and Techniques of Tangier, Morocco.
