# Protocole scientifique OncoTrack AI

## Problématique

Comment l’association d’un grand modèle de langage (LLM), de la recherche documentaire (RAG) et de règles déterministes améliore-t-elle la fiabilité de l’extraction d’informations et du suivi longitudinal à partir de comptes rendus radiologiques oncologiques en français ?

Un même compte rendu peut contenir les mesures actuelles et antérieures d’une lésion, plusieurs lésions d’un même organe, des constatations niées ou incertaines et des unités différentes. L’évaluation doit vérifier chaque mesure, son association à la bonne lésion et au bon examen, ainsi que sa provenance.

## Objectifs

1. Extraire les constatations, leur localisation, les mesures et leurs références temporelles dans un schéma commun avec des passages sources vérifiables.
2. Comparer quatre méthodes sur les mêmes comptes rendus et déterminer lesquelles réduisent les valeurs non étayées sans diminuer excessivement le rappel.
3. Évaluer l’association des lésions entre examens et vérifier séparément les calculs de réponse expérimentale des lésions cibles sur des observations annotées.
4. Présenter les incertitudes, les preuves et les calculs pour permettre la correction et la validation humaines.

## Comparaison prévue

| Méthode | Entrée et traitement |
| --- | --- |
| Regex | Expressions régulières, dictionnaires anatomiques et règles temporelles. |
| NER | Modèle spaCy entraîné sur les annotations d’entraînement et règles d’association des entités. |
| LLM | Extraction JSON à partir du même texte et contrôle de conformité au schéma. |
| LLM, RAG et validation | Même modèle et paramètres comparables, avec références récupérées et vérification déterministe des valeurs, unités, contradictions et preuves. Conserver les étapes intermédiaires pour une éventuelle ablation. |

L’évaluation portera sur des comptes rendus synthétiques francophones associés à des patients fictifs. Les ensembles d’entraînement, validation et test seront disjoints par patient (60 %, 20 %, 20 %), avec des gabarits réservés au test. Les dictionnaires, exemples d’invite, paramètres et critères seront figés avant le test. La base documentaire contiendra des références publiques et exclura les comptes rendus du test et leurs annotations. Un échantillon d’annotations sera relu manuellement. Les réponses simulées serviront aux tests techniques uniquement.

| Mesure | Méthode de calcul prévue |
| --- | --- |
| Précision, rappel et F1 des entités | Appariement exact du type et des bornes sur le même texte. Diviser les vrais positifs par le nombre de prédictions pour la précision et par le nombre d’annotations pour le rappel. F1 est leur moyenne harmonique. |
| Exactitude des mesures associées et erreur absolue | Diviser le nombre de valeurs normalisées exactes, attribuées à la bonne lésion et au bon rôle temporel, par le nombre de mesures annotées. Calculer l’erreur absolue moyenne en mm sur les paires alignées par lésion et rôle, avec la taille du sous-ensemble apparié. |
| Taux de faits non étayés et d’informations manquantes | Diviser les faits produits sans preuve suffisante par les faits produits. Diviser les faits annotés sans prédiction correspondante par les faits annotés. Publier les effectifs et laisser un taux indéfini si son dénominateur est nul. |
| Conformité JSON et temps de traitement | Rapporter la part des sorties conformes parmi tous les rapports soumis, en comptant les échecs. Mesurer sur le même matériel le temps d’extraction par rapport, avec les tentatives et les délais d’attente. Analyser l’OCR séparément. |
| Suivi et moteur expérimental | Pour le suivi, comparer les correspondances aux liens annotés et rapporter la précision et le rappel des liens. Pour les règles, diviser les catégories attendues retrouvées par le nombre de scénarios annotés, y compris `NE`, en fournissant directement les observations validées. Évaluer en plus la chaîne complète pour mesurer la propagation des erreurs. |

## Limites

Le benchmark du jour 18 applique le contrôle de l’extraction au jeu réservé sur le texte de référence. Le journal de l’expérience décrit les limites de l’appariement, de la preuve et de la comparaison des deux modes LLM. [Benchmark d’extraction](benchmark-extraction.md)

Le texte seul ne permet pas de confirmer les mesures sur les images, la qualité des acquisitions ni l’exhaustivité du bilan. Le langage synthétique peut sous-représenter la diversité des comptes rendus et les erreurs d’OCR. Les résultats sur ce corpus décriront le comportement expérimental et ne permettront aucune conclusion sur la performance clinique. Toute sortie susceptible d’être interprétée comme une évaluation médicale doit indiquer son statut expérimental et sa validation humaine.

Les règles, les catégories cibles et les cas de test détaillés figurent dans [le périmètre RECIST 1.1](recist-1.1.md). Le [contrat d’extraction](contrat-extraction.md) définit les unités, les preuves et les règles d’abstention.
