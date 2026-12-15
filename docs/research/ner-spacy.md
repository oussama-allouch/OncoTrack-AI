# Extraction d’entités médicales avec spaCy

## Préparation et entraînement

Le script convertit les annotations de référence du corpus synthétique `0.1.0` (graine `20261211`) en deux corpus `DocBin`. Il vérifie la séparation des patients, le nombre de rapports, l’unicité des documents et la correspondance exacte des annotations avec les limites de tokens et les positions dans le texte normalisé. Le corpus d’entraînement couvre 246 rapports de 60 patients et la validation, 83 rapports de 20 autres patients. Les rapports de la partition de test restent réservés à l’évaluation finale.

Le modèle utilise le tokenizer français et le composant statistique `ner` de spaCy 3.8.21, initialisés avec `spacy.blank("fr")`. L’entraînement s’exécute sur CPU sans téléchargement de poids préentraînés, pendant 12 époques avec des lots de 16 rapports, un dropout de 0,2 et une graine fixée à 7. Le modèle est sauvegardé, puis rechargé avant l’évaluation. [Entraînement spaCy](https://spacy.io/usage/training/) · [Reconnaissance d’entités](https://spacy.io/usage/linguistic-features/#named-entities)

Les sept classes sont `LESION`, `ORGAN`, `ANATOMICAL_LOCATION`, `MEASUREMENT`, `UNIT`, `DATE` et `TEMPORAL_REFERENCE`.

## Association des entités et provenance

- Les entités `LESION` ancrent les observations. Les mentions `ORGAN` sont ramenées au vocabulaire du contrat et les expressions `ANATOMICAL_LOCATION` alimentent le champ de localisation. Un libellé ganglionnaire prédit comme lésion peut aussi déterminer l’organe `lymph_node`.
- Les valeurs et les unités doivent être reconnues avant d’être associées. Les règles de contexte rattachent les mesures à la lésion et distinguent la mesure courante de l’antérieure. Elles convertissent les centimètres en millimètres, interprètent les axes et appliquent les règles de négation et d’abstention. Les références temporelles prédites sont évaluées au niveau des entités. L’attribution des rôles temporels repose sur les règles de contexte.
- La date d’examen associe une entité `DATE` et un libellé d’examen. Des règles extraient l’identifiant du patient, le repère et le type de lésion ainsi que les alertes de nouvelles lésions. Chaque sortie utilise le [contrat d’extraction](contrat-extraction.md) et reste `pending` pour relecture humaine.

## Reproduction et métriques

Depuis la racine, dans l’environnement virtuel du backend et avec `data/generated` disponible, exécuter les commandes suivantes.

```sh
python -m pip install --require-hashes -r backend/requirements.txt -r backend/requirements-ner.txt
python -m experiments.scripts.train_ner --dataset data/generated --results experiments/artifacts/ner/validation.json
```

`train.spacy`, `validation.spacy` et `model/` sont produits sous `experiments/artifacts/ner/`, ignoré par Git. Le dépôt versionne les [métriques agrégées](../../experiments/results/ner-validation.json). Pour extraire les observations d’un exemple d’entraînement, exécuter depuis `backend/` la commande suivante.

```sh
python -m app.extraction ../data/synthetic/examples/DOC-P051-E02.txt --ner-model ../experiments/artifacts/ner/model
```

La mesure NER exige une classe, un début et une fin identiques à la référence dans un même document. Les précisions, rappels et F1 micro agrègent les vrais positifs, faux positifs et faux négatifs de chaque classe. Pour la sortie structurée, l’évaluateur réutilise l’appariement par recouvrement unique de deux mentions sur la même page, les scores par champ et l’erreur absolue moyenne en millimètres sur les mesures appariées. [Méthode Regex](baseline-regex.md)

| Résultat sur la validation | Valeur |
| --- | ---: |
| Entités exactes | 1 446 / 1 446 |
| Précision, rappel et F1 micro des entités | 1,000 chacun |
| Rapports conformes au schéma | 83 / 83 |
| Mentions de lésion appariées | 170 / 170 |
| Mesures courantes exactes | 159 / 159 |
| Mesures historiques exactes | 115 / 115 |

Les deux méthodes obtiennent les mêmes scores structurés sur cette validation. Pour chacune des deux séries de mesures appariées, l’erreur absolue moyenne est de 0 mm. Les décomptes par classe et par champ sont dans les [résultats complets](../../experiments/results/ner-validation.json).

## Limites

La validation porte sur le texte canonique de rapports synthétiques. Les patients de validation sont distincts, mais les familles de gabarits sont communes aux deux partitions. Le test à gabarits réservés, l’effet de l’OCR et la généralisation aux comptes rendus cliniques restent à mesurer. Les conventions de liaison se limitent au contexte local du compte rendu. Les résultats sont destinés à la recherche et à la démonstration sous relecture humaine.
