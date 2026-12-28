# Jour 19 — Tests et intégration

**Date** 28 décembre 2026

## Travail réalisé

- Vérifié les livrables des jours 1 à 18 et la concordance avec `origin/master` au commit `cc0804e`. La modification locale de `PROJECT_PLAN.md` reste hors du commit.
- Ajouté un scénario Playwright reproductible sur une base et des comptes temporaires. Il couvre la création du dossier et des examens, l’import d’un PDF texte, d’un scan et d’un TXT, la lecture de la preuve et la correction humaine, le calcul RECIST et l’export du pré-compte rendu après approbation.
- Vérifié les refus d’accès anonyme et d’écriture pour le rôle relecteur, la révocation de session, le rejet d’un fichier de mauvais type sans persistance, l’intégrité de la source et le blocage de l’export d’une synthèse en attente.
- Fait précéder le démarrage du backend par les migrations Alembic. Inclus le corpus RECIST dans l’image backend et servi le build React par Nginx non privilégié. Corrigé deux libellés accentués dans le répertoire RECIST.
- Configuré GitHub Actions pour les suites Python et React et le déploiement Compose éphémère avec les tests navigateur. [Guide d’intégration](../architecture/integration-deploiement.md)

## Vérifications exécutées

| Contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -q -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests --tb=short` | 205 tests réussis sous Windows (131,16 s) et 205 dans un conteneur Linux Python 3.12 (93,61 s), avec PostgreSQL 18.7 isolé et Tesseract français. |
| `npm test`, `npm run lint`, `npm run format:check`, `npm run build` | 22 tests réussis, ESLint, Prettier et compilation TypeScript/Vite validés. |
| Ruff et actionlint | Vérification et formatage de 95 fichiers Python validés. Le workflow passe actionlint 1.7.11 et ShellCheck. |
| `docker compose config --quiet`, `docker compose up --build --wait` | Configuration validée et démarrage sur un volume PostgreSQL neuf. Le service de migration a terminé avec le code 0 après l’application des révisions `0001` à `0004`. |
| `python tests/e2e/workflow.py` | Parcours réussi dans Microsoft Edge et le Chromium fourni par Playwright sur les conteneurs. OCR réel non vide sur le scan, réponse partielle des cibles sur 20 à 13 mm, PDF téléchargé et rouvert avec les références `[S1.1]` et `[S2.1]`. Chaque volume temporaire a été supprimé après le test. |

## Limites

Le contrôle porte sur une pile locale et des dossiers synthétiques. Le parcours E2E utilise Regex et une trajectoire RECIST à deux examens comparables. Les moteurs optionnels requièrent leurs poids ou leur serveur local. L’intégration effectue un déploiement éphémère. L’application reste un prototype de recherche avec des rôles partagés.

Le commit du jour est retrouvé avec `git log -1 --format=%H -- docs/daily_logs/day_19.md`.
