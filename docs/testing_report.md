# Rapport de tests du 29 décembre 2026

Les suites ont été exécutées sur des données fictives, avec PostgreSQL 18.7 isolé et Tesseract français, puis avec Chromium et une pile Compose neuve.

| Vérification exécutée | Résultat |
| --- | --- |
| `python -m pytest -q -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests --tb=short` | 206 réussis, 0 échec, 0 ignoré. L’ajout cible la progression à exactement 20 % avec un gain absolu de 4 mm. |
| `npm test` | 22 réussis, 0 échec, 0 ignoré. |
| `npm run lint`, `npm run format:check`, `npm run build` | ESLint, Prettier, compilation TypeScript et build Vite réussis. |
| `python tests/e2e/workflow.py` | Pile saine, migrations avant API, OCR réel, relecture, résultat PR, export et réouverture du PDF. Contrôle de la page Benchmark, vérification du tableau de bord et de l’absence de débordement à 390 px. |
| Inférence locale via `app.extraction` | Le checkpoint spaCy a produit 47 et 24 mm sur `DOC-P051-E02.txt`. Qwen GGUF via llama.cpp a produit 12 mm sur une phrase fictive, avec et sans RAG. RAG a retourné trois citations. Ce sont des contrôles fonctionnels hors benchmark. |
| `npm audit --json` et `pip-audit -r backend/requirements.txt --no-deps --disable-pip` | Aucun avis connu signalé sur les périmètres interrogés. |

Le premier passage du test navigateur étendu a rencontré un sélecteur ambigu. Le chemin repérait deux libellés identiques dans le tableau de bord. Le sélecteur a été précisé par rôle et la relance a réussi. La suite du navigateur vérifie aussi les codes 401, 403, 409 et 422 correspondant aux refus attendus, le rendu d’un PDF, la conservation de ses octets et l’absence de persistance d’un import invalide.

## Reproduire

Installer les dépendances verrouillées et la langue OCR française. Pour la suite PostgreSQL, fournir une base de test via `ONCOTRACK_TEST_POSTGRES_DB` et les variables de connexion. Pytest crée ses schémas isolés. Les verrous spaCy et RAG peuvent être installés successivement comme dans la CI. [Workflow et commandes](../.github/workflows/integration.yml) · [Guide d’installation](installation_guide.md)

## Portée des essais

La validation couvre les chemins principaux de la version, les entrées invalides représentatives et les branches de calcul RECIST testées. Le scénario Chromium couvre le poste de bureau et la largeur mobile indiquée. La vérification ne constitue pas un audit de chaque combinaison de contrôles, de navigateur ou de technologie d’assistance. Le prototype traite les pages de rapports, sans parcours DICOM ou segmentation à tester. Le benchmark complet de 304 tentatives provient du jour 18. Les contrôles du jour 20 ont réutilisé les poids locaux sur des exemples courts.
