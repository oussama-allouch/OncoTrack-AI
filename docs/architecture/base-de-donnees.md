# Schéma PostgreSQL

Le schéma utilise SQLAlchemy avec psycopg. La migration initiale `0001` regroupe les 13 tables du jour 04. La révision `0002` ajoute la table de sessions locales et les colonnes de stockage des sources importées et des pages normalisées. Les clés primaires sont des identifiants entiers PostgreSQL. Chaque table enregistre un horodatage de création avec fuseau. Les identifiants du corpus figurent dans les codes de démonstration. [Modèles SQLAlchemy](../../backend/app/models/) · [Migration initiale](../../backend/alembic/versions/0001_create_oncology_database_schema.py) · [Migration de l’API](../../backend/alembic/versions/0002_secure_api.py)

```mermaid
erDiagram
    PATIENTS ||--o{ EXAMINATIONS : undergo
    PATIENTS ||--o{ LESIONS : have
    EXAMINATIONS ||--o{ MEDICAL_DOCUMENTS : contain
    EXAMINATIONS ||--o{ LESION_MEASUREMENTS : record
    LESIONS ||--o{ LESION_MEASUREMENTS : have
    MEDICAL_DOCUMENTS ||--o{ LESION_MEASUREMENTS : support
    MEDICAL_DOCUMENTS ||--o{ EXTRACTION_RUNS : feed
    EXTRACTION_RUNS ||--o{ EXTRACTED_ENTITIES : produce
    EXAMINATIONS ||--o{ RECIST_ASSESSMENTS : anchor
    EXAMINATIONS ||--o{ GENERATED_REPORTS : anchor
    RECIST_ASSESSMENTS o|--o{ GENERATED_REPORTS : inform
    USERS ||--o{ AUTH_SESSIONS : authenticate
```

| Tables | Rôle |
| --- | --- |
| `patients`, `examinations`, `medical_documents` | Patients, chronologie des examens et référence des fichiers, avec format, taille et empreinte SHA-256. Les octets vérifiés et les pages normalisées des imports sont conservés dans le document. Un index unique partiel impose au plus un examen initial par patient. |
| `lesions`, `lesion_measurements` | Identité longitudinale et observation d’une lésion par examen. Les mesures en millimètres utilisent un type décimal et les valeurs inconnues restent `NULL`. L’axe, la présence et les preuves JSONB sont conservés. |
| `extraction_runs`, `extracted_entities` | Méthode, état, résultat brut et entités avec indices de page et de texte. |
| `recist_assessments`, `generated_reports` | Stockage des évaluations des cibles, des examens de référence et des synthèses à relire. Les calculs et la génération de synthèses relèvent de jalons ultérieurs. |
| `users`, `auth_sessions`, `audit_logs` | Identités, sessions révocables et événements d’audit. Une sélection de cible et une décision sur une synthèse nécessitent un réviseur horodaté. |
| `knowledge_sources`, `benchmark_results` | Références versionnées et stockage des configurations et mesures d’expériences. |

Les clés étrangères composites garantissent que la lésion et l’examen d’une observation appartiennent au même patient et que son document provient du même examen. Elles imposent également la cohérence du patient des examens initial et nadir d’une évaluation. La désignation de cible rapportée dans le texte est conservée au niveau de l’observation. La sélection validée reste au niveau de la lésion avec son réviseur.

## Appliquer la migration

Créer une base PostgreSQL et un rôle habilité à y créer les objets. Avec le virtualenv backend actif, renseigner `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER` et `POSTGRES_PASSWORD`, puis exécuter les commandes depuis `backend/`.

```sh
python -m alembic upgrade head
python -m alembic current
python -m alembic check
```

Dans la pile Compose démarrée, le backend reçoit déjà les paramètres PostgreSQL par son environnement.

```sh
docker compose exec backend python -m alembic upgrade head
```

La migration est une opération explicite. La route de disponibilité conserve sa vérification `SELECT 1`. La révision `0003` ajoute les relectures versionnées. La révision courante `0004` ajoute la provenance et le motif de relecture aux synthèses. Les documents antérieurs conservent leurs métadonnées. La rétrogradation vers `0001` supprime les sessions et les colonnes de stockage des octets et du texte importés. La rétrogradation `downgrade base` supprime toutes les tables et a été testée dans un schéma isolé. [API et comptes locaux](api-securisee.md) · [Synthèses](syntheses.md)

## Peupler la démonstration

Générer d’abord le [corpus synthétique](../../data/DATASET_CARD.md). Puis lancer le peuplement depuis `backend/` après la migration.

```sh
python -m app.seed --dataset ../data/generated
```

Sous Compose, depuis la racine dans un shell Bash, monter le corpus en lecture seule dans le conteneur temporaire.

```sh
docker compose run --rm --volume "$PWD/data/generated:/dataset:ro" backend python -m app.seed --dataset /dataset
```

Seuls les patients d’entraînement sont chargés. Le corpus de référence a produit 60 patients, 246 examens, 246 documents, 126 lésions et 509 observations. Le chargement utilise une transaction et un verrou par empreinte de corpus. Une nouvelle exécution du même corpus renvoie les décomptes existants sans doublon. Un événement d’audit conserve la version, la graine, la partition et les décomptes.

Les fichiers restent dans le corpus local et les chemins enregistrés se résolvent depuis sa racine. Le texte de référence synthétique et ses preuves sont conservés avec les enregistrements. Le statut reste `pending`. Le peuplement ne crée ni comptes utilisateurs, ni exécutions d’extraction, ni résultats d’évaluation ou de benchmark.

## Tests PostgreSQL

Renseigner `ONCOTRACK_TEST_POSTGRES_DB` avec le nom d’une base de test accessible par les mêmes paramètres de connexion, puis lancer `python -m pytest` depuis `backend/`. Les tests créent et retirent des schémas propres à chaque cas. Ils vérifient la montée et la descente de migration, la concordance du schéma, les relations, les contraintes et le chargement transactionnel. En l’absence de cette variable, les tests qui nécessitent PostgreSQL sont ignorés.
