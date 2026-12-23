# API locale sécurisée

Le jour 13 expose les services existants via FastAPI sous `/api/v1`. L’API utilise PostgreSQL et le contrat d’extraction commun. Les opérations de consultation et d’analyse concernent le corpus synthétique du projet. Les résultats cliniques restent en attente de relecture.

## Démarrage et comptes locaux

Configurer la base PostgreSQL comme indiqué dans [le guide de la base](base-de-donnees.md). Depuis `backend/`, dans le virtualenv du projet, appliquer la migration et créer les comptes souhaités.

```sh
python -m alembic upgrade head
python -m app.users local-admin --role admin
python -m app.users local-reviewer --role reviewer
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Le programme demande le mot de passe et sa confirmation dans le terminal. Utiliser un mot de passe de 15 à 128 caractères. La base conserve un hachage PBKDF2-HMAC-SHA256 à 600 000 itérations avec un sel aléatoire de 16 octets par compte. Aucun compte ni mot de passe par défaut n’est créé. Les mêmes commandes de migration et de création de compte sont accessibles avec `docker compose exec backend` dans la pile locale.

Ouvrir `http://127.0.0.1:8000/docs`. Exécuter `POST /api/v1/auth/login` avec les champs `username` et `password`, puis utiliser le champ `access_token` dans le bouton **Authorize**. Le client transmet `Authorization: Bearer <jeton>` à chaque route protégée. La réponse de connexion contient également `token_type`, `expires_in` (3 600 secondes) et `user` (identifiant, nom et rôle).

Le jeton opaque est généré à partir de 32 octets aléatoires. Seule son empreinte SHA-256 est stockée dans `auth_sessions`. La validité et l’activation du compte sont vérifiées en base à chaque requête. La déconnexion supprime la session. Les tentatives de connexion sont plafonnées à 20 sur une fenêtre glissante de 60 secondes par processus API. Les échecs utilisent un message générique et les réponses de l’API portent `Cache-Control: no-store` et `X-Content-Type-Options: nosniff`.

## Routes

Toutes les routes du tableau sont préfixées par `/api/v1`. `A` désigne un administrateur, `R` un réviseur. Les deux rôles collaborent sur les mêmes patients synthétiques. Les créations et mises à jour d’identité de patient et la création d’examen sont réservées à l’administrateur. Les comptes sont provisionnés dans le terminal.

| Méthode et route | Accès | Opération |
| --- | --- | --- |
| `GET /health`, `GET /health/ready` | Public | État du serveur et disponibilité de PostgreSQL. |
| `POST /auth/login` | Public | Connexion locale, retour du jeton. |
| `GET /auth/me`, `POST /auth/logout` | A/R | Identité du compte, révocation de la session. Déconnexion `204`. |
| `GET /stats` | A/R | Décomptes des patients, examens, documents et exécutions d’extraction. |
| `GET /patients`, `POST /patients` | A/R lecture, A création | Liste paginée, recherche facultative `q` sur le code/contexte, et création d’un patient synthétique (`code`, `cancer_context` facultatif). |
| `GET /patients/{patient_id}`, `PATCH /patients/{patient_id}` | A/R lecture, A modification | Détail et modification du contexte oncologique. Le code reste stable. |
| `GET /patients/{patient_id}/examinations`, `POST /patients/{patient_id}/examinations` | A/R lecture, A création | Chronologie et création d’un examen (`code`, `exam_date` ISO, `modality`, `slice_thickness_mm` facultatif, `is_baseline`). |
| `GET /examinations/{examination_id}` | A/R | Métadonnées d’un examen. |
| `GET /examinations/{examination_id}/documents`, `POST /examinations/{examination_id}/documents` | A/R | Liste et import binaire PDF/TXT avec contrôle et normalisation. |
| `GET /documents/{document_id}` | A/R | Métadonnées et statut du document. |
| `GET /documents/{document_id}/content` | A/R | Téléchargement en pièce jointe de la source vérifiée. |
| `GET /documents/{document_id}/preview/{page}` | A/R | Rendu statique PNG d’une page PDF vérifiée, introduit au jour 15. |
| `POST /documents/{document_id}/process`, `GET /documents/{document_id}/text` | A/R | Traitement d’un document existant et consultation de ses pages normalisées avec les preuves. |
| `GET /documents/{document_id}/extractions`, `POST /documents/{document_id}/extractions` | A/R | Historique et lancement synchrone d’une méthode (`regex`, `ner`, `llm`, `llm_rag`). |
| `GET /extractions/{run_id}` | A/R | Résultat structuré, citations éventuelles, validation et référence d’audit. |
| `POST /patients/{patient_id}/timeline` | A/R | Suivi à partir d’une liste explicite `run_ids` appartenant au patient. |
| `POST /knowledge/search` | A/R | Recherche dans le corpus de connaissances (`query`, `limit` de 1 à 10). |
| `POST /analysis/recist` | A/R | Calcul expérimental selon le contrat du moteur RECIST sur un cas fourni. |

Les listes acceptent `offset` (0 par défaut) et `limit` (50 par défaut, maximum 100). Les identifiants dans les chemins sont les identifiants entiers PostgreSQL renvoyés par l’API. Les créations retournent `201`, les lectures et calculs `200`. Le schéma OpenAPI est accessible à `/openapi.json`.

## Import et chaîne d’analyse

Créer d’abord un patient et un examen, puis importer un fichier. Le corps de la requête est constitué des octets du fichier, avec l’en-tête `X-Filename`. Le nom est ASCII, limité à 255 caractères, et son extension doit être `.txt` ou `.pdf`. Les types de contenu acceptés sont `text/plain`, `application/pdf` selon l’extension, ou `application/octet-stream`. Pour l’exemple versionné ci-dessous, utiliser le patient de code `P051` et la date d’examen `2024-05-23`. Exemple Bash depuis la racine du dépôt avec le jeton de session en variable `TOKEN` et l’identifiant de l’examen en variable `EXAM_ID`.

```sh
curl --fail-with-body -X POST "http://127.0.0.1:8000/api/v1/examinations/$EXAM_ID/documents" \
  -H "Authorization: Bearer $TOKEN" \
  -H "X-Filename: DOC-P051-E02.txt" \
  -H "Content-Type: text/plain" \
  --data-binary @data/synthetic/examples/DOC-P051-E02.txt
```

Le middleware borne le corps réel et la longueur déclarée à 20 Mio pour l’import, 8 Kio pour la connexion et 2 Mio pour les autres requêtes. Le traitement réutilise les limites existantes du module PDF/OCR/TXT (100 pages, 1 million de caractères, limite de pixels et délai OCR par page). Les extensions, types de contenu, en-têtes PDF et textes binaires incompatibles sont contrôlés. Les octets, leur empreinte et la version de texte normalisé sont enregistrés ensemble en base après un traitement réussi. Le nom fourni sert de métadonnée. Le stockage utilise une clé générée par le serveur. Les fichiers importés sont servis en téléchargement avec un type générique.

Les documents provenant du peuplement de démonstration conservent leur référence relative. `POST /documents/{id}/process` charge le fichier depuis `data/generated/` (ou le répertoire serveur `ONCOTRACK_DATASET_DIR`), après contrôle du chemin résolu, de la taille et du SHA-256. En conteneur, le corpus correspondant doit être monté en lecture seule avec le chemin d’environnement adéquat. Une fois traité, le document possède une copie vérifiée en base. Le texte canonique annoté du corpus reste distinct du texte effectivement extrait.

Le point d’entrée `POST /documents/{id}/extractions` reçoit par exemple `{"method":"regex"}`. Il utilise les pages conservées, exécute la méthode, vérifie les preuves et enregistre `ExtractionRun.result` avec `extraction`, `validation`, `document_context` et, en mode RAG, `knowledge_citations`. Les champs `patient_id_match` et `exam_date_match` comparent les informations extraites aux métadonnées. Une information inconnue donne `null`. Une exécution `succeeded` indique une extraction effectuée et conserve son statut de validation propre. Un échec du modèle est enregistré comme `failed`. L’événement d’audit du validateur conserve les empreintes, les compteurs et l’identifiant du compte connecté.

## Modèles optionnels

Regex fonctionne avec les dépendances principales. Pour les autres méthodes, installer les verrous de dépendances optionnels conformément aux guides [NER](../research/ner-spacy.md), [LLM](../research/extraction-llm.md) et [RAG](../research/rag.md), puis définir les paramètres dans l’environnement du serveur avant son démarrage.

| Variable | Utilisation |
| --- | --- |
| `ONCOTRACK_NER_MODEL` | Répertoire local du modèle spaCy entraîné. |
| `ONCOTRACK_LLM_MODEL` | Nom du modèle sur le serveur LLM local. |
| `ONCOTRACK_LLM_URL` | URL HTTP loopback avec `/v1`, par défaut `http://127.0.0.1:8080/v1`. |
| `ONCOTRACK_LLM_TIMEOUT` | Délai de lecture LLM, par défaut 120 secondes. |
| `ONCOTRACK_RAG_MODEL` | Répertoire local du modèle d’embeddings pour la recherche et le RAG. |

Les chemins et URLs sont configurés côté serveur. Les requêtes clientes choisissent uniquement une méthode autorisée. Les imports et l’analyse utilisent chacun un verrou par processus afin de limiter les traitements lourds concurrents. Le mode conteneur de base fournit Regex et le traitement PDF/OCR. L’exécution native permet d’utiliser les modèles locaux et le corpus de connaissances déjà préparés.

## Suivi et RECIST

`POST /patients/{id}/timeline` reçoit `{"run_ids":[1,2,3]}` avec les identifiants réels des exécutions. Choisir un résultat par examen, avec une identité de patient et une date concordantes. Les exécutions d’autres patients, les résultats invalides et les métadonnées à réconcilier sont refusés. Pour les patients issus du peuplement, le code de corpus dans le compte rendu est comparé au code d’origine après retrait du préfixe de démonstration. Les pistes, changements de mesure, ambiguïtés et preuves restent des propositions `pending`.

`POST /analysis/recist` accepte le JSON du [cas pédagogique du moteur](../../data/synthetic/examples/recist-assessment.json). Le moteur conserve son exigence d’observations explicitement revues et son calcul déterministe. Les attestations présentes dans la requête sont fournies par l’appelant pour une simulation. Le résultat porte `review_status: pending`. L’API journalise le calcul sans modifier les mesures ou les décisions de revue dans la base.

## Erreurs et limites

Les erreurs contrôlées renvoient `detail` avec un message générique. La validation de requête fournit également les types d’erreurs sans renvoyer les valeurs rejetées.

| HTTP | Signification |
| --- | --- |
| 400 | Longueur HTTP incohérente ou invalide. |
| 401 / 403 | Session absente, invalide ou expirée / rôle insuffisant. |
| 404 / 409 | Ressource absente / conflit de données, source indisponible ou métadonnées à réconcilier. |
| 413 / 415 / 422 | Taille excessive / format non supporté / entrée ou document invalide. |
| 429 | Plafond de tentatives de connexion atteint. |
| 503 | Base, modèle optionnel ou traitement indisponible, ou service occupé. |

Le prototype reste limité à un environnement local synthétique avec autorisation partagée par rôle, sans contrôle d’accès individuel par patient. La limitation des tentatives et les verrous sont propres au processus. Le traitement est synchrone. Les fichiers sont analysés avec les bibliothèques locales et les limites décrites, avec une revue de sécurité de déploiement prévue au jour 19. La gestion des clés, le transport TLS en cas de mise en réseau, la politique de rotation des comptes et l’isolation renforcée des fichiers sont requis pour envisager un déploiement au-delà du périmètre local de recherche. La validation humaine et les interfaces dédiées font partie des jalons ultérieurs.

Références de conception consultées pour le stockage des mots de passe, la durée de session, les jetons et la validation des imports. [OWASP Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) · [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) · [OWASP File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
