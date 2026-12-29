# Jour 20 — Validation et livraison

**Date** 29 décembre 2026

- Revu les jours 1 à 19, l’historique, les points d’entrée et les résultats publiés. Conservé le périmètre d’analyse documentaire établi au début du projet.
- Clarifié l’avertissement affiché dans l’interface. Ajouté un contrôle RECIST de double seuil, les vérifications navigateur de fin de parcours et la capture optionnelle.
- Validé 206 tests Python et 22 tests frontend, les contrôles statiques, le build et le parcours Docker avec PostgreSQL vierge. Vérifié spaCy et Qwen avec et sans RAG sur des exemples de démonstration distincts du benchmark.
- Livré le rapport scientifique, les guides, la documentation portfolio et les captures réelles. Revu les risques d’accès, de confidentialité et la portée des audits de dépendances.

[Résultats des tests](../testing_report.md) · [Acceptation et sécurité](../final_validation.md) · [Rapport scientifique](../FINAL_REPORT.md)

Le commit se retrouve avec `git log -1 --format=%H -- docs/daily_logs/day_20.md`. La version concerne un prototype de recherche local sur corpus synthétique. Les mesures automatiques doivent rester révisables et le calcul porte sur les cibles.
