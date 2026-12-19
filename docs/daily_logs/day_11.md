# Jour 11 — Moteur RECIST

**Date** 19 décembre 2026

## Travail réalisé

- Relu les instructions, la feuille de route, la progression et les journaux précédents. Vérifié le dépôt propre au commit `a2ecf90`, synchronisé avec GitHub, et les livrables des jours 01 à 10.
- Vérifié le périmètre du jour 02 à partir du guide RECIST 1.1 et des clarifications du comité. [Spécification et sources](../research/recist-1.1.md)
- Implémenté `app.recist.assess_targets` et l’entrée CLI `python -m app.recist`. Le moteur reçoit les sélections de cibles et les observations revues, contrôle l’évaluabilité, calcule la somme initiale, le nadir antérieur et la somme courante.
- Ajouté les catégories `CR`, `PR`, `SD`, `PD` et `NE` des cibles, les comparaisons décimales avant arrondi, les motifs de non-évaluabilité et les alertes de nouvelles lésions. Les contributions et preuves sources sont conservées dans le résultat.
- Ajouté un cas pédagogique indépendant avec attestations de revue simulées et la [documentation du moteur](../research/moteur-recist.md).

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 150 tests réussis avec PostgreSQL isolé et Tesseract français. Les 46 nouveaux cas couvrent les scénarios R1 à R14, les seuils, l’arrondi, la provenance, les réapparitions et les données manquantes. |
| `python -m app.recist ../data/synthetic/examples/recist-assessment.json` depuis `backend/` | `PD` des cibles avec somme initiale de 100 mm, nadir de 50 mm et somme courante de 60 mm. Variation initiale −40 %, variation au nadir +20 % et +10 mm. |
| `python -m experiments.scripts.evaluate_validation` | 83 rapports contrôlés, 77 `review_required` et six `pending`, mêmes résultats qu’au jour 10. |
| `python -m experiments.scripts.evaluate_regex --output …` | Métriques du jour 06 reproduites à l’octet près. |
| Ruff, Prettier sur le README et `python -m pip check` | Réussis. |

## Limites restantes

Le moteur reçoit des identités de lésion, les attestations de revue et les visites comparables fournies en entrée. Le rapprochement longitudinal et l’intégration aux écrans de revue relèvent des jalons suivants. Le calcul porte sur les cibles, avec des alertes distinctes pour les nouvelles lésions. La validité clinique et l’évaluation sur le jeu de test réservé restent à établir.

## Référence Git

`git log -1 --format=%H -- docs/daily_logs/day_11.md` retrouve le commit `feat: implement RECIST assessment engine`.
