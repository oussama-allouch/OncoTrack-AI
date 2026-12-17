# Jour 09 — Pipeline RAG médical

**Date** 17 décembre 2026

## Travail réalisé

- Relu les instructions, le plan, la progression et les journaux des jours 01 à 08. Vérifié le dépôt propre au commit `42a653a`, également présent sur le dépôt GitHub autorisé.
- Constitué un corpus français versionné de neuf sections issues de trois références RECIST. Chaque extrait porte l’URL, le repère documentaire et les bornes exactes de la synthèse locale.
- Ajouté le découpage, les embeddings locaux `potion-multilingual-128M` et le classement FAISS. La CLI `app.knowledge` expose les résultats de recherche et leurs références.
- Intégré les passages au mode `--rag-model`. Le JSON renvoie `extraction` selon le contrat existant et `knowledge_citations` pour les passages fournis au modèle. Les preuves du patient continuent d’être résolues dans le compte rendu normalisé.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 84 tests réussis avec PostgreSQL isolé et Tesseract français. Les six nouveaux cas couvrent la provenance, le découpage, le classement FAISS et l’intégration au contrat. |
| `python -m experiments.scripts.evaluate_retrieval --model experiments/artifacts/rag/potion-multilingual-128M` | Section attendue au premier rang dans 7 cas sur 9 et parmi les trois premiers dans 8 cas sur 9. La question sur le nombre de foyers cibles est le cas manqué. |
| `python -m app.knowledge` avec une requête sur des adénopathies confluentes | Premier passage `recist-2016/fusion/0`, rattaché à la question 7 de la clarification du comité. |
| `python -m app.extraction … --rag-model …` avec Qwen2.5-3B-Instruct Q4_K_M sur CPU | Les premiers essais ont rejeté des extraits introuvables. Avec le format final de la requête, les deux extraits TXT produisent chacun un JSON conforme, une mesure courante de 12 mm et trois références vérifiées dans le corpus. L’axe reste inconnu dans les deux cas, y compris lorsque le texte indique « grand axe ». |
| CLI avec FAISS réel et serveur de génération simulé | La sortie respecte le schéma et ses trois citations identifient les mêmes extraits que le contexte envoyé. |
| `python -m experiments.scripts.evaluate_regex --output …` | Fichier de métriques identique à l’octet près à celui du jour 06. |
| Ruff, Prettier sur le README et `python -m pip check` | Vérifications réussies. |

## Limites restantes

Le classement a été contrôlé sur neuf questions rédigées pour ce petit corpus. Ce contrôle ne mesure pas le gain du RAG sur l’extraction des rapports du jeu réservé. Les références listées décrivent le contexte transmis au LLM. La lecture du rapport et la revue humaine restent nécessaires pour interpréter les observations. [Documentation RAG](../research/rag.md)

## Référence Git

`git log -1 --format=%H -- docs/daily_logs/day_09.md` retrouve le commit `feat: build medical knowledge retrieval pipeline`.
