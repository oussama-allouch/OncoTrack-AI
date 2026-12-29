# OncoTrack AI project plan

Oussama Allouch is developing an academic research prototype for traceable longitudinal oncology report analysis using synthetic data. Implement the days in order and start each day only when explicitly requested.

## Development roadmap

### DAY 01 — Project initialization

Initialize the monorepo.

Create the React, Tailwind CSS and FastAPI foundations.

Configure Docker Compose and PostgreSQL.

Create README, AGENTS, PROJECT_PLAN, PROGRESS and CHANGELOG.

Configure `.gitignore` and `.env.example`.

Verify frontend, backend and database startup.

Commit: `chore: initialize OncoTrack AI project`

### DAY 02 — Medical research and specification

Study official RECIST 1.1 references.

Define the medical vocabulary and supported scope.

Write the research question, objectives, architecture and limitations.

Define the information extraction schema and test scenarios.

Commit: `docs: document oncology domain and RECIST requirements`

### DAY 03 — Synthetic dataset generation

Implement a reproducible synthetic dataset generator.

Generate fictional patients, examinations, lesions and reports.

Create JSON annotations and patient-level dataset splits.

Generate PDF and TXT examples.

Create a dataset card.

Validate a sample of generated reports.

Commit: `feat: generate synthetic oncology dataset`

### DAY 04 — Database implementation

Implement SQLAlchemy models and relationships.

Configure Alembic migrations.

Create seed scripts.

Test database operations.

Commit: `feat: implement oncology database schema`

### DAY 05 — Document processing

Implement PDF and TXT loading.

Implement OCR for scanned documents.

Normalize extracted text.

Preserve source page and text positions.

Test document extraction on representative synthetic examples.

Commit: `feat: implement medical document processing`

### DAY 06 — Regex extraction baseline

Implement regular expression extraction.

Normalize measurement units.

Extract dates, organs and lesion dimensions.

Distinguish historical and current measurements.

Evaluate initial performance on the validation set.

Commit: `feat: implement baseline regex extraction`

### DAY 07 — Medical NLP and NER

Prepare annotated NER training data.

Train a lightweight spaCy NER model.

Implement entity association and structured output.

Evaluate the model on the validation set.

Provide a minimal working demonstration of the extraction pipeline.

Update the README with verified progress.

Commit: `feat: implement medical named entity recognition`

### DAY 08 — LLM extraction

Implement the configurable LLM service.

Create structured extraction prompts.

Validate JSON responses with Pydantic.

Implement evidence preservation, error handling and abstention.

Test real inference if a model is available.

Commit: `feat: implement structured LLM extraction`

### DAY 09 — Medical RAG pipeline

Prepare the curated medical knowledge base.

Implement chunking, embeddings and FAISS indexing.

Implement retrieval and citations.

Integrate retrieval into LLM extraction.

Test retrieval relevance and source traceability.

Commit: `feat: build medical knowledge retrieval pipeline`

### DAY 10 — Validation and explainability

Implement deterministic extraction validation.

Check units, measurements, missing information and contradictions.

Implement evidence verification.

Add human review flags and audit logs.

Test invalid and ambiguous examples.

Commit: `feat: add extraction validation and provenance`

### DAY 11 — RECIST rules engine

Implement baseline and nadir calculations.

Implement the supported target-lesion response rules.

Add new-lesion and missing-data warnings.

Document the distinction between target and overall response.

Implement boundary-case unit tests.

Commit: `feat: implement RECIST assessment engine`

### DAY 12 — Longitudinal lesion tracking

Implement lesion matching across examinations.

Build patient timelines.

Calculate measurement changes and lesion histories.

Flag ambiguous matches.

Test multiple longitudinal scenarios.

Commit: `feat: implement longitudinal lesion tracking`

### DAY 13 — Backend API completion

Complete REST API endpoints.

Implement authentication and basic authorization.

Add upload validation and error handling.

Integrate all backend services.

Document the API.

Run backend integration tests.

Commit: `feat: complete secure backend API`

### DAY 14 — Frontend architecture and design

Implement the navigation layout and design system.

Create the sidebar, header and reusable components.

Build the responsive dashboard.

Implement loading, empty and error states.

Connect dashboard statistics to the backend.

Commit: `feat: build responsive frontend dashboard`

### DAY 15 — Patient and document interfaces

Implement patient management pages.

Implement examination history.

Implement document upload and preview.

Display processing progress.

Connect frontend forms to the API.

Commit: `feat: implement patient and document interfaces`

### DAY 16 — AI analysis interfaces

Implement extraction result visualization.

Add source highlighting and human correction.

Create longitudinal lesion charts.

Implement the RECIST analysis page.

Display warnings and validation status.

Commit: `feat: implement AI analysis and lesion visualization`

### DAY 17 — AI reports and export

Implement preliminary report generation.

Integrate source citations and evidence.

Implement the human review workflow.

Generate downloadable PDF summaries.

Test report generation using fictional patients.

Commit: `feat: generate traceable oncology reports`

### DAY 18 — Scientific evaluation

Freeze the evaluated models and configurations.

Execute the four extraction approaches on the held-out test set.

Calculate metrics.

Generate comparison tables and charts.

Perform error analysis and, if feasible, ablation experiments.

Implement the benchmark frontend page.

Document actual experimental results.

Commit: `experiment: evaluate extraction approaches`

### DAY 19 — Integration, testing and deployment

Run the complete backend and frontend test suites.

Implement end-to-end tests covering the core workflow.

Review security and file processing.

Test Docker Compose installation from a clean environment.

Configure GitHub Actions.

Fix blocking issues.

Commit: `test: validate complete application and deployment`

### DAY 20 — Final release and documentation

Perform final application verification.

Finalize the README.

Prepare a 15–25 page academic report in French based on actual work.

Include architecture, methodology, datasets, experiments, results, limitations and references.

Generate genuine screenshots from the running application.

Prepare a short demonstration video script.

Create installation and user guides.

Finalize PROGRESS and CHANGELOG.

Prepare version `v1.0.0`.

Create the Git tag only after verifying the required functionality and tests.

Commit: `release: finalize OncoTrack AI research prototype v1.0.0`

Push the completed commit and release tag if authorized.

Delivery assessed on 2026-12-29 for the synthetic document-analysis scope. [Final validation](docs/final_validation.md) · [Research report](docs/FINAL_REPORT.md) · [Testing report](docs/testing_report.md)
