# Changelog

## v1.0.0 — 2026-12-29

- Published research findings, installation and demo guides, final tests, a portfolio brief, and real synthetic-workflow screenshots.
- Clarified the research disclaimer and added a RECIST threshold regression and browser checks for the dashboard and benchmark.
- Verified local model smoke runs and the Docker Compose workflow from document import to approved PDF.

## Day 19 — 2026-12-28

- Added a repeatable browser test for document import and OCR, extraction review, RECIST assessment, and sourced PDF export, including access and validation checks.
- Made Compose apply Alembic migrations before starting FastAPI. The frontend container serves the Vite build through unprivileged Nginx with a same-origin API and the backend image includes the versioned RECIST corpus.
- Added GitHub Actions jobs for the frontend, backend with PostgreSQL and French OCR, and an isolated Compose deployment.
- Corrected the accented labels in the RECIST patient directory.

## Day 18 — 2026-12-27

- Evaluated Regex, spaCy NER, Qwen LLM and Qwen with retrieved context on the same held-out synthetic reports with frozen model fingerprints and preserved failure counts.
- Published coverage, mention and measurement metrics, paired RAG comparison, per-template breakdowns and documented error cases.
- Added a standalone comparison chart and an interactive Benchmark page backed by the recorded aggregate results.

## Day 17 — 2026-12-27

- Added deterministic sourced summaries from validated extraction reviews and confirmed RECIST assessments, with persisted provenance.
- Added report approval and rejection with reviewer identity, reason, and audit trail. Approved summaries export to searchable PDFs with the evidence excerpts.
- Added the Synthèses workspace and Alembic revision `0004` for generated report provenance and review reasons.

## Day 16 — verified 2026-12-27

- Added evidence highlighting, versioned extraction review, and longitudinal and RECIST interfaces. Alembic revision `0003` adds extraction reviews.

## Day 15 — 2026-12-23

- Added searchable, paginated patient management, context editing, examination creation and chronological examination history with role-aware forms.
- Added examination-linked PDF/TXT upload, actual transfer progress, processing states, page previews, normalized text, and verified original downloads.
- Added authenticated, bounded server-side PDF page rendering and optional patient search to the existing API.
- Added frontend record client tests, backend API regressions, and patient/document interface documentation.

## Day 14 — 2026-12-22

- Added a responsive French research dashboard, shared navigation, reusable interface components, and light/dark themes.
- Connected authenticated live patient, examination, document, and extraction counts to the backend and added loading, empty, locked, and error states.
- Added local sign-in/logout integration, independent service status checks, and API documentation navigation. Kept session tokens in memory and persisted the theme preference.
- Added frontend API client tests and dashboard architecture documentation.

## Day 13 — 2026-12-21

- Added authenticated REST endpoints for patients, examinations, document processing, extraction and validation, knowledge retrieval, tracking, RECIST calculation, and statistics.
- Added local account provisioning, salted password hashing, revocable expiring bearer sessions, role enforcement, and login throttling.
- Bound request bodies, validated PDF/TXT uploads, retained source bytes and normalized pages transactionally, and associated validation audits with the authenticated account.
- Added Alembic revision `0002`, backend integration tests, and API reference documentation.

## Day 12 — 2026-12-20

- Added deterministic longitudinal lesion association and patient timelines, with explicit abstention for ambiguous identities and competing matches.
- Preserved source observations, added lesion histories and comparable measurement changes, and retained pending review status throughout.
- Added a CLI demonstration, synthetic validation-edge evaluator, observed metrics and longitudinal regression tests.

## Day 11 — 2026-12-19

- Added a deterministic RECIST 1.1 target-lesion assessment service and JSON CLI for explicitly selected, reviewed observations.
- Added exact decimal baseline and nadir calculations, category thresholds, non-evaluable reasons, and separate new-lesion warnings.
- Added synthetic boundary-case tests and a reproducible assessment example with measurement provenance.

## Day 10 — 2026-12-18

- Added deterministic extraction and source-evidence checks across the four extraction modes and saved results.
- Added structured validation issues, lesion review flags, and SHA-256 provenance fingerprints.
- Added optional audit persistence for validation attempts using the existing PostgreSQL audit table.

## Day 09 — 2026-12-17

- Added a curated French RECIST knowledge base with nine passages linked to their publications and sections.
- Added local multilingual embeddings, an exact FAISS search CLI, and a retrieval relevance check.
- Added a RAG extraction mode that returns the existing report schema with the references supplied to the model.

## Day 08 — 2026-12-16

- Added an optional structured LLM mode to the extraction CLI with a configurable local model, endpoint, and timeout.
- Added strict Pydantic validation, exact page-local evidence resolution, measurement checks, and explicit failure paths.
- Added integration tests for the local HTTP interface, extraction, and abstention. Documented the local model checks and their limitations.

## Day 07 — 2026-12-15

- Added training for a French spaCy NER model with seven annotation labels and patient-disjoint validation.
- Added an optional NER mode to the extraction CLI. It links predicted entities to structured findings and their source evidence.
- Published reproducible validation metrics for exact entity spans and structured extraction on 83 synthetic reports.

## Day 06 — 2026-12-14

- Added a French regex extractor and CLI for report metadata, lesion anatomy, and current or historical measurements in millimeters.
- Added source-backed outputs, abstention rules, and tests for ambiguous findings and measurements.
- Recorded the initial regex metrics on 83 synthetic validation reports and added a reproducible evaluation command.

## Day 05 — 2026-12-13

- Added a local TXT and PDF reader with French Tesseract OCR for scanned pages and optional forced OCR for PDFs with an incomplete text layer.
- Added normalized page text, line positions in the raw text, and evidence spans compatible with the extraction contract.
- Added document processing tests, a command-line example, and Tesseract configuration for the backend image.

## Day 04 — 2026-12-12

- Added 13 SQLAlchemy models and the initial Alembic migration for longitudinal observations, document provenance, and review records.
- Added a transactional demo seed from the synthetic training split, with an audit record and protection against duplicate imports.
- Added PostgreSQL integration tests for migration, relational integrity, provenance, and seed behavior. Included migration tools in the backend image.

## Day 03 — 2026-12-11

- Added a seeded generator for 100 fictional patients, 405 annotated French oncology reports and 210 longitudinal lesions.
- Added patient-disjoint splits, test-only report templates, and TXT, digital PDF and image-only PDF outputs.
- Added a dataset card, versioned training examples and tests for schema compliance, evidence spans, split integrity, file formats and reproducibility.

## Day 02 — 2026-12-10

- Documented the scientific question and protocol for comparing four extraction methods on the same held-out French reports.
- Reviewed official RECIST 1.1 sources and specified eligibility, measurement axes, baseline and nadir comparisons, abstention, new-lesion alerts, and expected test outcomes for the experimental analysis of target lesions.
- Added the planned longitudinal architecture, French extraction vocabulary, versioned JSON Schema, and a worked provenance example.

## Day 01 — 2026-12-09

- Initialized the OncoTrack AI monorepo with React, TypeScript, Vite, Tailwind CSS, and FastAPI.
- Added a PostgreSQL readiness check, API liveness endpoint, Swagger documentation, and a web status page.
- Added development Dockerfiles, Docker Compose configuration, dependency locks, health tests, lint and format checks, and startup instructions.
- Captured the 20-day roadmap and Day 01 verification in the project documentation.
