# RECIST 1.1 et périmètre expérimental

RECIST 1.1 (*Response Evaluation Criteria in Solid Tumors*) standardise la mesure de la réponse tumorale dans les essais sur les tumeurs solides. OncoTrack AI propose une évaluation expérimentale des lésions cibles à une visite, à partir de comptes rendus TDM synthétiques et d’observations validées. [EORTC, RECIST 1.1](https://recist.eortc.org/recist-1-1/) · [Moteur et commande de démonstration](moteur-recist.md)

## Sélection et suivi des lésions

| Terme | Convention retenue |
| --- | --- |
| Examen initial (*baseline*) | Examen de référence explicite, validé avant le calcul. Toute comparaison porte sur le même patient, les mêmes cibles et des acquisitions comparables. |
| Lésion cible non ganglionnaire | Lésion mesurable de façon reproductible, de grand axe ≥ 10 mm à la TDM initiale avec coupes ≤ 5 mm. |
| Ganglion cible | Ganglion pathologique de petit axe ≥ 15 mm à la TDM initiale. Un ganglion pathologique de petit axe ≥ 10 mm et < 15 mm relève du suivi non cible. Le seuil de 10 mm s’apprécie dans le cadre des critères RECIST. |
| Lésion non cible | Autre lésion ou site tumoral à suivre qualitativement, y compris une lésion mesurable qui dépasse le nombre de cibles autorisé. |
| Somme des diamètres cibles | Grand axe pour chaque cible non ganglionnaire et petit axe pour chaque cible ganglionnaire. Suivre les mêmes cibles et conserver la mesure réelle du ganglion cible visible même si son petit axe devient < 10 mm. |
| Nadir | Plus petite somme de diamètres cibles observée depuis l’examen initial, en ne prenant que des évaluations comparables et valides. |

Choisir au plus cinq cibles au total et deux par organe, en tenant compte de la représentativité des sites et de la reproductibilité des mesures. Les organes pairs sont regroupés par type et toutes les chaînes ganglionnaires comptent ensemble comme un organe. Le prototype exige une sélection humaine explicite et des axes confirmés. Les mentions « cible » extraites sont des éléments de preuve pour cette sélection. Les cas en coupes épaisses et les autres modalités sont hors périmètre du calcul initial. [Publication RECIST 1.1, sections 3 et 4.2](https://recist.eortc.org/recist/wp-content/uploads/sites/14/2025/12/RECISTGuidelines.pdf) · [Clarifications du comité, questions 5 et 6](https://pmc.ncbi.nlm.nih.gov/articles/PMC5737828/#S3)

## Calcul à une visite

Soit `B` la somme initiale, `C` la somme à la visite et `N` le minimum de `B` et des sommes admissibles des visites précédentes. Après évaluation, une somme courante admissible peut mettre à jour le nadir des visites suivantes. Comparer avec les valeurs normalisées avant tout arrondi d’affichage.

- Variation relative à l’examen initial (en %) = `100 × (C − B) / B` si `B > 0`.
- Variation relative au nadir (en %) = `100 × (C − N) / N` si `N > 0`. Variation absolue (en mm) = `C − N`.

| Catégorie des cibles | Condition dans le périmètre prévu |
| --- | --- |
| `CR` — réponse complète | Disparition confirmée des cibles non ganglionnaires et petit axe < 10 mm pour chaque cible ganglionnaire. Un petit axe résiduel inférieur à 10 mm peut donc entrer dans une somme non nulle. |
| `PD` — progression des cibles | Augmentation relative ≥ 20 % et augmentation absolue ≥ 5 mm depuis le nadir. Si ces seuils et le seuil de `PR` sont atteints, retenir `PD`. |
| `PR` — réponse partielle | Diminution ≥ 30 % depuis l’examen initial, après vérification des conditions de `CR` et de `PD`. |
| `SD` — stabilité | Données évaluables et critères de `CR`, `PR` et `PD` non atteints. |
| `NE` — non évaluable | Jeu de cibles, appariement, axe, mesure ou comparaison indispensable insuffisamment établi. Rendre le motif explicite. |

Établir d’abord l’évaluabilité et l’état des cibles. Si toutes les conditions anatomiques de `CR` sont satisfaites, une fluctuation des mesures ganglionnaires qui restent sous 10 mm ne déclenche pas de progression à elle seule. Une réapparition, notamment après un nadir à zéro ou lors du franchissement ganglionnaire de 10 mm, demande une relecture. Dans ce premier périmètre, ce cas produit `NE` si une nouvelle classification des cibles dépend de cette interprétation. [Publication RECIST 1.1, sections 4.3 et 4.4.4](https://recist.eortc.org/recist/wp-content/uploads/sites/14/2025/12/RECISTGuidelines.pdf) · [Clarifications du comité, questions 8 et 9](https://pmc.ncbi.nlm.nih.gov/articles/PMC5737828/#S3)

### Abstentions du prototype

- Une somme initiale nulle ou un examen dont le patient, la chronologie ou la comparabilité est incohérent donne `NE`. Quand `N = 0`, laisser la variation relative au nadir indéfinie. Une absence qui persiste et est confirmée peut rester `CR`.
- Une mesure manquante, une association ambiguë ou une visite connue qui empêche d’établir le nadir requis donne `NE`. Le prototype exige les données nécessaires à la somme et ne met pas en œuvre les exceptions protocolaires pour certaines évaluations partielles.
- Distinguer disparition confirmée et visibilité sans mesure fiable. La disparition validée contribue à la somme par une valeur dérivée de `0 mm`. Le comité décrit la possibilité d’une convention de `5 mm` lorsque le radiologue estime qu’une cible est visible mais trop petite pour être mesurée. Le prototype laisse cette mesure absente et demande une relecture.
- Une fusion ou séparation de lésions, un traitement local d’une cible ou un changement de technique qui empêche la comparaison demande une revue hors moteur. La confirmation d’une réponse au fil des visites et la meilleure réponse globale en essai restent hors périmètre.

[Publication RECIST 1.1, sections 4.3.2 et 4.4](https://recist.eortc.org/recist/wp-content/uploads/sites/14/2025/12/RECISTGuidelines.pdf) · [Clarifications du comité, questions 2, 7 et 10](https://pmc.ncbi.nlm.nih.gov/articles/PMC5737828/#S3)

## Nouvelles lésions et réponse globale

La réponse globale à une visite tient compte des cibles, des non-cibles et des nouvelles lésions. Dans les règles complètes, une nouvelle lésion tumorale sans équivoque ou une progression non cible sans équivoque peut établir une progression globale même si les cibles diminuent. Une découverte équivoque demande une appréciation humaine. OncoTrack AI fournit une alerte distincte pour les nouvelles lésions certaines ou suspectes dans le texte et s’abstient de produire une réponse globale. Une mention de nouvelle lésion ne modifie ni la liste initiale des cibles ni leur catégorie à la visite. [Publication RECIST 1.1, sections 4.3.3, 4.3.4 et tableau 1](https://recist.eortc.org/recist/wp-content/uploads/sites/14/2025/12/RECISTGuidelines.pdf) · [EORTC, questions sur les nouvelles lésions](https://recist.eortc.org/recist-1-1/)

Chaque résultat prévu affiche les cibles et les preuves validées, l’examen initial, la visite ayant fixé le nadir, les sommes et variations, la règle appliquée, les alertes et le statut de validation. Étiquette prévue « Évaluation expérimentale des lésions cibles · validation humaine requise ».

## Scénarios de test du moteur

Les sommes `B`, `N` et `C` sont exprimées en mm. Les valeurs hypothétiques supposent des cibles mesurables et validées sauf indication contraire. Les résultats ci-dessous sont des attendus de spécification.

| Cas | `B / N / C` ou situation | Attendu |
| --- | --- | --- |
| R1 | `100 / 100 / 70` | `PR`, seuil inclus de −30 %. |
| R2 | `100 / 100 / 70.1` | `SD`, diminution juste sous le seuil. |
| R3 | `25 / 25 / 30` | `PD`, exactement +20 % et +5 mm. |
| R4 | `20 / 20 / 24.9` | `SD`, +24,5 % et +4,9 mm. |
| R5 | `50 / 50 / 59.9` | `SD`, +19,8 % et +9,9 mm. |
| R6 | `100 / 50 / 60` | `PD`, +20 % et +10 mm depuis le nadir malgré −40 % depuis l’examen initial. |
| R7 | `40 / 40 / 9.9`, une cible non ganglionnaire a disparu et un ganglion reste à 9,9 mm au petit axe | `CR` avec somme non nulle. |
| R8 | `40 / 40 / 10`, même situation avec un ganglion à 10 mm | `PR`, seuil anatomique de `CR` non atteint. |
| R9 | Ganglion cible de petit axe initial 15 mm, puis 3 mm, puis 9 mm | `CR` des cibles à la dernière visite si les autres critères sont réunis. La fluctuation seule reste sous le seuil ganglionnaire. |
| R10 | Candidats ganglionnaires de petit axe initial 14,9 et 15 mm, ou troisième ganglion cible dans une autre chaîne | Le premier est inéligible, le second atteint le seuil. Refuser une troisième cible ganglionnaire. |
| R11 | Lésion non ganglionnaire de 9,9 puis cas distinct de 10 mm à l’examen initial, ou sélection de six cibles | La première est inéligible, la seconde atteint le seuil. Refuser une sélection de six cibles. |
| R12 | `0 / 0 / 12`, cible non mesurée, examen incohérent ou mauvais axe | `NE` pour la cause correspondante. Aucune division par zéro. |
| R13 | `30 / 0 / 0` avec absence confirmée, puis réapparition lors d’une visite distincte | `CR` à la première visite. `NE` et relecture à la visite de réapparition. Variation relative au nadir indéfinie. |
| R14 | `40 / 40 / 28` avec nouvelle lésion signalée, puis variante avec statut des nouvelles lésions inconnu | `PR` des cibles dans les deux variantes. Alerte distincte pour le signalement et indication de donnée inconnue dans la variante. Aucune réponse globale produite. |

## Références

| Source | Publication et version | Consultation |
| --- | --- | --- |
| Eisenhauer EA et al. *New response evaluation criteria in solid tumours: Revised RECIST guideline (version 1.1).* Eur J Cancer 45(2), 228–247. DOI `10.1016/j.ejca.2008.10.026`. [PDF officiel](https://recist.eortc.org/recist/wp-content/uploads/sites/14/2025/12/RECISTGuidelines.pdf) | Janvier 2009, RECIST 1.1 | 10 décembre 2026 |
| Schwartz LH et al. *RECIST 1.1 – Update and Clarification: From the RECIST Committee.* Eur J Cancer 62, 132–137. DOI `10.1016/j.ejca.2016.03.081`. [Manuscrit intégral](https://pmc.ncbi.nlm.nih.gov/articles/PMC5737828/) | Publication en ligne le 14 mai 2016, clarification RECIST 1.1 | 10 décembre 2026 |
| EORTC, *RECIST 1.1 guidelines for solid tumors*. [Page officielle](https://recist.eortc.org/recist-1-1/) | Page web évolutive, recommandations et FAQ RECIST 1.1 | 10 décembre 2026 |

Les références sont liées et les exigences paraphrasées. Vérifier les droits de réutilisation avant d’intégrer des passages à la future base documentaire.
