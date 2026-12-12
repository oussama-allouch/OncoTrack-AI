# Jour 04 — Base de données

**Date** 12 décembre 2026

## Objectifs

Créer les modèles relationnels, la migration Alembic initiale et un peuplement de démonstration. Vérifier l’intégrité et les opérations sur PostgreSQL.

## Travail réalisé

- Vérifié l’état initial et le commit `7d7b3e8` sur `origin/master`, ainsi que les vérifications des trois premiers jours et la présence du corpus de référence.
- Créé 13 modèles SQLAlchemy et la révision Alembic `0001`. Les contraintes couvrent notamment la cohérence patient–examen–lésion, l’unicité de l’examen initial, les mesures invalides et l’identification du réviseur lors d’une sélection de cible.
- Ajouté le peuplement transactionnel de la partition d’entraînement avec provenance synthétique et événement d’audit. L’import a produit 60 patients, 246 examens, 246 documents, 126 lésions et 509 observations. Une nouvelle exécution conserve ces décomptes.
- Rendu les commandes Alembic disponibles dans l’image backend. Les endpoints de santé ont été vérifiés avec une connexion PostgreSQL réelle. [Schéma et commandes](../architecture/base-de-donnees.md)

## Fichiers modifiés

- `backend/app/models/`, `backend/app/core/database.py`, `backend/app/seed.py` et `backend/tests/test_database.py`.
- `backend/alembic.ini`, `backend/alembic/`, `backend/requirements.in`, `backend/requirements.txt`, `backend/Dockerfile` et `backend/.dockerignore`.
- `README.md`, `PROGRESS.md`, `CHANGELOG.md`, `docs/architecture/base-de-donnees.md` et ce journal.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pip install --require-hashes -r requirements.txt -r requirements-dev.txt` et `python -m pip check` | Réussis avec Python 3.13.11. |
| `python -m alembic upgrade head`, `current`, `check` et `upgrade head --sql` | La révision `0001` est appliquée sur PostgreSQL 18.1. Aucun écart détecté. SQL hors ligne généré. |
| `python -m app.seed`, puis répétition et lecture SQLAlchemy des décomptes | Réussis. Le premier import a ajouté les lignes attendues, le second a indiqué `inserted: false`. Un seul événement d’audit. |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests` avec une base de test explicite | 15 tests réussis. Couvre la montée et la descente de migration, les contraintes, le peuplement concurrent et l’annulation transactionnelle, ainsi que les régressions API et corpus. |
| Contrôle HTTP des routes de santé via `TestClient` sur la base native | Liveness et readiness ont renvoyé HTTP 200 avec les réponses existantes. |
| Ruff, `npm run lint`, `npm run format:check` et `npm run build` | Réussis. |
| `docker compose config --quiet` | Réussi. Le moteur Linux de Docker Desktop reste indisponible sur cet hôte. |

## Limites restantes

Le peuplement fournit les observations synthétiques d’entraînement et conserve leur statut de revue `pending`. L’ingestion des documents, l’OCR, les analyses médicales et la vérification du démarrage des conteneurs restent à réaliser aux jalons prévus.

## Référence Git

Consulter le hash du commit du jour 04 avec `git log -1 --format=%H -- docs/daily_logs/day_04.md`.
