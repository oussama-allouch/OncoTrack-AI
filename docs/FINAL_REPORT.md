# OncoTrack AI

## Extraction traçable et suivi longitudinal de comptes rendus oncologiques

**Oussama Allouch** · Intelligence artificielle et science des données · Faculté des sciences et techniques de Tanger · 29 décembre 2026

### Résumé

Cette étude évalue la capacité de quatre méthodes à extraire des mesures de lésions depuis des comptes rendus oncologiques synthétiques en français. Elle distingue la détection d’une mention, l’association d’une mesure au bon foyer et à la bonne date, la vérification de sa provenance et son utilisation dans un calcul longitudinal. Le corpus comporte 405 rapports simulés pour 100 patients fictifs. L’évaluation finale porte sur 76 rapports de 20 patients distincts, décrits par deux gabarits réservés. Les quatre approches, Regex, spaCy NER, Qwen2.5-3B-Instruct et Qwen avec contexte RAG, ont réalisé 304 tentatives. Regex atteint 99,37 % de F1 des mentions et retrouve 26 des 147 mesures actuelles. Le modèle spaCy atteint 92,57 % de F1 des mentions et retrouve 20 mesures. Les deux variantes Qwen obtiennent zéro mesure exacte dans cette configuration. Le pipeline intègre la correction humaine, la traçabilité des sources, un calcul reproductible limité aux lésions cibles et l’export d’une synthèse approuvée. La faible couverture des mesures sur les formulations réservées demeure le résultat scientifique central.

## 1. Introduction et problématique

La comparaison de comptes rendus successifs requiert de retrouver la même lésion, les dimensions pertinentes, leurs axes et les examens auxquels elles se rapportent. Un paragraphe peut mêler une mesure antérieure et une mesure actuelle, utiliser des centimètres et des millimètres, ou mentionner un foyer douteux. Une erreur d’association peut changer la somme d’un examen et, par propagation, une catégorie fondée sur cette somme. Un système doit donc pouvoir remonter de la catégorie au contexte d’origine et expliciter ses abstentions.

La question étudiée est la suivante : quelles mesures peuvent être récupérées et reliées à un passage précis lorsqu’une formulation diffère de celles utilisées en développement ? La seconde question est logicielle : comment empêcher la propagation d’un champ inconnu vers un résultat numérique présenté comme complet ? Les livrables répondent à ces questions par une comparaison contrôlée des extracteurs et par un parcours où la relecture humaine intervient avant le calcul déterministe.

Les entrées sont des documents textuels ou des images de pages de comptes rendus. Les valeurs proviennent d’énoncés textuels. Le projet ne réalise pas d’inférence sur des voxels, de calcul de diamètre à partir d’une image, ni de segmentation anatomique. L’OCR transforme des pixels de page en texte. La visualisation de lésions représente des trajectoires de mesures associées à des examens.

## 2. Contexte médical et travaux de référence

RECIST 1.1 formalise l’évaluation de la réponse tumorale dans des contextes définis. La mesure de lésions cibles suppose une acquisition comparable, une sélection de foyers de référence et une distinction entre les axes applicables. Les lésions non cibles et nouvelles contribuent à la réponse globale selon des règles qui dépassent une somme de cibles. Le comité a publié des clarifications sur les ganglions, la disparition et la réapparition, les visites et la comparabilité. [Eisenhauer et al., 2009](https://pubmed.ncbi.nlm.nih.gov/19097774/) · [Schwartz et al., 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5737828/) · [FAQ EORTC](https://recist.eortc.org/recist-1-1/)

Trois familles de méthodes motivent l’étude. Les règles textuelles encodent des patrons inspectables. La reconnaissance d’entités apprend à délimiter des segments, puis une étape d’association reconstruit les relations. Un modèle génératif peut proposer la structure complète à partir d’une consigne. Le contexte documentaire RAG apporte des passages pertinents, mais l’existence d’une citation documentaire ne constitue jamais une preuve propre au patient. Les documents de référence alimentent la terminologie et les règles étudiées. [Documentation spaCy](https://spacy.io/usage/linguistic-features/#named-entities) · [Fiche Qwen2.5](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) · [Corpus RECIST versionné](../data/knowledge/recist-fr.json)

## 3. Corpus, génération et partitions

Le corpus est généré avec la graine `20261211`. Les dates, pseudonymes, types de lésions, trajectoires et documents sont fictifs. Cinq contextes de simulation organisent le vocabulaire. Le générateur produit dix scénarios, dont l’apparition, la disparition, l’ambiguïté de localisation, la mesure manquante et la variation de formulation. Les formats sont le TXT, le PDF avec couche texte et le PDF scanné à partir d’une page synthétique. Les scans incorporent une dégradation légère, contrôlée par le générateur. Les fichiers de référence comprennent les textes, les entités et les liens longitudinaux. Seuls les exemples de démonstration sont versionnés avec le générateur et les méthodes. Le dépôt ne présente pas de licence de redistribution explicite pour le projet. Les modèles externes ont chacun leurs conditions. [Fiche du corpus](../data/DATASET_CARD.md) · [Fiche Qwen GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF) · [Fiche Potion](https://huggingface.co/minishlab/potion-multilingual-128M)

| Partition | Patients | Rapports | TXT | PDF texte | PDF scanné |
| --- | ---: | ---: | ---: | ---: | ---: |
| Entraînement | 60 | 246 | 147 | 74 | 25 |
| Validation | 20 | 83 | 50 | 25 | 8 |
| Test | 20 | 76 | 45 | 23 | 8 |
| Total | 100 | 405 | 242 | 122 | 41 |

La séparation se fait par patient, avec stratification par contexte. Toutes les visites d’un patient restent dans une partition. Deux gabarits sont réservés au test, qui inverse ou éloigne souvent l’ordre des indices temporels familiers. Le générateur et le lanceur vérifient les distributions, la disjonction des patients et l’exclusivité des gabarits. Le corpus documentaire RAG contient des références RECIST, alors que les annotations restent dans la branche d’évaluation. Les termes anatomiques et les unités demeurent partagés entre partitions. L’indépendance des patients ne suffit donc pas à garantir l’indépendance de toutes les variations linguistiques.

## 4. Prétraitement et représentation de la provenance

Pour un PDF, PyMuPDF lit la couche texte lorsqu’elle est exploitable. Les pages raster nécessitent Tesseract français. Le traitement borne la taille du fichier, le nombre de pages, la surface du rendu, le délai OCR par page et la quantité de texte. Les pages conservent leur ordre et l’origine de lecture. Les blancs et les fins de ligne sont normalisés. Une preuve identifie sa page, ses offsets dans le texte normalisé et son extrait. La logique du navigateur convertit les offsets Unicode au moment de surligner la preuve. Cela évite de déplacer le surlignage lorsque le texte inclut des caractères représentés par plusieurs unités UTF-16.

Les entrées d’entraînement de spaCy utilisent le texte normalisé de référence et les mêmes conventions d’offsets que l’évaluation. L’expérimentation finale fournit les transcriptions de référence aux quatre méthodes. Elle contrôle donc la comparaison des extracteurs, mais ne mesure pas leur robustesse aux erreurs du moteur OCR. En exploitation de démonstration, le texte peut provenir de l’OCR et contenir des altérations de virgules, d’unités ou de noms. L’utilisateur dispose de l’aperçu et de la source pour relire le résultat. [Traitement des documents](architecture/traitement-documents.md) · [Contrat d’extraction](research/contrat-extraction.md)

## 5. Méthodes et architectures

**Regex.** Des expressions régulières repèrent les dates, les ancres de lésion, les mesures et leurs unités. Les règles locales attribuent les valeurs et leur rôle actuel ou antérieur. Les valeurs en centimètres sont converties en millimètres avec une représentation préservant la distinction entre zéro et valeur inconnue. La méthode est économique et inspectable. Sa dépendance aux frontières de phrases et à la proximité des indices peut faire perdre des mesures éloignées de leur ancre.

**spaCy NER.** Le modèle statistique effectivement entraîné part de `spacy.blank("fr")` et utilise sept classes d’entités. Le protocole utilise 12 époques, des lots de 16, un dropout de 0,2 et la graine 7, sur CPU. Les entités prédites sont ensuite associées par des règles. Cette conception permet de mesurer la détection de segments séparément du raccord temporel. Le checkpoint reste local et la commande d’entraînement permet de le recréer. [Entraînement et validation](research/ner-spacy.md)

**Qwen.** Qwen2.5-3B-Instruct est un modèle causal préentraîné de type Transformer. Le projet évalue la version GGUF Q4_K_M via llama.cpp, avec une consigne française, une température nulle et une réponse JSON sous contrainte. Pydantic contrôle les types et la structure, puis la vérification d’extraits reconstruit les positions de preuve. Une réponse peut être rejetée malgré un JSON valide lorsque sa citation ne se rattache pas à la mention ou à la page attendue. Les valeurs privées de preuve admissible deviennent inconnues ou conduisent au rejet selon le type d’erreur. Aucun entraînement ou affinage Qwen n’a été réalisé dans ce projet. [Contrôle des preuves](research/extraction-llm.md)

**Qwen + RAG.** Neuf sections françaises synthétisent et référencent la littérature RECIST. Elles sont découpées en passages d’au plus 450 caractères. Potion Multilingual 128M encode ces passages. FAISS `IndexFlatIP` classe les vecteurs normalisés par produit scalaire. Jusqu’à trois passages sont ajoutés à la requête Qwen. Potion est une dépendance préentraînée et le projet ne réentraîne pas l’encodeur. Le système conserve l’identifiant, la version, le passage et l’URL de chaque citation. Les preuves relatives aux patients sont résolues exclusivement dans le rapport. [Index et références](research/rag.md)

## 6. Protocole expérimental

La validation interne a servi au développement des règles, à l’entraînement et à l’évaluation des entités. Les versions des poids, du corpus, des invites et des contrats ont été enregistrées avant les 304 tentatives de la comparaison réservée. Les deux analyses diagnostiques effectuées après la mesure sont distinctes du benchmark et n’en changent pas les scores. Aucune sélection optimisée sur le jeu réservé n’est revendiquée. Regex reste le parcours de référence interactif par sa disponibilité locale, sans exigence de poids ni de serveur. Le benchmark permet de juger sa couverture et ses limites dans cette configuration.

Le F1 des mentions exige un recouvrement unique et réciproque dans la même page. Une mesure exacte doit correspondre à la valeur annotée de la mention appariée et au bon rôle temporel. Un échec est une omission au niveau des champs. Une valeur inconnue reste absente du calcul des écarts appariés, ce qui impose de publier conjointement l’effectif de ces paires. L’exactitude des mesures divise les valeurs exactes par toutes les mesures annotées. Le score NER exige la classe et les bornes exactes. La latence couvre une tentative avec validation, et comprend la recherche pour RAG. Le chargement initial est exclu. Les LLM utilisent deux slots sur une GTX 1650 Ti via Vulkan, tandis que Regex et spaCy sont mesurés séquentiellement. [Protocole et empreintes](research/benchmark-extraction.md) · [Agrégats JSON](../experiments/results/extraction-test.json)

## 7. Résultats

| Méthode | JSON conformes / 76 | F1 des mentions | Mesures actuelles exactes / 147 | Mesures antérieures exactes / 103 | Latence médiane |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regex | 76 | 99,37 % | 26 | 6 | 0,79 ms |
| spaCy NER | 76 | 92,57 % | 20 | 6 | 18,49 ms |
| Qwen local | 16 | 26,09 % | 0 | 0 | 15,03 s |
| Qwen + RAG | 13 | 13,19 % | 0 | 0 | 18,84 s |

![Résultats comparatifs des quatre méthodes](../experiments/results/extraction-test.png)

Le modèle spaCy obtient 87,08 % de F1 sur les entités exactes du test, avec 1 082 vrais positifs, 78 faux positifs et 243 faux négatifs. En validation sur des gabarits de développement, il avait identifié exactement 1 446 entités sur 1 446. La différence montre l’influence de la formulation sur ce corpus. Pour les paires de mesures connues, l’erreur absolue moyenne est de 0 mm avec Regex (26 mesures actuelles et six antérieures) et spaCy (20 et six). Le dénominateur réduit limite fortement la portée de cette moyenne. Aucune paire exploitable ne permet de calculer cette erreur pour Qwen.

### Analyse des erreurs

Les mesures exactes de Regex et spaCy se concentrent sur l’inventaire anatomique. Les quatre méthodes obtiennent 0/63 sur les mesures actuelles du gabarit chronologique. Dans un exemple, l’organe se trouve dans une phrase qui précède l’ancre et échappe à l’association, alors que les mesures restent présentes. Dans un autre, des en-têtes d’examen interrompent le regroupement de plusieurs valeurs. L’amélioration la plus directement motivée par ces observations est l’association entre phrases et en-têtes avec conservation explicite de la date de la mesure.

Les deux variantes Qwen restent à égalité sur les 76 rapports pour le nombre de mesures actuelles exactes. La variante RAG conserve 39 citations sur ses 13 sorties conformes et produit trois sorties conformes de moins. Les citations introuvables ou ambiguës expliquent 52 échecs en LLM seul et 59 en RAG. Un diagnostic montre que le modèle peut proposer les bonnes valeurs avec une preuve liée au mauvais niveau de la structure. Les résultats quantifient la combinaison d’un modèle, d’une invite et d’un contrôleur strict. Ils ne permettent pas d’attribuer la totalité des échecs au modèle génératif ni de conclure sur d’autres configurations.

Les métriques de segmentation (Dice, IoU), de détection sur images et de discrimination diagnostique (ROC-AUC, sensibilité, spécificité) ne correspondent pas à la tâche étudiée. Le suivi longitudinal dispose d’une mesure distincte sur validation : 120 liens prédécesseurs exacts parmi 124 prédits et 128 attendus, F1 de 95,24 %. Cette expérience emploie les annotations d’entrée, ce qui retire une source d’erreurs présente dans l’application. [Métriques de suivi](../experiments/results/tracking-validation.json)

## 8. Mesure, suivi et calcul RECIST

La mesure calculée dans le prototype est une valeur extraite d’un texte ou corrigée manuellement. La sortie automatique reste une proposition. La correction crée une version de relecture liée à une preuve. Le test peut simuler la validation par un rôle de relecteur local. Il ne représente pas une validation de mesures par un clinicien sur des examens réels.

L’association longitudinale propose des liens fondés sur des repères, l’anatomie, la comparabilité et les mesures antérieures. Un lien ambigu reste sans correspondance. Le moteur exige une sélection explicite de cibles, la confirmation des correspondances et des examens comparables. Les cibles non ganglionnaires utilisent le grand axe et un seuil initial de 10 mm dans le périmètre TDM, les ganglions le petit axe et un seuil de 15 mm. Le calcul borne la sélection à cinq cibles, dont deux par organe.

| Situation évaluée | Règle expérimentale |
| --- | --- |
| CR | Disparition des cibles non ganglionnaires et disparition ou petit axe inférieur à 10 mm pour les ganglions cibles. |
| PD | Somme courante d’au moins 120 % du nadir historique et augmentation absolue d’au moins 5 mm. |
| PR | Somme courante au plus égale à 70 % de la somme initiale, après contrôle des règles prioritaires. |
| SD | Autre situation évaluable. |
| NE | Donnée requise absente, visite incomparable, preuve incohérente ou réapparition à relire. |

La somme initiale et les sommes antérieures admissibles établissent le nadir. Le moteur compare les décimaux avant arrondi d’affichage. Un ganglion résiduel de 9,9 mm peut contribuer à la somme et satisfaire la règle de CR. Un accroissement de 20 % avec seulement 4 mm d’écart ne satisfait pas la règle de PD. Une visite manquante susceptible de changer le nadir empêche une catégorie évaluée. L’apparition est signalée séparément, y compris lorsque les cibles régressent. Les lésions non cibles et les confirmations propres à un protocole demandent une évaluation distincte. [Moteur et scénarios](research/moteur-recist.md) · [RECIST 1.1](https://recist.eortc.org/recist-1-1/)

## 9. Architecture de l’application

```text
Navigateur React → Nginx / Vite → FastAPI → Services → PostgreSQL
                                     ↓
                       Documents, extraction et moteur RECIST
```

Le frontend React, TypeScript et Tailwind présente le tableau de bord, les dossiers et examens, la lecture de documents, l’analyse, le suivi, les synthèses et le benchmark. La même interface utilise Vite pendant le développement et Nginx dans Compose. L’API FastAPI utilise des schémas stricts, des dépendances de session et de rôle, et des opérations applicatives séparées de la couche SQLAlchemy. La base PostgreSQL conserve les relations et les éléments de provenance. Alembic applique les révisions avant la mise en service.

L’API distingue les erreurs de saisie, d’accès, de disponibilité et de conflit métier. Le service permet l’examen des PDF, l’importation TXT, l’extraction et la liaison d’un brouillon aux versions relues. La synthèse conserve des instantanés des références et un motif de décision. Le téléchargement PDF est autorisé après approbation. Les logs de test enregistrent les résultats de vérification, tandis que les citations sont visibles via les routes autorisées.

Le contrôle de provenance fournit une explication vérifiable au niveau du document. Il ne cherche pas à attribuer une décision à des pixels ou à des neurones. La décision du moteur dispose d’une règle, de sommes et d’identifiants sources. La décision du relecteur reste distincte du résultat technique. [Diagrammes et modules](architecture.md)

## 10. Démonstration, tests et reproductibilité

Le parcours part d’un volume PostgreSQL neuf. Un administrateur local crée un dossier et enregistre les examens. Les imports couvrent un PDF texte, un TXT et un scan synthétique. Le relecteur vérifie les extraits, corrige une valeur et valide les versions requises. Le suivi emploie deux observations confirmées de 20 et 13 mm. Le moteur renvoie PR pour les cibles. La synthèse est générée, approuvée, téléchargée et rouverte pour vérifier les références. Les captures proviennent de cette pile et contiennent des données fictives. [Démonstration](demo_guide.md) · [Rapport de tests](testing_report.md)

![Tableau de bord du prototype pendant la démonstration synthétique](screenshots/dashboard.png)

Trois niveaux de reproductibilité sont distingués. Les suites Python et frontend valident les invariants et les contrats applicatifs. Le test navigateur vérifie le chemin complet dans un environnement isolé. La reproduction scientifique charge les poids locaux exacts, régénère le corpus et répète l’évaluation figée. Le temps et certains résultats d’inférence peuvent varier avec la version de l’exécuteur et le matériel. Les agrégats, configurations et commandes sont publiés, les poids et les sorties individuelles restent locaux.

## 11. Éthique, confidentialité et sécurité

Le corpus ne contient aucun dossier réel. La saisie et la documentation invitent à utiliser des cas fictifs. Les rôles locaux limitent certaines opérations, les sessions sont révocables et les fichiers sont contrôlés en taille, type et provenance. La base ne publie pas de port dans le déploiement de référence. Les secrets de configuration sont fournis à l’exécution. Les contrôles de dépendances et d’historique donnent une photographie limitée du dépôt, à la date du contrôle.

Le prototype a un périmètre de confiance local. Les comptes disposent de rôles partagés et l’architecture ne déploie ni séparation clinique multi-tenant ni politique d’accès patient exhaustive. Un service public devrait faire l’objet d’une revue dédiée, y compris de la conservation des données, du cloisonnement, de la supervision et du transport. Aucun dossier réel n’a été utilisé pour mesurer ces propriétés. [Validation finale](final_validation.md)

## 12. Limites, suite et conclusion

Les 100 patients ne représentent que des scénarios générés à partir de cinq gabarits. Les entrées de référence écartent l’incertitude de lecture, et les métriques reflètent les règles d’annotation disponibles. Les résultats sur les rapports chronologiques empêchent de considérer la récupération automatique des valeurs comme une base fiable d’évaluation clinique. Le parcours vérifié illustre le fonctionnement du logiciel sur une trajectoire simple et la possibilité d’attacher chaque observation à une source relue.

Un prolongement méthodologique consisterait à fixer un nouveau corpus réservé avant de modifier les règles de temporalité. Une expérience distincte pourrait comparer les mêmes rapports en texte de référence et après OCR, avec une analyse par type d’erreur d’OCR. Un autre axe consiste à mesurer la propagation des erreurs jusqu’à l’association longitudinale et au calcul, en séparant les contributions de la reconnaissance, de la normalisation, de la liaison et de la relecture. Toute étude sur des dossiers réels nécessiterait un cadre d’accès et d’évaluation propre. La lecture d’images médicales demanderait un autre corpus, un autre contrat de mesure et une autre méthode.

La contribution finale combine un protocole comparatif sur données synthétiques, des échecs documentés et une application traçable. Les essais montrent que détecter une mention et récupérer la bonne mesure constituent deux tâches distinctes. Les contrôles et la relecture servent précisément à garder cette distinction visible jusqu’au PDF.

## Références

- Eisenhauer EA et al. *New response evaluation criteria in solid tumours: revised RECIST guideline (version 1.1).* Eur J Cancer, 2009, 45(2), 228–247. [DOI 10.1016/j.ejca.2008.10.026](https://doi.org/10.1016/j.ejca.2008.10.026)
- Schwartz LH et al. *RECIST 1.1 — Update and clarification: From the RECIST committee.* Eur J Cancer, 2016, 62, 132–137. [Texte intégral](https://pmc.ncbi.nlm.nih.gov/articles/PMC5737828/)
- EORTC. *RECIST 1.1 and FAQs.* [Site du comité](https://recist.eortc.org/recist-1-1/)
- Explosion. *spaCy Training and Named Entity Recognition.* [Documentation](https://spacy.io/usage/training/)
- Qwen. *Qwen2.5-3B-Instruct.* [Fiche du modèle](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct)
- MinishLab. *Potion Multilingual 128M.* [Fiche du modèle](https://huggingface.co/minishlab/potion-multilingual-128M)
