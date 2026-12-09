# OncoTrack AI development instructions

- Work on the roadmap day the user has explicitly requested. Preserve completed features and stop at the end of the requested day.
- Read `PROJECT_PLAN.md`, `PROGRESS.md`, and the latest daily log before editing. Inspect Git status and preserve unrelated work.
- Keep React and TypeScript in `frontend/` and FastAPI in `backend/`. Place routes under `/api/v1`, keep domain logic in backend services, and keep PostgreSQL access behind the data layer. Add Alembic migrations when the schema changes.
- Keep synthetic data and its annotations in `data/`, reproducible evaluation in `experiments/`, and research and architecture documentation in `docs/`. Split datasets by patient and keep designated templates exclusive to the test set.
- Use synthetic data by default. Treat documents as untrusted input, keep credentials and private files out of Git, and preserve source provenance. Keep unknown values explicit. Require human review of clinical interpretations and apply RECIST using deterministic code.
- Follow the shared schemas and the project lock files. Run targeted tests and verify the relevant application entry points. Report actual results and blockers. Keep demo or mocked outputs out of scientific results.
- Update the README, `PROGRESS.md`, `CHANGELOG.md`, and `docs/daily_logs/day_XX.md` as appropriate. Record the actual date, changes, test commands and results, limitations, and the commit reference. Mark a day complete when its acceptance criteria are met.
- Review `git status` and the diff summaries, including the staged diff. Check for secrets and generated artifacts. Create one descriptive conventional commit for the day's work. Push to the configured authorized remote and appropriate branch when available. Preserve history and user changes.
