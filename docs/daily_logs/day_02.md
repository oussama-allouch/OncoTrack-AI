# Jour 02 — Recherche médicale et spécification

**Date** 10 décembre 2026

## Objectifs

Étudier les sources officielles RECIST 1.1, définir la problématique et le périmètre du prototype, puis spécifier l’architecture, les données extraites et les scénarios de vérification.

## Travail réalisé

- Relu `AGENTS.md`, la feuille de route, le suivi et le journal du jour 01. Vérifié le code existant, l’état Git initial et la présence du commit `9a8073f` sur le dépôt GitHub autorisé. La vérification native de bout en bout du jour 01 est documentée. La validation du démarrage sous Docker reste ouverte.
- Consulté la publication RECIST 1.1 de 2009, la clarification du comité et la FAQ officielle. Défini la sélection des cibles, les axes, les seuils, le nadir, les motifs de non-évaluabilité et la portée des alertes pour les nouvelles lésions. [Synthèse et références](../research/recist-1.1.md)
- Rédigé la problématique, les objectifs, le protocole d’évaluation et l’architecture prévue. Défini le vocabulaire médical, le contrat d’extraction commun et ses preuves. Le dossier contient 8 scénarios d’extraction et 14 scénarios de réponse des cibles pour les futures implémentations.

## Fichiers modifiés

- `docs/research/recist-1.1.md`, `docs/research/protocole-scientifique.md`, `docs/research/contrat-extraction.md` et `docs/research/extraction.schema.json`.
- `docs/architecture/analyse-longitudinale.md`, `README.md`, `PROGRESS.md`, `CHANGELOG.md` et ce journal.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pytest` dans `backend/` | 3 tests de santé réussis. |
| `python -m ruff check .` et `python -m ruff format --check .` | Réussis. |
| `npm run lint`, `npm run format:check` et `npm run build` dans `frontend/` | Réussis. |
| Validation documentaire Python avec `jsonschema` | Schéma 2020-12 et exemple valides. Les 9 extraits correspondent à leurs bornes. Les conversions de l’exemple correspondent au texte et les 5 variantes malformées sont rejetées. |
| Vérification indépendante des calculs avec `Decimal` | Les 6 premiers scénarios numériques concordent avec les résultats attendus. Ce contrôle porte sur les exemples documentaires. |
| `docker compose config --quiet` | Réussi. `wsl --status` confirme que la virtualisation nécessaire au moteur Linux reste indisponible sur cet hôte. |
| Contrôle des liens et `git diff --check` | Liens locaux de la documentation et contrôle des espaces vérifiés. |

## Limites restantes

Ce jalon livre une spécification. Le corpus, les extracteurs, le moteur de calcul et leurs évaluations scientifiques restent à réaliser selon la feuille de route. L’évaluation prévue porte sur les lésions cibles de TDM synthétiques validées et exclut la réponse globale. La vérification du démarrage des conteneurs reste en attente d’un moteur Docker Linux fonctionnel.

## Référence Git

Consulter le hash du commit du jour 02 avec `git log -1 --format=%H -- docs/daily_logs/day_02.md`.
