# OncoTrack AI progress

## Current day

Day 20 — Final validation and delivery of the local research prototype. Completed on 2026-12-29.

## Completed

- Initialized the monorepo and established the 20-day roadmap, development instructions, changelog, and daily logs.
- Configured React, TypeScript, Vite, Tailwind CSS, FastAPI, and PostgreSQL with locked application dependencies.
- Added API liveness and authenticated database readiness checks, Swagger UI, and a browser status page with retry.
- Configured Dockerfiles, Compose health checks, local environment settings, and Git exclusions.
- Published Day 01 commit `9a8073f` on the authorized GitHub `master` branch. The browser, FastAPI, and PostgreSQL ran together natively on Windows on Day 01.
- Reviewed the original RECIST 1.1 guideline, the RECIST Committee clarifications, and the EORTC FAQ. Specified the French medical vocabulary, evidence spans, extraction schema, and expected outcomes for extraction and target-lesion scenarios. See the [Day 02 research protocol](docs/research/protocole-scientifique.md).
- Generated 242 TXT reports, 122 text PDFs and 41 image-only PDFs. Produced the 60/20/20 patient splits, NER and extraction annotations, and stable lesion links. Published three training examples alongside the generator and [dataset card](data/DATASET_CARD.md).
- Added 13 SQLAlchemy models and Alembic revision `0001`. Loaded 60 training patients, 246 examinations, 246 documents, 126 lesions and 509 observations. [Database design and commands](docs/architecture/base-de-donnees.md)
- Added local TXT and PDF processing, per-page OCR, and normalized evidence offsets with reference lines in the raw text. [Document processing](docs/architecture/traitement-documents.md)
- Added the local French regex extractor, validation evaluator, and reproducible results on the 83 validation reports. [Regex method and metrics](docs/research/baseline-regex.md)
- Added strict spaCy corpus preparation, CPU training, and structured extraction from predicted entities. [NER method and demonstration](docs/research/ner-spacy.md)
- Added a local LLM client, a French extraction prompt, strict Pydantic models, and verification of reported measurements and quotes against the source. [LLM extraction method](docs/research/extraction-llm.md)
- Added a curated French corpus, local embeddings, FAISS search, and a citation envelope for RAG extraction. [Retrieval and citations](docs/research/rag.md)
- Added deterministic checks of values, temporal context, consistency, patient evidence, and knowledge citations. Added review flags, source fingerprints, and optional PostgreSQL audit events. [Validation guide](docs/research/validation-extraction.md)
- Added baseline and historical nadir calculation, exact threshold decisions, measurement provenance, and new-lesion warnings. [RECIST engine](docs/research/moteur-recist.md)
- Added deterministic lesion association across examinations, patient timelines, chronological histories, measurement changes, and abstention for ambiguous associations. [Longitudinal tracking](docs/research/suivi-longitudinal.md)
- Added authenticated REST endpoints, local account provisioning, role-based access, expiring revocable sessions, bounded uploads and transactional document storage. Alembic revision `0002` adds the session table and source-document columns. [Secure API](docs/architecture/api-securisee.md)
- Added responsive browser navigation, reusable interface components, light and dark themes, local authentication, live statistics, and loading, empty, locked and error states. [Frontend dashboard](docs/architecture/frontend-dashboard.md)
- Added searchable patient records, role-aware patient and examination forms, chronological examination history, paginated lists, PDF/TXT import, actual transfer progress, normalized text and bounded page previews. [Patient and document interfaces](docs/architecture/patients-documents.md)

- Added extraction visualization, source highlighting, append-only human corrections, lesion trajectories and deterministic RECIST target assessment from reviewed inputs. [Day 16 log](docs/daily_logs/day_16.md)
- Added patient summaries from reviewed observations and optional confirmed RECIST, with numbered source excerpts, recorded decisions and approved PDF export. [Day 17 guide](docs/architecture/syntheses.md)
- Froze the models and protocol, evaluated Regex, spaCy, LLM, and LLM + RAG on 76 held-out reference texts, and published a chart, an error analysis, and the Benchmark page. [Day 18 study](docs/research/benchmark-extraction.md)
- Automated the synthetic browser workflow from patient creation through PDF export, including authorization and document validation. Added migration-first Compose startup, an Nginx frontend image, and a GitHub Actions integration workflow. [Integration and deployment](docs/architecture/integration-deploiement.md)
- Delivered the French scientific report, installation and demo guides, seven live application screenshots, and portfolio materials. [Final report](docs/FINAL_REPORT.md) · [Portfolio](docs/PORTFOLIO.md)

## Test status

- The spaCy model matched 1,446 of 1,446 gold entities on validation reference text. Both extractors returned 83 schema-valid reports, 170 matched lesion mentions, and exact matches for 159 current and 115 historical measurements. [NER validation metrics](experiments/results/ner-validation.json)
- The CLI produced valid extraction JSON for the three committed TXT, digital PDF, and OCR samples. The Day 05 mixed PDF test continues to use a real French Tesseract installation.
- The retrieval check returned the expected section first for 7 of 9 authored queries and within the top three for 8 of 9. [Day 09 verification log](docs/daily_logs/day_09.md)
- Local RAG inference retained a 12 mm measurement from a synthetic TXT and returned three traceable references alongside a schema-valid extraction.
- On the 83 canonical validation reports, the added checks returned 77 `review_required` and six `pending` outcomes for the regex extraction. The Day 06 regex metrics remained byte-identical.
- All 150 tests passed with PostgreSQL and French OCR enabled, including 46 new RECIST cases. The previous validation and audit checks passed again.
- The synthetic RECIST demonstration returned target `PD` for a baseline of 100 mm, a nadir of 50 mm and a current sum of 60 mm.
- The full suite passed 181 tests with isolated PostgreSQL and French OCR, including 31 new Day 12 cases.
- The tracking evaluator processed 83 annotated structured validation reports from 20 patients. It returned 120 exact predecessor links, four other links with the correct reference identity, and eight missed exact links (precision 96.77%, recall 93.75%, F1 95.24%). [Tracking metrics](experiments/results/tracking-validation.json)
- All 198 backend, corpus and experiment tests passed with PostgreSQL and French OCR, including 17 new API/security cases. The native HTTP smoke check returned 47 mm through both Regex and spaCy and three citations through the real FAISS retrieval service. Real local Qwen2.5-3B inference retained 12 mm through both LLM and LLM+RAG; the latter returned three citations. All four extraction results required review.
- All seven frontend API client tests and the 198 existing backend, corpus and experiment tests passed. ESLint, Prettier and the TypeScript/Vite production build passed. Microsoft Edge checks confirmed live counts of 60 patients, 246 examinations, 246 documents and one executed Regex extraction, the empty state, loading, real API outage/recovery, revoked sessions, theme persistence and responsive navigation from 320 to 1440 pixels. [Day 14 verification](docs/daily_logs/day_14.md)
- All 200 backend, corpus and experiment tests and 15 frontend client tests passed on Day 15. Ruff, ESLint, Prettier and the TypeScript/Vite production build passed. Microsoft Edge verified patient and examination forms, digital and scanned PDF import, real French OCR, TXT import, original downloads, preview navigation, role enforcement and responsive views with PostgreSQL. [Day 15 verification](docs/daily_logs/day_15.md)
- Day 17 passed 203 backend, corpus and experiment tests and 21 frontend tests. Microsoft Edge verified report generation and decisions with three synthetic examinations and downloaded and reopened a sourced two-page PDF. [Day 17 verification](docs/daily_logs/day_17.md)
- Day 18 passed 205 backend, corpus and experiment tests and 22 frontend tests. Regex and spaCy produced 76 schema-valid reports each, versus 16 with the LLM and 13 with RAG. In order, the four modes correctly recovered 26, 20, 0 and 0 of 147 annotated current measurements. [Measured results](experiments/results/extraction-test.json)
- Day 19 passed 205 Python tests and 22 frontend tests. A new isolated Compose stack reached revision `0004` and passed the browser workflow with PostgreSQL 18 and French OCR, including the download and inspection of a sourced PDF. [Day 19 verification](docs/daily_logs/day_19.md)
- Day 20 passed 206 Python tests and 22 frontend tests plus the isolated browser workflow. Local smoke checks exercised the trained spaCy checkpoint and Qwen with and without retrieval. [Final testing report](docs/testing_report.md)
- A smoke run processed 246 training documents into non-empty text, including 25 OCR scans. All 147 TXT and 74 digital PDFs matched their reference text exactly. Three of the 25 OCR outputs matched exactly in this run.
- The PostgreSQL migration round trip and seed integration tests passed again. [Day 04 baseline](docs/daily_logs/day_04.md)
- Ruff, ESLint, Prettier, the TypeScript and Vite build, and Docker Compose configuration validation passed. The Day 01 [native browser check](docs/daily_logs/day_01.md) covers recovery after a database outage.

## Known issues and pending work

- The five report templates and simulated scans have limited diversity. The held-out extraction benchmark uses normalized reference text. Clinical validity and the effect of OCR on extraction remain unmeasured.
- The LLM requires a separately running loopback server with structured-output support. Its quality on complete reports remains model dependent. [Day 08 smoke checks](docs/daily_logs/day_08.md)
- The RAG corpus covers a limited set of RECIST topics. With the frozen Qwen configuration, RAG yielded no improvement in exact current measurement counts on the held-out set. [Paired comparison](docs/research/benchmark-extraction.md)
- The RECIST engine needs explicit human-reviewed target correspondences, complete comparable examination history, and reviewed measurements.
- Longitudinal proposals require human review. Matching on real extraction outputs, additional anatomical vocabulary, and held-out test patients remains to be evaluated.
- Local API authorization uses two shared workspace roles. The prototype needs further deployment security work before use outside the local synthetic research environment.
- Document processing is synchronous on the server. The browser reports actual transfer progress followed by an indeterminate processing stage, and a cancelled wait may leave a completed import.
- The dashboard shows current aggregate counts. Detailed accessibility testing remains outside the exercised browser workflow.

## Technical decisions

- The containers target Node.js 24, Python 3.12, and PostgreSQL 18. The native startup check used Node.js 24.14.1, Python 3.13.11, and PostgreSQL 18.1.
- Vite proxies `/api` to FastAPI in native development. In Compose, unprivileged Nginx serves the static frontend and proxies the API. The readiness route checks the PostgreSQL connection with `SELECT 1`.
- Compose applies Alembic before starting FastAPI, uses a named database volume, keeps PostgreSQL inside its network, and publishes the app and API on loopback.
- The RECIST scope covers validated target lesions in comparable synthetic CT examinations. New lesions raise separate alerts, and overall response is outside the prototype specification.
- Use one evidence-backed extraction schema and a patient-disjoint evaluation with held-out templates. Evaluate extraction, longitudinal matching, and deterministic RECIST calculations independently.
- Keep the generated corpus local and reproducible from hashed dependencies and a seed. Use the repository examples as training samples and reserve gold lesion links for evaluation.
- Use composite foreign keys to enforce patient and examination consistency. Store synthetic measurements and reference text with distinct provenance and keep them pending review.
- Retain the raw text for each page and use normalized page offsets for evidence. Prefer the PDF text layer when it contains usable text, and enable full-page OCR explicitly when a text layer is incomplete.
- Extract temporal roles from the surrounding text and use explicit millimeter or centimeter units. Score validation fields using lesion mentions with unique overlapping evidence on the same page.
- Keep the spaCy dependency optional and the trained model local. Verify entity recognition by exact label and page-local offsets, and use the same schema and validation evaluator for structured extraction with either method.
- Resolve model-proposed excerpts into application-owned evidence spans, abstain from uncited values, and keep accepted LLM findings pending human review.
- Build the knowledge index in memory from versioned French summaries and a local embedding model. Return reference passages alongside the report extraction so each retains its own provenance.
- Keep extraction candidates available for review and attach a versioned validation report. Audit fingerprints and issue counts in PostgreSQL without storing report excerpts in the audit event.
- Evaluate target response with decimal arithmetic and the smallest admissible baseline or prior sum. Keep new-lesion warnings separate from the target category, and preserve unknown measurements and their review reasons.
- Associate lesions conservatively using explicit markers, compatible anatomy and comparable prior measurements. Preserve gaps, evidence references, and uncertainty, and keep first observations distinct from the report's new-lesion flag.
- Provision local accounts interactively, store salted password hashes and hashed opaque session tokens, and check the account and expiration on each protected request. Store validated source bytes with their processed text and keep extraction and assessment results pending human review.
- Keep frontend sessions in memory, persist only the theme preference, and use the same-origin Vite proxy for the API and its documentation. Display unknown or unavailable statistics explicitly and render zero only when the backend returns zero.
- Use the existing binary document API for imports, verify parent record relationships in the interface and render PDF pages on the server as bounded static PNGs from fingerprint-verified sources. Keep the recorded page text, status and original file accessible through authenticated requests.

## Next task

Awaiting final review after delivery. [Final validation](docs/final_validation.md) · [Scientific report](docs/FINAL_REPORT.md) · [Day 20 log](docs/daily_logs/day_20.md)
