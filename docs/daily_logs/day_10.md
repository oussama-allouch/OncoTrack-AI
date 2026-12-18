# Jour 10 — Validation des résultats et traçabilité

**Date** 18 décembre 2026

## Travail réalisé

- Relu les instructions, le plan, la progression et les journaux précédents. Vérifié le dépôt propre au commit `f1c9061`, synchronisé avec GitHub, et les livrables des jours 01 à 09.
- Ajouté la validation déterministe des résultats d’extraction. Les contrôles associent les types, les valeurs et les preuves au texte normalisé, détectent notamment les problèmes d’unité, de conversion, de temporalité, d’association et de présence.
- Ajouté des motifs de relecture par lésion et les cas `pending`, `review_required` et `invalid`. Les résultats restent en attente de validation humaine.
- Documenté les options CLI `--validate`, `--validate-json` et `--audit-db`. La persistance utilise la table `audit_logs` déjà créée par Alembic. Les événements contiennent les empreintes de provenance, les statuts et les décomptes d’anomalies.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 104 tests réussis avec PostgreSQL isolé et Tesseract français. Les 20 nouveaux cas couvrent la validation et l’audit. |
| `python -m experiments.scripts.evaluate_validation` | Sur les 83 résultats Regex issus du texte canonique de validation, 77 résultats `review_required`, six `pending`. Les contrôles n’ont signalé aucune erreur bloquante sur ces résultats. |
| `python -m experiments.scripts.evaluate_regex --output …` | Métriques du jour 06 reproduites à l’octet près. |
| CLI sur l’exemple TXT versionné, avec Regex et spaCy | Les deux sorties conservent la première mesure courante de 47 mm et donnent `review_required`. |
| `--validate-json` sur la sortie RAG réelle du jour 09 et son objet d’extraction structuré | `review_required` dans les deux cas. Les trois citations documentaires de l’enveloppe RAG ont passé le contrôle de provenance. |
| `--validate --audit-db` puis `--validate-json … --audit-db` avec une mesure modifiée | `3,5 cm` correctement convertis en `35 mm`, puis valeur incohérente `3,5` rejetée avec le code de sortie 2. Les deux événements ont été relus dans PostgreSQL avec leurs statuts et décomptes correspondants. |
| Ruff, Prettier sur le README et `python -m pip check` | Réussis. |

## Limites restantes

Les contrôles contextuels reposent sur les formulations prises en charge par les règles. Les cas ambigus peuvent nécessiter une correction et toute décision médicale reste soumise à la revue humaine. Le contrôle sur les 83 rapports vérifie la cohérence technique des sorties existantes. L’évaluation clinique et la comparaison sur le jeu réservé restent à réaliser. [Méthode de validation](../research/validation-extraction.md)

## Référence Git

`git log -1 --format=%H -- docs/daily_logs/day_10.md` retrouve le commit `feat: add extraction validation and provenance`.
