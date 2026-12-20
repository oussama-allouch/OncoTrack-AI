# Suivi longitudinal des lésions

Le service `backend/app/longitudinal/` construit une chronologie à partir des résultats d’extraction structurés d’un patient fictif. Il conserve les observations, leurs preuves textuelles et leurs correspondances proposées. Toutes les associations restent à valider par un humain avant un calcul RECIST.

## Exécution

Depuis `backend/`, avec l’environnement Python du projet.

```sh
python -m app.longitudinal ../data/synthetic/examples/longitudinal-tracking.json
```

L’entrée JSON contient `patient_id` et un tableau `reports` de résultats conformes au [contrat d’extraction](contrat-extraction.md). Chaque rapport doit identifier ce patient et contenir une date ISO `AAAA-MM-JJ`. Les dates et les identifiants de documents doivent être uniques, ainsi que les identifiants de lésions dans chaque document. Les rapports d’une même date demandent une réconciliation préalable. Les enveloppes RAG et de validation fournissent leur résultat commun sous la clé `extraction`. Il faut réunir ces objets dans `reports` après le contrôle de provenance du jour 10.

L’exemple versionné utilise trois comptes rendus du patient d’entraînement P051 (21 mars, 23 mai et 24 juillet 2024), extraits avec Regex à partir du texte canonique synthétique. La lésion du segment II reste à 24 mm. Celle du segment VI passe de 48 à 47 puis 48 mm. Les deux liens de la dernière visite sont proposés avec les mesures des deux documents sources.

## Règles d’association

Les examens sont triés chronologiquement et les mentions triées par identifiant local à l’intérieur de chaque rapport. Les identifiants `T001`, `T002`, etc. sont propres à la chronologie reconstruite. Les identifiants locaux `L001`, `L002`, etc. peuvent changer de lésion entre examens. Le service compare les observations aux pistes déjà établies au début de la visite.

| Situation | Décision proposée |
| --- | --- |
| Repère explicite unique et anatomie compatible | Association par `reported_marker`. |
| Organe et localisation connus identiques et candidat unique | Association par `anatomical_site`, sauf contradiction de mesure historique comparable. |
| Plusieurs candidats de même site | La mesure antérieure citée peut les départager si elle correspond exactement à une seule mesure courante de l’examen précédent, avec axes connus et comparables et preuves présentes. |
| Repère en conflit, localisation imprécise, mesures insuffisantes ou égales, observations concurrentes | `ambiguous`, avec motif et identifiants de candidats. |
| Première mention individualisable sans candidat compatible | `first_observation`, avec création d’une piste en attente de relecture. |

La comparaison des chaînes utilise la normalisation Unicode NFC, la casse et les espaces. Une incompatibilité anatomique connue bloque même un repère identique. Un repère différent au même site et les candidats concurrents restent à réconcilier. Tous les candidats d’une association ambiguë sont réservés contre une attribution concurrente pendant la même visite. La taille courante et l’ordre des mentions ne servent jamais à déduire l’identité. Une nouvelle mention individualisable peut correspondre à une lésion déjà connue par le clinicien.

## Chronologie et variations

La sortie JSON versionnée contient `timeline`, avec les rapports ordonnés, et `tracks`, avec l’historique de chaque piste. Chaque ligne d’observation conserve l’objet `lesion` issu de l’extraction, le statut, le motif, les candidats, la piste retenue le cas échéant et le statut `pending`. Les références d’historique identifient le document, la date et la mention et renvoient ainsi aux preuves intégrales de la chronologie. `unresolved_track_ids` répertorie les pistes impliquées dans une association ambiguë. `not_observed_track_ids` indique les pistes sans observation ni candidat à cette date. L’absence de mention laisse la présence inconnue. Le champ `new_lesions` conserve exactement l’information du compte rendu.

Pour une association proposée, `change.reference` désigne la dernière observation associée. Les variations portent sur les mesures courantes en millimètres de deux examens adjacents de la chronologie, avec un même axe connu, une présence cohérente et les preuves de mesure et d’axe présentes. Le calcul utilise `Decimal` avec 32 chiffres significatifs. La différence est `courante − précédente` et le pourcentage est `100 × différence / précédente`. Les nombres calculés sont sérialisés sous forme de chaînes décimales. Les mesures manquantes, la présence incertaine, les preuves manquantes, les axes incompatibles, le conflit avec une mesure historique citée et un examen intermédiaire sans association exploitable donnent des variations nulles avec motif. Une valeur de référence explicitement nulle permet la différence absolue et laisse le pourcentage indéfini (`null`). Aucune mesure n’est imputée à partir d’une formulation de disparition.

## Vérification technique sur la validation synthétique

Depuis la racine, après génération du corpus de référence (graine `20261211`).

```sh
python -m experiments.scripts.evaluate_tracking --output experiments/results/tracking-validation.json
```

L’évaluation isole l’association en utilisant les **extractions structurées annotées** de 20 patients et 83 documents de validation. Les liens de référence `lesion_links` sont utilisés après la construction de chaque chronologie pour calculer les métriques. Le prédécesseur attendu est la dernière mention annotée de la même lésion, y compris après un examen où elle n’est pas mentionnée. Une reprise qui saute une mention ambiguë compte comme un lien exact manqué et un lien proposé différent, même si l’identité est correcte.

| Mesure | Résultat observé |
| --- | ---: |
| Observations | 170 |
| Liens exacts proposés | 120 |
| Autres liens proposés | 4 |
| Liens exacts manqués | 8 |
| Propositions entre observations de même identité annotée | 124 / 124 |
| Observations ambiguës / premières observations | 4 / 42 |
| Précision des liens exacts | 96,77 % |
| Rappel des liens exacts | 93,75 % |
| F1 | 95,24 % |

[Résultats JSON](../../experiments/results/tracking-validation.json)

## Limites

- Les formulations anatomiques synonymes, les changements de repères, les fusions et divisions de lésions exigent une réconciliation humaine.
- Les entrées ont le statut `pending`. Le service applique des vérifications structurelles et conserve les preuves, dont le rattachement au texte normalisé relève du validateur du jour 10. La comparabilité des acquisitions et la sélection des cibles relèvent du moteur RECIST et de la relecture humaine.
- Les résultats sont des propositions en mémoire, propres à l’ensemble des rapports fourni. Leur persistance et leur exposition via API viendront lors des étapes correspondantes de la feuille de route. Les variations restent descriptives.
- Les scores portent sur des annotations structurées synthétiques de validation. L’effet des erreurs d’extraction et d’OCR sur les associations, les rapports réels et les gabarits réservés au test restent à évaluer.
