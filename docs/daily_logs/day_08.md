# Jour 08 — Extraction LLM structurée

Date d’exécution 2026-12-16.

## Travail réalisé

- Relu les instructions, la feuille de route, la progression et les journaux précédents. Vérifié la présence des livrables des jours 01 à 07 et l’état initial `b17ffb6` sur `master` et sur le dépôt GitHub autorisé.
- Ajouté le mode `--llm`, le client HTTP configurable en boucle locale et une consigne d’extraction en français. Les modes Regex et spaCy conservent leurs commandes précédentes.
- Validé le brouillon avec Pydantic et résolu ses citations en positions dans le texte normalisé. Le code vérifie la valeur et l’unité des mesures citées, écarte les valeurs sans citation et rejette les citations invalides. Une réponse acceptée reste `pending`.
- Documenté le lancement, les variables et les limites dans le [guide LLM](../research/extraction-llm.md).

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 78 tests réussis, dont 19 cas LLM, avec PostgreSQL isolé et Tesseract français. Les tests automatisés utilisent des réponses préparées pour le serveur HTTP de test. |
| `python -m experiments.scripts.evaluate_regex --output …` | JSON identique à l’octet près aux résultats du jour 06. |
| CLI Regex et spaCy sur `DOC-P051-E02.txt` | Les deux sorties restent conformes au schéma et restituent 47 mm pour la mesure courante et 48 mm pour l’antérieure sur la première lésion. |
| Ruff, Prettier sur le README et `python -m pip check` | Vérifications réussies. |
| Inférence locale CPU avec Qwen2.5-1.5B-Instruct Q4_K_M, llama.cpp `b11193` | Un extrait TXT court a donné une lésion citée et une sortie conforme au schéma. Le champ de mesure est resté `null` malgré une citation contenant `12 mm`. Les rapports `DOC-P051-E02.txt` et `DOC-P014-E02.pdf` ont été rejetés pour citation invalide. |
| CLI avec Qwen2.5-3B-Instruct Q4_K_M, llama.cpp `b11193` | Sur le TXT « Nodule pulmonaire mesurant 12 mm. », sortie conforme au schéma avec une mesure courante de 12 mm. L’axe proposé sans citation reste inconnu et la lésion est signalée pour relecture. Le rapport complet `DOC-P051-E02.txt` a été rejeté car une mesure courante ne correspondait pas à sa citation. |

Les deux modèles et le serveur ont été vérifiés par empreinte avant exécution. [Modèle 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) · [Modèle 3B](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF) · [Build llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b11193)

## Limites restantes

Les vérifications d’inférence portent sur quelques exemples synthétiques. La vérification du texte et des valeurs citées ne valide pas leur interprétation médicale ou leur rôle temporel. Le test réservé et les performances comparées restent à mesurer. Les poids, réponses de diagnostic et fichiers du serveur se trouvent dans le répertoire local ignoré `experiments/artifacts/llm/`.

## Référence Git

`git log -1 --format=%H -- docs/daily_logs/day_08.md` retrouve le commit `feat: implement structured LLM extraction`.
