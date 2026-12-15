# Jour 07 — Extraction NLP

Date d’exécution : 2026-12-15

## Travail réalisé

- Les étapes précédentes étaient documentées et présentes dans l’historique. Le point de départ était le commit `9d01dde` sur `master`, synchronisé avec le dépôt GitHub autorisé.
- Conversion des annotations synthétiques en corpus spaCy, avec vérification stricte des bornes et séparation des patients. Entraînement d’un modèle français à sept classes sur 246 rapports de 60 patients, puis évaluation après rechargement du modèle.
- Ajout du mode `--ner-model` à la CLI. Il produit des observations structurées avec les preuves normalisées par page et le statut `pending`. La CLI utilise Regex par défaut.
- Publication des [métriques agrégées](../../experiments/results/ner-validation.json) et de la [méthode de reproduction](../research/ner-spacy.md). Les poids et les corpus binaires sont produits localement sous `experiments/artifacts/ner/`.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m experiments.scripts.train_ner --results experiments/results/ner-validation.json` | 1 446 entités exactes sur 1 446, F1 micro de 1,000, sur 83 rapports de 20 patients. |
| Deuxième entraînement dans un dossier distinct | JSON de métriques identique à l’octet près à la première exécution. |
| Extraction structurée sur le texte de validation | 83 JSON conformes, 170 mentions appariées, 159 mesures courantes et 115 historiques exactes. Les scores structurés sont identiques à ceux de Regex. |
| `python -m experiments.scripts.evaluate_regex --output …` | Résultats identiques à l’octet près au fichier publié au jour 06. |
| `python -m app.extraction … --ner-model …` sur les trois exemples versionnés | JSON conforme pour le TXT, le PDF texte et le PDF scanné. L’exemple TXT associe 47 mm au présent et 48 mm à l’examen antérieur pour la première lésion. L’exemple OCR restitue notamment une mesure ganglionnaire de 11 mm avec un signalement OCR. |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 59 tests réussis avec PostgreSQL isolé et Tesseract français. La première exécution a révélé un saut de ligne final manquant dans une fixture de test, corrigé avant la relance. |
| Ruff et `python -m pip check` | Vérifications réussies sur Python 3.13.11. |
| ESLint, Prettier et build Vite | Réussis. |
| `docker compose config --quiet` | Configuration validée avec les variables de l’environnement isolé. |

## Limites restantes

Les gabarits de validation sont partagés avec l’entraînement. Le résultat mesure le NER sur le texte canonique de rapports synthétiques. Le cas OCR illustre le fonctionnement de la CLI. Il reste à mesurer la performance sur le test à gabarits réservés, l’effet de l’OCR et la généralisation à des documents cliniques.

## Référence Git

`git log -1 --format=%H -- docs/daily_logs/day_07.md` retrouve le commit `feat: implement medical named entity recognition`.
