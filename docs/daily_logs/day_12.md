# Jour 12 — Suivi longitudinal

**Date** 20 décembre 2026

## Travail réalisé

- Relu les instructions, le plan, la progression et les journaux précédents. Vérifié le dépôt propre au commit `eb708c5`, synchronisé avec GitHub, et les livrables des jours 01 à 11.
- Ajouté `app.longitudinal.track_patient` et une CLI utilisant le contrat d’extraction commun. Les contrôles empêchent le mélange de patients, les doublons de documents et d’identifiants locaux et les dates non valides ou répétées.
- Implémenté les associations par repères explicites, localisation anatomique et mesures historiques comparables. Les correspondances concurrentes ou contradictoires gardent leur liste de candidats et un motif d’ambiguïté.
- Construit les chronologies de visites et les historiques de lésions. Les variations descriptives entre mesures comparables utilisent des décimaux et préservent leurs références. Les mentions manquantes, les lacunes de suivi et les valeurs inconnues restent explicites. Le statut reste `pending`.
- Ajouté une démonstration fondée sur trois sorties Regex du patient fictif d’entraînement P051 et une [documentation du suivi](../research/suivi-longitudinal.md).

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 181 tests réussis avec PostgreSQL 18 isolé et Tesseract français, dont 31 nouveaux cas (30 tests longitudinaux et un test de l’évaluateur). La première suite de 180 tests et le test supplémentaire exécuté isolément avaient également réussi. |
| `python -m app.longitudinal ../data/synthetic/examples/longitudinal-tracking.json` depuis `backend/` | Trois visites, deux pistes. Le segment II reste à 24 mm et le segment VI passe de 48 à 47 puis 48 mm. Quatre associations proposées. |
| `python -m experiments.scripts.evaluate_tracking --output experiments/results/tracking-validation.json` | 20 patients, 83 documents structurés annotés et 170 observations. 124 liens proposés de même identité de référence, dont 120 prédécesseurs exacts. Quatre observations ambiguës, 42 premières observations, huit liens exacts manqués. Précision 96,77 %, rappel 93,75 %, F1 95,24 %. |
| `python -m experiments.scripts.evaluate_validation` | 83 résultats Regex, dont 77 `review_required` et six `pending`, identiques au jour 10. |
| `python -m experiments.scripts.evaluate_regex --output …` | Métriques précédentes reproduites à l’octet près. |
| Ruff sur le backend et les nouveaux fichiers d’expérimentation, Prettier sur le README, `python -m pip check` | Contrôles réussis. |

La revue des 15 fichiers préparés pour le commit a confirmé le périmètre du jour 12, sans correspondance aux motifs de secrets vérifiés ni artefacts de l’environnement de test.

## Limites restantes

La comparaison anatomique est littérale après normalisation. Les données ambiguës demandent une résolution humaine, les associations restent des propositions, et les calculs descriptifs reposent sur les mesures documentées dans les examens adjacents fournis. L’évaluation isole le suivi en utilisant des annotations structurées. La propagation des erreurs d’extraction, les résultats sur le jeu de test réservé et la validité clinique restent à étudier. L’intégration API appartient à la prochaine étape.

## Référence Git

`git log -1 --format=%H -- docs/daily_logs/day_12.md` retrouve le commit `feat: implement longitudinal lesion tracking`.
