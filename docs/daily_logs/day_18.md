# Jour 18 — Expérimentations scientifiques

**Date** 27 décembre 2026

## Travail réalisé

- Vérifié les livrables précédents et la synchronisation de `master` au commit `f04b246`. Le diff local de `PROJECT_PLAN.md` reste hors du commit.
- Figé les poids spaCy, Qwen2.5-3B-Instruct Q4_K_M et Potion Multilingual 128M, les invites, contrats et références avec leurs empreintes. Contrôlé la séparation des patients et des gabarits. Vérifié manuellement les mesures de deux rapports couvrant les deux gabarits réservés.
- Exécuté Regex, spaCy, Qwen et Qwen + RAG sur chacun des 76 textes de référence. Les 304 tentatives réelles ont été enregistrées en environ 27 minutes après le gel de la configuration, avec inférence locale llama.cpp Vulkan. Les échecs restent comptabilisés.
- Publié les agrégats, les comparaisons par gabarit, l’analyse des erreurs, un graphique Matplotlib et la page **Benchmark**. Les sorties individuelles, modèles, binaires et captures de test restent dans le répertoire local ignoré.

## Résultats

Regex, spaCy, LLM et LLM + RAG ont rendu respectivement 76, 76, 16 et 13 sorties conformes sur 76. Ils ont associé correctement 26, 20, 0 et 0 mesures actuelles sur 147. Le mode RAG n’a apporté aucun gain de mesure actuelle par rapport au LLM seul sur ce jeu. Le diagnostic après mesure a retrouvé une citation d’organe située hors de la mention et des valeurs proposées sans preuve propre au champ. [Tableaux et analyse](../research/benchmark-extraction.md) · [Résultats JSON](../../experiments/results/extraction-test.json)

## Vérifications exécutées

| Contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -q -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests --tb=short` | 205 tests réussis en 183,15 s avec PostgreSQL 18 isolé et Tesseract français. Les deux nouveaux tests couvrent le décompte des échecs et des preuves. |
| `python -m experiments.scripts.evaluate_regex` | Reproduction à l’octet près des métriques de validation historiques. |
| `python -m experiments.scripts.evaluate_benchmark` depuis les sorties figées | Les 304 tentatives sont présentes. Le calcul répété reproduit à l’octet près le JSON scientifique. Les données chargées par la page sont identiques aux agrégats correspondants. |
| `npm test`, `npm run lint`, `npm run format:check`, `npm run build` | 22 tests réussis, ESLint, Prettier et build TypeScript/Vite validés. |
| Ruff et Microsoft Edge | Analyse et formatage validés sur les sources Python. Dans Edge avec le build de production, navigation publique, quatre indicateurs, correspondance aux chiffres publiés et largeurs de 320 à 1440 px contrôlées. Aucune requête vers les dossiers patients lors de la consultation du benchmark. |

## Limites

Les chiffres portent sur deux gabarits synthétiques, le texte de référence et une configuration locale de modèles. Les règles d’association, la forte abstention après contrôle des preuves et le faible nombre de valeurs appariées limitent leur généralisation. L’OCR, les documents cliniques réels et la propagation vers le RECIST sont des évaluations distinctes.

Le commit de ce jour est retrouvé avec `git log -1 --format=%H -- docs/daily_logs/day_18.md`.
