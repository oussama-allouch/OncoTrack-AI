# Baseline regex pour l’extraction oncologique

Le module `app.extraction` applique des règles déterministes au texte normalisé page par page. Il retourne un objet conforme au [contrat d’extraction](contrat-extraction.md), avec l’état `pending` et une preuve textuelle pour les champs renseignés.

## Exécuter sur un rapport

Depuis `backend/` avec le virtualenv actif et les dépendances backend installées.

```sh
python -m app.extraction ../data/synthetic/examples/DOC-P051-E02.txt
python -m app.extraction ../data/synthetic/examples/DOC-P014-E02.pdf
```

Pour un PDF scanné, installer Tesseract et le modèle `fra`, puis utiliser la même commande. `--document-id` fournit l’identifiant de la source. Les options `--ocr-language` et `--force-ocr` s’appliquent à la lecture du PDF. [Traitement des documents](../architecture/traitement-documents.md)

## Règles d’extraction

- Associer l’identifiant fictif et la date courante à des libellés explicites. Une date impossible ou plusieurs dates courantes contradictoires laissent le champ vide.
- Chercher la lésion, son organe, sa localisation et sa désignation dans un groupe de phrases contiguës. Une nouvelle page ou une constatation indépendante arrête l’association. Pour l’OCR, une ligne de mesure explicitement libellée peut rejoindre la lésion qui précède immédiatement malgré une ligne vide.
- Associer la mesure au rôle courant ou historique à partir des expressions qui l’entourent. Interpréter les décimales françaises et convertir les centimètres en millimètres. Quand deux axes sont explicitement rapportés, retenir le petit axe ganglionnaire ou le grand axe non ganglionnaire. Les mesures ambiguës, absentes ou non linéaires restent vides.
- Traiter les négations génériques, les disparitions et les nouvelles lésions explicites. Les lésions sans désignation restent de type `unknown`. Un signal de doute, des mesures contradictoires, une localisation répétée sans repère ou une source OCR peuvent déclencher une relecture.

## Résultats initiaux

Évaluation sur le corpus synthétique `0.1.0`, graine `20261211`, avec les **83 rapports de validation de 20 patients**. L’entrée est le texte de référence normalisé, ce qui isole les règles d’extraction de la lecture PDF et de l’OCR. Le script valide les sorties avec le schéma JSON et calcule les agrégats. [Résultats JSON](../../experiments/results/regex-validation.json)

| Élément évalué | Correct | Précision | Rappel | F1 |
| --- | ---: | ---: | ---: | ---: |
| Mentions de lésion | 170 | 1,000 | 1,000 | 1,000 |
| Organes | 170 | 1,000 | 1,000 | 1,000 |
| Localisations | 170 | 1,000 | 1,000 | 1,000 |
| Mesures courantes | 159 | 1,000 | 1,000 | 1,000 |
| Mesures antérieures | 115 | 1,000 | 1,000 | 1,000 |

Les valeurs appariées donnent une erreur absolue moyenne de **0,0 mm** pour les 159 mesures courantes et les 115 mesures antérieures. Les trois champs par document (`patient_id`, `exam_date`, `new_lesions`) concordent chacun sur 83 rapports, et les 83 sorties sont conformes au schéma.

Deux mentions sont appariées si leurs extraits se chevauchent sur la même page et si ce chevauchement est unique des deux côtés. Pour chaque champ de lésion, une valeur connue correcte compte comme vrai positif. Une valeur connue sans correspondance compte comme faux positif, et une valeur attendue manquante comme faux négatif. Une valeur incorrecte compte dans les deux catégories. Les valeurs `null` et `unknown` sont exclues des positifs par champ. Pour les champs par document, l’égalité concerne aussi `null`. L’erreur moyenne n’utilise que les mesures présentes des deux côtés des paires appariées.

La validation utilise les mêmes familles de gabarits que l’entraînement. Les scores décrivent ce corpus et ses formulations prévisibles. L’évaluation sur les gabarits réservés au test, l’effet des erreurs d’OCR et la généralisation aux comptes rendus cliniques restent à mesurer. Les correspondances entre phrases éloignées et les mentions complexes au sein d’une même phrase restent limitées.

### Reproduire les métriques

Depuis la racine, utiliser un virtualenv contenant les dépendances de `backend/requirements.txt` et de `data/synthetic/requirements.txt`. Générer le corpus de référence si nécessaire. [Instructions de génération](../../data/DATASET_CARD.md)

```sh
python -m experiments.scripts.evaluate_regex --dataset data/generated
```

L’option `--output` enregistre les mêmes agrégats au format JSON. La commande évalue la partition définie dans `splits/validation.json`.
