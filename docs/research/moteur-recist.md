# Moteur déterministe RECIST 1.1

Le moteur applique le périmètre expérimental défini au jour 02 aux lésions cibles sélectionnées et aux observations validées de TDM comparables. [Spécification et scénarios R1 à R14](recist-1.1.md)

## Entrées

Depuis `backend/`, exécuter le cas pédagogique versionné dans le dépôt.

```sh
python -m app.recist ../data/synthetic/examples/recist-assessment.json
```

Ce fichier est un exemple synthétique avec les attestations de sélection et de relecture simulées. Le service Python `app.recist.assess_targets` accepte un objet `AssessmentInput` défini dans `app.recist.schema`.

| Champ | Contenu |
| --- | --- |
| `patient_id` | Identifiant du patient. |
| `baseline_examination_id`, `current_examination_id` | Examen initial et visite à évaluer. |
| `targets` | Identités longitudinales explicites, organes, désignations de cible et identifiant du réviseur ayant sélectionné la cible (`selected_by`). |
| `examinations` | Toutes les visites connues entre les deux références, avec leurs dates, patient, modalité, épaisseur de coupe et comparabilité confirmée. |
| `observations` | Par visite, les mesures courantes associées aux cibles, l’axe, la présence, le statut de relecture, le document et les preuves. |
| `new_lesions` | Indication booléenne, ou `null` pour un statut incertain ou inconnu. |

Le calcul exige des cibles de même patient et des observations `validated`. Les preuves reprises de la validation du jour 10 doivent couvrir la mention, la présence, et la mesure avec son axe lorsqu’elle est disponible. Le moteur vérifie la cohérence interne de leurs coordonnées et de leurs textes. Le lien avec le rapport original relève du contrôle de provenance préalable. La comparabilité doit être confirmée par le réviseur, notamment après un changement de technique, une intervention locale ou une fusion de lésions.

## Calcul et règles

Les diamètres sont exprimés en millimètres décimaux avec la précision de stockage des observations. Les cibles ganglionnaires utilisent le petit axe et les autres cibles le grand axe. À l’examen initial, les seuils respectifs sont 15 mm et 10 mm. Le moteur vérifie la limite de cinq cibles et de deux par organe. Les organes déjà normalisés, dont les ganglions et les poumons, servent de groupes de comptage. Le code `other` est traité comme un groupe unique conservateur. [RECIST 1.1, sections 3 et 4.2](https://recist.eortc.org/recist/wp-content/uploads/sites/14/2025/12/RECISTGuidelines.pdf)

Les visites sont triées par date dans l’intervalle d’évaluation. La somme initiale `B` et les sommes des visites antérieures admissibles déterminent le nadir `N`. La plus ancienne visite est retenue en cas d’égalité. La somme courante `C` peut mettre à jour le nadir utilisé lors d’une visite ultérieure. Une visite connue dont les observations sont incomplètes, non comparables ou dont la réapparition reste à interpréter bloque l’établissement du nadir requis.

| Règle de priorité | Catégorie |
| --- | --- |
| Entrées insuffisantes, incohérence ou réapparition à revoir | `NE` |
| Toutes les cibles non ganglionnaires ont disparu et tous les ganglions cibles ont disparu ou sont sous 10 mm au petit axe | `CR` |
| `C ≥ 1,20 × N` et `C − N ≥ 5 mm` | `PD` |
| `C ≤ 0,70 × B` | `PR` |
| Autres situations évaluables | `SD` |

Une disparition confirmée peut contribuer par un zéro dérivé, avec conservation de la mesure source et de la raison anatomique. Un ganglion encore visible sous 10 mm contribue par son petit axe réel. Les lésions visibles sans mesure fiable nécessitent une revue. [Clarifications du comité, questions 2, 8 et 9](https://pmc.ncbi.nlm.nih.gov/articles/PMC5737828/) · [FAQ RECIST](https://recist.eortc.org/recist-1-1/)

Les comparaisons de seuils utilisent `Decimal` avant tout arrondi. Le JSON sérialise les sommes sous forme de chaînes décimales et les variations relatives avec quatre décimales pour affichage. Une variation dont la référence est nulle ou indisponible prend la valeur `null`.

## Résultat et traçabilité

`category` couvre la seule réponse des cibles (`scope: target_lesions`). La réponse globale en essai intègre également les lésions non cibles et l’apparition de nouvelles lésions. Le résultat conserve `new_lesions` et ses alertes dans `warnings`. [Publication RECIST 1.1, sections 4.3.3 à 4.3.5 et tableau 1](https://recist.eortc.org/recist/wp-content/uploads/sites/14/2025/12/RECISTGuidelines.pdf)

Le JSON fournit les références initiale, nadir et courante, leurs sommes et variations, la règle appliquée, les sommes contributives de l’intervalle et les preuves des trois références. `blocking_reasons` identifie les examens et lésions associés aux motifs de non-évaluabilité. `review_status` vaut `pending` à chaque évaluation.

Le cas d’exemple donne `PD` avec `B = 100 mm`, `N = 50 mm` et `C = 60 mm`. La progression de 10 mm et 20 % depuis le nadir est déterminante pour la catégorie des cibles.

## Périmètre de vérification

Les tests couvrent les seuils exacts, leurs voisins, les axes, le nadir, la disparition et la réapparition, les données manquantes, les sélections incohérentes et les alertes distinctes. Les correspondances longitudinales sont fournies dans le cas soumis. Les données cliniques réelles, les situations protocolaires complexes et l’évaluation de la validité clinique restent à étudier. L’interprétation demeure soumise à la relecture humaine.
