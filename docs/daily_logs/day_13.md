# Jour 13 — API et sécurité

**Date** 21 décembre 2026

## Travail réalisé

- Relu les instructions, le plan, la progression et les journaux précédents. Vérifié le dépôt propre au commit `61657c3`, synchronisé avec GitHub, et les livrables des jours 01 à 12.
- Exposé les routes `/api/v1` de patients, examens, statistiques, documents, extraction et validation, recherche documentaire, suivi longitudinal et calcul RECIST. Conservé les routes de santé publiques et les CLIs précédentes.
- Implémenté la création interactive des comptes locaux, les hachages PBKDF2 salés, les jetons opaques à durée de vie limitée et révocables, la vérification du compte actif, le contrôle des rôles administrateur/réviseur et la limitation des tentatives de connexion. Aucun compte par défaut.
- Ajouté le contrôle des corps HTTP et imports PDF/TXT, les erreurs génériques et la persistance transactionnelle des octets et pages normalisées. Le résultat d’extraction conserve sa validation, son audit avec l’acteur authentifié et les indicateurs de concordance patient/date.
- Ajouté la révision Alembic `0002` pour les sessions et le stockage des sources. Les documents issus de la migration initiale restent compatibles. Le suivi utilise les exécutions choisies et contrôlées pour un seul patient. Le calcul RECIST demeure une simulation en attente de relecture.
- Documenté les routes, les droits, les modèles optionnels, le format d’import et les limites de sécurité dans le [guide de l’API](../architecture/api-securisee.md). Consulté les guides OWASP pour le stockage des mots de passe, les sessions et le contrôle des fichiers.

## Vérifications exécutées

| Commande ou contrôle | Résultat observé |
| --- | --- |
| `python -m pytest -c backend/pyproject.toml backend/tests data/synthetic/tests experiments/tests` | 198 tests réussis en 136,67 secondes avec PostgreSQL 18 isolé et Tesseract français, dont 17 nouveaux cas. Les tests couvrent notamment la migration d’enregistrements existants, les permissions, le contrôle des corps HTTP, la révocation et l’expiration, les imports invalides et les liens intra-patient. |
| Intégration HTTP locale réelle via Uvicorn et PostgreSQL isolé | Connexion, refus sans jeton, import et récupération des résultats, déconnexion et refus du jeton révoqué vérifiés. Regex et spaCy conservent tous deux les 47 mm de `DOC-P051-E02.txt`. Le premier passage de la recherche réelle FAISS sur les adénopathies confluentes est `recist-2016/fusion/0` (3 citations). |
| API avec Qwen2.5-3B-Instruct Q4_K_M, llama.cpp et modèle d’embeddings local réels | Sur le TXT synthétique « Nodule pulmonaire mesurant 12 mm. », LLM et LLM+RAG retournent chacun 12 mm et `review_required`. Le mode RAG retourne trois citations. Ces démonstrations ne constituent pas une évaluation scientifique. |
| API avec serveur HTTP LLM de test et index FAISS sur vecteurs déterministes | Les modes LLM et RAG retournent 12 mm, les références sont conservées et le suivi refuse les métadonnées patient/date inconnues. |
| `python -m experiments.scripts.evaluate_tracking`, `python -m experiments.scripts.evaluate_validation`, `python -m experiments.scripts.evaluate_regex --output …` | Résultats de suivi identiques (120 prédécesseurs exacts, F1 95,24 %), validation identique (77 `review_required`, six `pending`), métriques Regex reproduites à l’octet près. |
| `python -m alembic current`, `python -m alembic check`, schéma OpenAPI | Révision `0002 (head)`, aucun écart de migration détecté, 20 chemins et 25 opérations HTTP documentés. |
| Ruff sur le backend, Prettier sur le README et `python -m pip check` | Contrôles réussis. |

La première exécution ciblée a détecté une différence de représentation décimale de l’épaisseur de coupe entre la création et la lecture. Les créations relisent maintenant les valeurs persistées avant retour. Les fixtures PostgreSQL et HTTP communes ont été regroupées pour réutiliser les mêmes conditions de test. Le contrôle natif a utilisé le client HTTP verrouillé `httpx2` après une première tentative avec `httpx` absent de l’environnement.

La revue des 33 fichiers préparés pour le commit et le contrôle du diff ont confirmé le périmètre du jour 13. Aucun motif de secret contrôlé ni artefact de test n’a été trouvé dans les fichiers préparés.

## Limites restantes

Les comptes partagent l’espace de travail synthétique selon deux rôles. Les traitements sont synchrones et les plafonds de connexion et verrous sont locaux au processus. Le serveur local des modèles optionnels et les dépendances correspondantes doivent être disponibles pour leur exécution. Les correspondances et calculs cliniques restent soumis à relecture. La validation du déploiement conteneurisé et la revue approfondie de sécurité appartiennent au jour 19. Le prochain jalon est l’architecture du frontend.

## Référence Git

`git log -1 --format=%H -- docs/daily_logs/day_13.md` retrouve le commit `feat: complete secure backend API`.
