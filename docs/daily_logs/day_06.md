# Jour 06 — Extraction regex

**Date** 14 décembre 2026

## Objectifs

Produire une première extraction déterministe des comptes rendus en français, normaliser les dimensions et mesurer les performances initiales sur les rapports de validation.

## Travail réalisé

- Vérifié l’état initial et le commit `25fbdf1` sur `origin/master`. Relu les journaux précédents, le contrat JSON et les coordonnées du module de lecture.
- Ajouté l’extracteur regex local et sa CLI. Les règles identifient les dates, organes, localisations, lésions et mesures courantes ou historiques en millimètres. Elles conservent les preuves et les valeurs inconnues. Une mesure libellée sur la ligne qui suit une coupure OCR peut rester associée à la lésion précédente.
- Ajouté l’évaluation reproductible sur le texte de référence des 83 rapports de validation de 20 patients. Les 83 sorties sont conformes au schéma. Les règles ont apparié 170 mentions, 159 mesures courantes et 115 mesures antérieures. Tous les appariements ci-dessus sont exacts selon les critères documentés, avec une erreur absolue moyenne de 0,0 mm pour les mesures appariées. [Méthode et limites](../research/baseline-regex.md) · [Métriques JSON](../../experiments/results/regex-validation.json)

## Fichiers modifiés

- `backend/app/extraction/`, `backend/tests/test_regex_extraction.py`, `experiments/scripts/evaluate_regex.py`, `experiments/tests/test_evaluate_regex.py` et `experiments/results/regex-validation.json`.
- `README.md`, `PROGRESS.md`, `CHANGELOG.md`, `docs/research/baseline-regex.md` et ce journal.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 55 tests réussis avec PostgreSQL isolé et Tesseract français. Les 23 tests du jour couvrent l’extraction, les preuves, les abstentions, la coupure OCR et les agrégats. |
| `python -m app.extraction` sur les trois exemples versionnés | JSON conforme pour le TXT, le PDF texte et le PDF scanné. Le scan restitue notamment un petit axe courant de 11 mm avec un signalement OCR. |
| `python -m experiments.scripts.evaluate_regex --output …` | Deux exécutions ont donné un fichier de métriques identique à l’octet près. |
| Ruff, ESLint, Prettier et build Vite | Réussis. |
| `docker compose config --quiet` | Réussi. Le moteur Linux Docker reste indisponible sur cet hôte. |

## Limites restantes

Les métriques initiales concernent le texte de référence des rapports synthétiques de validation, avec des familles de gabarits partagées avec l’entraînement. La performance sur le test réservé et sur des rapports cliniques reste à mesurer. Les essais OCR de ce jalon vérifient le fonctionnement de la chaîne sur un exemple. Les observations à contexte éloigné, les expressions temporelles inhabituelles et les mesures ambiguës restent des sources d’incertitude.

## Référence Git

Consulter le hash du commit du jour 06 avec `git log -1 --format=%H -- docs/daily_logs/day_06.md`.
