# Benchmark d’extraction sur le jeu réservé

Les quatre extracteurs reçoivent le texte normalisé de référence des 76 comptes rendus de 20 patients fictifs. Cette entrée commune permet de mesurer l’extraction indépendamment de la lecture des PDF et de l’OCR. Les gabarits `anatomical_inventory` (42 rapports) et `chronological_reading` (34) sont réservés à ce jeu. Le programme vérifie les affiliations patient et gabarit, la disjonction des patients et les décomptes avant d’envoyer les textes aux modèles. [Protocole scientifique](protocole-scientifique.md)

## Configuration figée

- Regex et spaCy utilisent leur association de champs existante. Le modèle spaCy français provient de l’entraînement du jour 07. [Configuration spaCy](ner-spacy.md)
- LLM et LLM + RAG utilisent le même Qwen2.5-3B-Instruct Q4_K_M et le même contrat JSON. Le second mode ajoute les trois passages retournés par l’index des références françaises avec Potion Multilingual 128M et FAISS. Les annotations de test ne font pas partie de cet index. [Pipeline documentaire](rag.md)
- L’inférence utilise llama.cpp `b11193-4e7481175`, deux slots de 8 192 jetons, la graine `20261227`, la température zéro, un plafond de 4 096 jetons de sortie et un délai de 180 s. Le run utilise Vulkan sur GPU GTX 1650 Ti avec six threads hôte. Les empreintes des poids, du corpus, des annotations, des invites et des contrats figurent dans les résultats JSON.

## Mesures

| Mesure | Calcul |
| --- | --- |
| Conformité JSON | Sorties qui respectent le contrat d’extraction, divisées par les 76 rapports soumis. Les refus de preuve et les échecs de génération comptent dans le dénominateur. |
| Précision, rappel et F1 des mentions | Un vrai positif exige un recouvrement unique et réciproque des mentions, sur la même page. Une prédiction ou une annotation en compétition avec plusieurs mentions reste non appariée. |
| Champs et mesures exactes | Une valeur exacte doit correspondre à l’annotation pour la lésion appariée et le rôle temporel. Un champ faux contribue à la fois aux faux positifs et aux faux négatifs. L’exactitude des mesures rapporte les valeurs exactes à toutes les mesures annotées du rôle. |
| Erreur absolue moyenne | Différence en mm sur les paires qui ont une valeur connue de part et d’autre. L’effectif apparié accompagne la moyenne. |
| Faits manquants | Faits annotés dont le champ apparié est inconnu ou absent, rapportés à tous les faits annotés. |
| Faits signalés sans preuve | Champs connus signalés par une erreur du validateur déterministe, notamment absence ou incompatibilité de preuve. Une preuve de mention invalide affecte les champs de cette lésion. Compter chaque champ une fois et diviser par les champs connus émis dans les sorties conformes. |
| Temps | Latence par tentative, inférence et contrôle des citations inclus. La recherche est comprise dans LLM + RAG. Les requêtes LLM partagent deux slots et les extractions Regex et spaCy sont séquentielles. Le chargement initial et l’acquisition du texte sont hors chronométrage. |

Tout échec produit une prédiction vide pour le calcul des omissions. Une valeur nulle conserve son statut inconnu, alors que le zéro et `false` sont des valeurs connues. Un dénominateur vide donne un résultat indéfini. Le taux de faits signalés décrit le comportement du validateur et dépend de la quantité de faits émis.

La comparaison appariée du RAG compte les rapports avec plus, autant ou moins de mesures actuelles exactes qu’en LLM seul. Elle inclut les échecs des deux modes. C’est une comparaison descriptive avec la même configuration d’inférence et un changement de contexte documentaire.

Un contrôle distinct de spaCy compare le type et les bornes de chacune des sept classes d’entités à l’annotation. L’exactitude des champs et le F1 des mentions restent les mesures communes aux quatre extracteurs.

## Résultats observés le 27 décembre 2026

| Méthode | Sorties conformes / 76 | F1 des mentions | Mesures actuelles exactes / 147 | Mesures antérieures exactes / 103 | Latence médiane |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regex | 76 | 99,37 % | 26 (17,69 %) | 6 (5,83 %) | 0,79 ms |
| spaCy NER | 76 | 92,57 % | 20 (13,61 %) | 6 (5,83 %) | 18,49 ms |
| LLM | 16 | 26,09 % | 0 (0 %) | 0 (0 %) | 15,03 s |
| LLM + RAG | 13 | 13,19 % | 0 (0 %) | 0 (0 %) | 18,84 s |

Pour Regex, 26 valeurs actuelles et six valeurs antérieures ont pu être appariées. Pour spaCy, les effectifs sont de 20 et six. L’erreur absolue moyenne est de 0 mm sur chacune de ces paires, avec une couverture limitée. Les deux modes LLM ne produisent aucune paire de mesures exploitable. Les faits manquants représentent 676/1 338 pour Regex et 756/1 338 pour spaCy, contre 1 338/1 338 pour chacun des modes LLM. Le taux de faits signalés sans preuve est de 0/664 pour Regex et 0/584 pour spaCy. Pour les LLM, il est indéfini puisque les sorties conformes ne contiennent aucun champ connu dans l’ensemble mesuré.

Les 26 mesures actuelles exactes de Regex et les 20 de spaCy proviennent de l’inventaire anatomique, sur 84 mesures annotées. Les quatre méthodes obtiennent 0/63 sur la relecture chronologique. Le RAG et le LLM seul sont à égalité sur les 76 rapports pour le nombre de mesures actuelles exactes, toutes deux à zéro. Le RAG produit trois sorties conformes de moins. Les 13 sorties RAG conformes conservent 39 références documentaires au total.

![Comparaison des sorties conformes, du F1 des mentions et de l’exactitude des mesures actuelles](../../experiments/results/extraction-test.png)

[Métriques détaillées, agrégats par gabarit et configuration](../../experiments/results/extraction-test.json)

## Lecture des erreurs

La vérification manuelle de deux annotations a retrouvé les mesures du texte et leurs rôles. Dans `DOC-P004-E01`, les deux nodules mesurent actuellement 16 et 37 mm. Dans `DOC-P004-E03`, le nodule du lobe inférieur gauche mesure 16 mm actuellement et à l’examen précédent, tandis que le second mesure actuellement 36 mm.

Regex et spaCy retrouvent les deux mentions de chacun de ces rapports. Dans `DOC-P004-E01`, la localisation est dans une phrase qui précède l’ancre « nodule ». Les deux sorties perdent les localisations mais conservent les calibres. Dans `DOC-P004-E03`, les lignes « Sur l’examen précédent » et « Au temps étudié » interrompent les groupes retenus par les règles d’association. Les trois mesures restent absentes des deux sorties. Les formulations des identifiants et dates de ces gabarits échappent également au filtre partagé. Cela explique qu’un F1 élevé de mentions puisse coexister avec une faible exactitude des mesures.

Le score exact des entités spaCy est de 87,08 % en F1 (1 082 vrais positifs, 78 faux positifs, 243 faux négatifs). Ce score porte sur la reconnaissance des entités avant leur association à un foyer et à une temporalité.

| Cause de rejet lors de l’extraction | LLM | LLM + RAG |
| --- | ---: | ---: |
| Citation introuvable dans le passage ou ambiguë | 52 | 59 |
| Brouillon incompatible avec le schéma Pydantic | 5 | 4 |
| Délai dépassé | 3 | 0 |

Deux requêtes de diagnostic ont été rejouées après le benchmark dans la même configuration. Dans `DOC-P004-E01`, le brouillon donne 16 et 37 mm, mais cite la localisation en dehors de la mention qui se limite à la phrase de calibre. Le contrôleur rejette la sortie. Dans `DOC-P004-E02`, le brouillon propose 16 mm pour les deux rôles et cite une mention contenant les mesures. En l’absence d’extraits associés aux deux champs, le contrôleur les ramène à l’état inconnu. Les deux requêtes de diagnostic restent hors du calcul des scores et des temps.

Les sorties conformes au schéma restent soumises au contrôle sémantique. Dix des 16 sorties LLM et neuf des 13 sorties RAG sont classées `invalid` par ce contrôle. Les mentions reprises dans des formulations négatives expliquent plusieurs de ces signalements. Les résultats portent sur cette combinaison de poids, d’invite, de gabarits et de règles strictes de preuve. La comparaison des temps dépend du matériel, de la concurrence et des délais d’attente.

## Reproduire le calcul

Préparer les dépendances verrouillées, les artefacts des jours 07 à 09 et générer le corpus avec la graine `20261211`. Pour reproduire le lancement sous Windows, placer le binaire Vulkan de llama.cpp dans le répertoire indiqué et ouvrir un premier terminal à la racine. [Distribution llama.cpp b11193](https://github.com/ggml-org/llama.cpp/releases/tag/b11193)

```powershell
$server = 'experiments/artifacts/day18/vulkan/llama-server.exe'
$llm = (Resolve-Path 'experiments/artifacts/llm/qwen2.5-3b-instruct-q4_k_m.gguf').Path
& $server --model $llm --alias qwen2.5-3b-instruct-q4_k_m --host 127.0.0.1 --port 55468 --device Vulkan0 --n-gpu-layers 99 --ctx-size 16384 --parallel 2 --seed 20261227 --threads 6 --no-webui
```

Dans un deuxième terminal, activer l’environnement Python du projet et exécuter le benchmark puis le calcul des agrégats.

```powershell
$llm = 'experiments/artifacts/llm/qwen2.5-3b-instruct-q4_k_m.gguf'
python -m experiments.scripts.benchmark_runs --output experiments/artifacts/day18/run --ner experiments/artifacts/ner/model --rag experiments/artifacts/rag/potion-multilingual-128M --llm-file $llm --llm-url http://127.0.0.1:55468/v1 --llm-alias qwen2.5-3b-instruct-q4_k_m --device 'GTX 1650 Ti, Vulkan0, all layers, llama.cpp b11193, 6 host threads' --workers 2
python -m experiments.scripts.evaluate_benchmark --runs experiments/artifacts/day18/run --ner experiments/artifacts/ner/model --output experiments/results/extraction-test.json --frontend-output frontend/src/benchmark-results.json
# Dans un environnement disposant de Matplotlib
python -m experiments.scripts.plot_benchmark --input experiments/results/extraction-test.json --output experiments/results/extraction-test.png
```

Les sorties par rapport et les poids restent dans le répertoire local ignoré `experiments/artifacts/`. Une réexécution dans ce répertoire conserve les tentatives terminées du même run. Pour mesurer un nouveau run, indiquer un autre répertoire. Les agrégats alimentent la page **Benchmark** de l’application. Les résultats décrivent ce corpus synthétique et cette configuration de modèle. Le déploiement clinique et la robustesse à l’OCR demandent des évaluations distinctes.
