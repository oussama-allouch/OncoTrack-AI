# OncoTrack AI · Portfolio d’Oussama Allouch

**En une phrase.** Prototype de recherche qui transforme des comptes rendus oncologiques synthétiques en observations traçables et suit les mesures relues au fil des examens.

## Présentation

OncoTrack AI aborde le problème de l’association entre un diamètre, une lésion et un temps d’examen. Une valeur sans contexte peut conduire à une mauvaise comparaison longitudinale. Le prototype relie donc chaque proposition à sa source et laisse l’utilisateur corriger ou confirmer l’observation avant un calcul limité aux lésions cibles.

J’ai développé une interface React/TypeScript, une API FastAPI et un modèle PostgreSQL versionné par Alembic. Le même contrat relie Regex, un NER spaCy entraîné sur CPU, et un LLM local avec ou sans recherche FAISS. La validation des extraits, les versions relues et les motifs d’abstention permettent de retracer le calcul et le PDF final. Docker Compose initialise une base vierge et GitHub Actions teste les suites et le parcours navigateur.

La comparaison repose sur un jeu réservé de 76 comptes rendus, deux gabarits exclusifs et des patients séparés. Regex obtient 99,37 % de F1 pour les mentions, mais 26/147 mesures actuelles exactes. spaCy obtient 20/147 et les deux variantes Qwen 0/147. Ces résultats ont conduit à isoler les erreurs d’association temporelle et de preuve. Les compétences mises en jeu couvrent NLP, conception de données, validation, développement full-stack, expérimentation et intégration continue. [Rapport scientifique](FINAL_REPORT.md)

## CV en français

- Développé un prototype React/FastAPI/PostgreSQL pour l’extraction traçable et le suivi longitudinal de comptes rendus oncologiques synthétiques.
- Entraîné un NER français avec spaCy et comparé quatre méthodes dans un benchmark patient-disjoint de 76 rapports et 304 tentatives.
- Automatisé l’import PDF/TXT avec OCR, la relecture et un calcul déterministe des cibles RECIST jusqu’à l’export PDF, avec Playwright et GitHub Actions.

## English résumé

- Built a React, FastAPI and PostgreSQL research prototype for source-grounded extraction and longitudinal analysis of synthetic oncology reports.
- Trained a French spaCy NER model and evaluated four extraction approaches in 304 attempts across 76 patient-disjoint held-out reports.
- Automated a Docker Compose workflow covering OCR, source review, target lesion response assessment and approved PDF export.

## Publication LinkedIn proposée

J’ai terminé OncoTrack AI, un projet académique sur l’extraction et le suivi de mesures dans des comptes rendus oncologiques synthétiques en français.

J’ai comparé Regex, spaCy NER, un LLM local et le même LLM avec RAG. Sur 76 rapports réservés, la méthode Regex détecte les mentions avec un F1 de 99,37 %, mais ne récupère exactement que 26 des 147 mesures actuelles. Ce résultat met en évidence la difficulté de lier une mesure à la bonne lésion et à la bonne date.

Le prototype permet de revenir au passage source, de corriger la proposition et de suivre les mesures validées jusqu’à une synthèse PDF. Le dépôt publie les méthodes, les métriques, les limites et un scénario de démonstration reproductible. [Dépôt OncoTrack AI](https://github.com/oussama-allouch/OncoTrack-AI)

## Candidatures Master

| Domaine | Ce que le projet permet de montrer |
| --- | --- |
| IA en santé | Évaluation d’un outil de recherche avec provenance, correction humaine et limites d’usage explicites. |
| Imagerie médicale | Compréhension des rapports d’imagerie, des axes et de la comparabilité. Expérience de l’OCR de pages et de la visualisation longitudinale. |
| Génie biomédical | Traduction d’une spécification de mesure en contraintes testées, suivi des unités et des incertitudes. |
| Health Data Science | Conception d’un corpus, séparation par patient, analyse de sous-groupes et comparaison des dénominateurs. |
| Computer Vision | Prétraitement de scans synthétiques de documents et OCR. Une extension vers les images médicales exigerait une évaluation dédiée. |
| IA appliquée | Intégration de modèles locaux, validation de sorties, comparaison de baselines, services backend et tests reproductibles. |

## Présentations orales

**30 secondes.** OncoTrack AI analyse des comptes rendus oncologiques synthétiques. J’ai comparé quatre méthodes d’extraction, développé une interface de relecture et isolé le calcul des lésions cibles dans un moteur déterministe. Le benchmark montre qu’un modèle peut reconnaître la mention d’une lésion sans retrouver la bonne mesure. L’application rend cette différence visible en reliant chaque proposition au passage source.

**1 minute.** Le point de départ est un problème d’association : un compte rendu contient plusieurs foyers et peut rappeler une mesure antérieure dans le même paragraphe. J’ai généré un corpus synthétique en français et réservé des patients et des gabarits au test. Les 304 tentatives montrent que la difficulté porte surtout sur le lien entre une mesure, une lésion et une date. Sur 147 mesures actuelles, Regex en récupère 26, spaCy 20 et les deux modes Qwen zéro dans cette configuration. L’interface conserve la preuve, permet une correction humaine et calcule ensuite une catégorie limitée aux lésions cibles. La démonstration tourne sur une pile Docker avec PostgreSQL et des tests navigateur.

**3 minutes.** Ouvrir sur la difficulté du suivi d’une mesure à travers plusieurs rapports. Montrer les extraits de preuve et les deux dates du scénario. Décrire la génération des 405 rapports avec un état clinique simulé et trois formats, puis la séparation des 100 patients. Expliquer que les deux gabarits réservés testent l’association temporelle sur des formulations nouvelles. Présenter la différence entre règles, entités spaCy, extraction Qwen et enrichissement par trois passages RAG.

Consacrer la deuxième minute au tableau des résultats. Le F1 de mentions de Regex est de 99,37 %, contre seulement 26 mesures actuelles exactes sur 147. Expliquer le rôle du dénominateur, les valeurs inconnues et les rejets de citations. L’écart nul sur les paires appariées ne compense pas la faible couverture. Présenter brièvement les résultats nuls de Qwen et l’absence de gain mesuré avec RAG.

Terminer par le parcours de démonstration. Montrer l’OCR, une correction associée à un extrait, la validation et le graphique de 20 à 13 mm. Expliquer en une phrase la différence entre le nadir utilisé pour une progression et la valeur initiale utilisée pour une réponse partielle. Montrer les références du PDF. Conclure sur un axe d’amélioration mesurable : tester une association entre phrases et en-têtes sur un nouveau jeu réservé avant d’évaluer l’effet sur le suivi et sur le calcul.

## Quinze questions d’entretien

1. **Quel est le signal mesuré ?** Une dimension écrite dans un rapport, liée à une lésion, un axe, un rôle temporel et un extrait.
2. **Pourquoi séparer les patients ?** Pour empêcher que des visites d’un même dossier apparaissent à la fois dans l’entraînement et le test.
3. **Pourquoi réserver les gabarits ?** Pour vérifier la robustesse à certaines formulations indépendamment des identifiants patients.
4. **Quel modèle avez-vous entraîné ?** Le composant NER français de spaCy sur sept classes, sur CPU avec les annotations synthétiques.
5. **Quel est le rôle de Regex ?** Fournir une baseline légère et inspectable, qui repère les champs et les indices de contexte.
6. **Pourquoi le F1 des mentions ne suffit-il pas ?** Une mention appariée peut perdre sa mesure ou recevoir la mesure d’une autre lésion ou d’une autre date.
7. **Que fait le RAG ?** Il recherche des synthèses RECIST encodées par Potion et joint jusqu’à trois passages à l’invite de Qwen.
8. **Que signifie le résultat RAG ?** Aucun gain sur les mesures actuelles pour cette configuration et ce corpus, avec treize sorties conformes.
9. **Qu’est-ce qu’une preuve ?** Une référence de page, une position dans le texte normalisé et l’extrait correspondant.
10. **Comment traitez-vous les valeurs inconnues ?** Elles restent explicites, déclenchent des motifs de relecture et peuvent bloquer le calcul.
11. **Pourquoi combiner validation et correction humaine ?** Le code vérifie la structure et la provenance, tandis que le relecteur contrôle l’interprétation et la comparaison.
12. **Pourquoi déterminer le nadir ?** La progression des cibles se réfère à la plus petite somme admissible antérieure avec un seuil absolu complémentaire.
13. **Comment gérez-vous les ganglions ?** Le moteur emploie le petit axe et distingue sélection initiale et retour sous le seuil de 10 mm.
14. **Comment vérifiez-vous le système intégré ?** Playwright pilote le navigateur sur une base PostgreSQL vierge, contrôle les réponses et rouvre le PDF généré.
15. **Quelle limite traiter en premier ?** La temporalité des mesures éloignées de leur mention, avec validation sur de nouveaux gabarits réservés.
